"""Tenant-scoped TMS snapshots. Only publish after validating both feeds."""
import logging
import os
import threading
import time
from datetime import datetime

log = logging.getLogger('rescue.feed')


def project(event, state):
    customer = event.get('customer') or {}
    stamp = event['attempted_at']
    return dict(id=event['ndr_id'], awb=event['awb'], state=state,
                brand=event['brand'], city=(event.get('address') or {}).get('city'),
                name=customer.get('name'), lang=customer.get('preferred_language'),
                reason=event['reason_code'], attempt=int(event['attempt_no']),
                amount=event.get('cod_amount'), mode=event.get('payment_mode'),
                time=stamp, timestamp=int(datetime.fromisoformat(stamp).timestamp()*1000))


class Feed:
    def __init__(self, desk):
        self.client = desk.live
        self.db = desk.db
        self.lock = threading.Lock()
        self.error = False
        self.count = 0
        self.snapshot = self.db.get('feed', self.client.tenant) if self.client else None
        self.interval = max(15, int(os.getenv('TMS_SYNC_SECONDS', '60')))
        self.next_run = 0
        self.done = threading.Event()

    def start(self, done):
        self.done = done
        def schedule():
            while not done.is_set():
                if time.time() >= self.next_run:
                    self.refresh()
                done.wait(1)
        threading.Thread(target=schedule, name='tms-scheduler', daemon=True).start()

    def refresh(self):
        if not self.client or self.done.is_set() or not self.lock.acquire(False):
            return False
        self.count = 0
        self.error = False
        threading.Thread(target=self.scan, name='tms-import', daemon=True).start()
        return True

    def scan(self):
        try:
            snapshot = self.collect()
            if self.done.is_set():
                return
            self.db.put('feed', self.client.tenant, snapshot)
            self.snapshot = snapshot
        except Exception as exc:
            self.error = True
            log.warning('TMS snapshot unchanged after %s', type(exc).__name__)
        finally:
            self.next_run = time.time() + self.interval
            self.lock.release()

    def collect(self):
        old = self.snapshot or {}
        previous = {r['awb']: r for r in old.get('rows', []) + old.get('closed', [])}
        events = {}
        for state in ('open', 'closed'):
            for event in self.client.feed(state):
                if self.done.is_set():
                    raise InterruptedError()
                row = project(event, state)
                if events.setdefault(row['id'], row) != row:
                    raise ValueError('Event changed during scan')
                self.count = len(events)

        # A new attempt can reuse an AWB. Keep the most recent event per shipment.
        ordered = sorted(events.values(), key=lambda r: (r['timestamp'], r['attempt'], r['id']), reverse=True)
        current = {}
        for row in ordered:
            current.setdefault(row['awb'], row)
        now = int(time.time()*1000)
        changes = dict(new=0, closed=0, reopened=0, changed=0, removed=len(previous.keys()-current.keys()))
        for awb, row in current.items():
            prior = previous.get(awb)
            new_event = prior is None or prior.get('id',row['id']) != row['id']
            if old and new_event and row['state']=='open':
                row['detected'] = now
                changes['new'] += 1
            elif prior and not new_event:
                row['detected'] = prior.get('detected')
            if prior and prior.get('state','open') != row['state']:
                changes['closed' if row['state']=='closed' else 'reopened'] += 1
            if row['state']=='closed' and prior and not new_event and prior.get('state')=='closed':
                row.update(status=prior.get('status'), checked=prior.get('checked',0), resolved_at=prior.get('resolved_at'),stale=prior.get('stale',False))

        closed = [r for r in current.values() if r['state']=='closed']
        # Bound extra calls per scan and rotate older read-backs to catch later changes.
        for row in sorted(closed, key=lambda r:r.get('checked',0))[:8]:
            if self.done.is_set():
                raise InterruptedError()
            try:
                row['status'],row['resolved_at'] = self.client.closed_summary(row['awb'],row['timestamp'])
                row['stale']=False
                row['checked'] = now
            except (RuntimeError,ValueError,KeyError,TypeError):
                row['stale'] = True
                row['checked'] = now
        for awb,row in current.items():
            prior = previous.get(awb)
            if prior and prior.get('id') and any(row.get(k)!=prior.get(k) for k in
                    ('state','status','id','attempt','time','reason','mode','amount','brand','city','name','lang')):
                changes['changed'] += 1
        return dict(rows=[r for r in current.values() if r['state']=='open'],
                    closed=closed, updated=int(time.time()*1000), changes=changes)

    def status(self, include_rows=False):
        result = self.snapshot or {}
        closed = result.get('closed', [])
        pending = sum(not r.get('status') or r.get('stale',False) for r in closed)
        busy = self.lock.locked()
        response = dict(state='Syncing' if busy else 'Failed' if self.error else
                        'Partial' if pending else 'Synced' if result else 'Ready',
                        count=self.count if busy else len(result.get('rows',[])),
                        updated=result.get('updated'), pending=pending,
                        changes=result.get('changes',{}), interval=self.interval)
        if include_rows:
            response.update(rows=result.get('rows',[]),closed=closed)
        return response

