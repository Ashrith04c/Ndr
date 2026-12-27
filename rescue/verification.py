"""Read the authoritative shipment before completing a desk operation."""
import time
from urllib.parse import quote
from . import audit
from .store import digest
from .messages import say
from .nlu import days


def matches(ship,action,body):
    if action=='opt_out':
        return ship.get('opted_out') is True
    if action=='prepaid':
        mode=str(ship.get('payment_mode','')).upper()
        return mode=='PREPAID' or (mode=='PREPAID_PENDING' and any(
            e.get('event')=='PAYMENT_LINK_SENT' for e in ship.get('timeline',[]) if isinstance(e,dict)))
    if action=='rto':
        return ship.get('status') in ('RTO_CONFIRMED','RTO_INITIATED','RTO')
    if action=='address_update':
        actual=ship.get('address') or {}
        fields=('line1','landmark','city','pincode')
    elif action=='reattempt':
        if ship.get('status') not in ('REATTEMPT_SCHEDULED','DELIVERED'):return False
        actual=ship.get('next_attempt') or {}
        fields=('date','slot')
    else:
        return False
    return isinstance(actual,dict) and all(body.get(k) and str(actual.get(k,'')).strip().casefold()==str(body[k]).strip().casefold() for k in fields)


def fetch(api,awb):
    ship=api.request('shipments/'+quote(awb,safe=''))
    if ship.get('awb')!=awb or not ship.get('status'):
        raise ValueError('Invalid shipment read-back')
    return ship


def receipt(ship):
    return dict(status=ship['status'],at=time.time(),optedOut=bool(ship.get('opted_out')),
                mode=ship.get('payment_mode'),events=[
                    {'event':e.get('event'),'at':e.get('at')} for e in ship.get('timeline',[]) if isinstance(e,dict)])


def check(api,s):
    op=s.get('requested') or (s['writes'][-1] if s['writes'] else None)
    try:
        ship=fetch(api,s['shipment']['awb'])
        s['receipt']=receipt(ship)
    except Exception:
        s['verification']='unavailable'
        audit.record('Read-back','error')
        return False
    if not op:
        s['verification']='read'
        return True
    ok=matches(ship,op['action'],op)
    s['verification']='verified' if ok else 'mismatch'
    audit.record('Verify '+op['action'],s['verification'])
    return ok


def checkpoint(api,s,op):
    # The session itself is the durable queue. Its due time survives process restarts.
    s['write_key']=digest('|'.join([api.tenant,quote(s['shipment']['awb'],safe=''),s['shipment']['ndr'],op['action']]))
    s.update(requested=op,verification='pending',checks=0,tms_status='unverified',
             due=time.time()+45,step='stopped' if s['opted_out'] else 'review',options=[])
    api.store.save(s)


def verified_write(api,s):
    ok=check(api,s)
    entry=api.store.get('actions',s.get('write_key',''))
    if not entry:
        s['verification']='not_submitted'
        audit.record('Write not submitted','failed')
        return False
    if ok and entry['status']!='done':
        api.store.put('actions',s['write_key'],dict(entry,status='done'))
    return ok


def await_reattempt(s, *, append=False):
    """Keep the verified address write. A new slot needs its own confirmation."""
    now=time.time() if append else s['now']
    dates=days(now)
    s.update(address_corrected=True,step='awaiting_reattempt',workflow='reattempt',
             confirmed=False,pending=None,fields={},schedule={},draft={},
             missing=['date','slot'],options=dates,valid_dates=dates,
             takeover=False,due=None,now=now)
    message=say(s,'address_saved')
    if append:
        s['messages'].append(dict(role='assistant',text=message,at=now))
        s['timeline'].append(dict(now=now,event='slot_requested',intent='reattempt',
                                  step=s['step'],outcome=s['outcome'],tms_status=s['tms_status']))
    else:
        s['reply']=message


def finish(s, *, recovered=False):
    op=s['requested']
    if op not in s['writes']:
        s['writes'].append(op)
    s.update(step='stopped' if s['opted_out'] else 'done',outcome=op['action'],
             tms_status='succeeded',takeover=False,due=None,options=[])
    if op['action']=='address_update' and not s['opted_out']:
        await_reattempt(s,append=recovered)


def recover(api,s):
    # Read-only recovery for uncertain writes. Never infer a booking from an HTTP 200.
    if s.get('requested') and s['tms_status']=='unverified':
        ok=verified_write(api,s)
        if ok:
            finish(s,recovered=True)
        else:
            s['checks']=s.get('checks',0)+1
            s['due']=time.time()+min(300,30*2**s['checks']) if s['checks']<4 else None
    else:
        ok=check(api,s)
    s['timeline'].append(dict(now=time.time(),event='readback',intent=s['verification'],
        step=s['step'],outcome=s.get('outcome'),tms_status=s['tms_status']))
    return ok

