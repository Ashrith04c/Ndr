import httpx,time,json,os
from urllib.parse import quote
from .store import digest
from . import audit, verification
BASE='https://d2fx6o52qv8n2b.cloudfront.net/v1/'
PATH={'address_update':'address','reattempt':'reattempt','prepaid':'payment-mode','rto':'rto','opt_out':'opt-out'}
def public_training_edits():
    return bool(os.getenv('RENDER_EXTERNAL_URL') and os.getenv('PUBLIC_TRAINING_EDITS') == 'true'
                and os.getenv('TMS_KEY') and os.getenv('TRAINING_TENANT') == digest(os.environ['TMS_KEY']))

class TMS:
    def __init__(self,key,store,http=None):
        if not key:raise ValueError('Missing TMS credentials')
        self.store=store
        self.tenant=digest(key)
        self.http=http or httpx.Client(timeout=10)
        self.headers={'Authorization':'Bearer '+key}
    def request(self,path,payload=None,idem=None):
        if os.getenv('RENDER_EXTERNAL_URL') and payload is not None and not (
            os.getenv('SANDBOX_EDITOR_SHA256') or
            (public_training_edits() and self.tenant == os.getenv('TRAINING_TENANT'))
        ):
            raise RuntimeError('Public training sandbox is read-only')
        headers=dict(self.headers)
        if idem:headers['Idempotency-Key']=idem
        op=('POST '+path.split('/')[-1] if payload is not None else
            'GET '+path.split('/')[0].split('?')[0])
        for attempt in range(4):
            self.store.throttle(self.tenant)
            try:
                r=self.http.request('GET' if payload is None else 'POST',BASE+path,headers=headers,json=payload)
                if r.is_success:
                    result=r.json() if r.content else {}
                    audit.record(op,'accepted' if payload is not None else 'success',attempt+1,r.status_code)
                    return result
                audit.record(op,'failed',attempt+1,r.status_code)
                if r.status_code<500 and r.status_code!=429:raise RuntimeError('TMS rejected request')
                delay=float(r.headers.get('Retry-After',2**attempt))
            except (httpx.TransportError,ValueError) as exc:
                audit.record(op,'timeout' if isinstance(exc,httpx.TimeoutException) else 'error',attempt+1)
                delay=2**attempt
            if attempt<3:time.sleep(max(delay,0))
        raise RuntimeError('TMS unavailable')
    def feed(self,status='open'):
        if status not in ('open','closed'):raise ValueError('Unknown feed')
        page,total,seen=1,None,set()
        while True:
            result=self.request(f'ndr?status={status}&page={page}&per_page=50')
            if total is None:total=int(result['total'])
            batch=result['data']
            if int(result['page'])!=page or int(result['total'])!=total or not isinstance(batch,list) or len(batch)>50:
                raise ValueError('Unstable TMS page')
            for event in batch:
                if not event['ndr_id'] or not event['awb']:raise ValueError('Missing identifier')
                seen.add(event['ndr_id'])
                yield event
            nxt=result['next_page']
            if nxt is None:
                if len(seen)!=total:raise ValueError('Incomplete TMS scan')
                return
            if not batch or int(nxt)!=page+1 or page>total:raise ValueError('Invalid TMS pagination')
            page+=1

    def check_open(self,awb,ndr):
        path=quote(awb,safe='')
        events=self.request('ndr?awb='+path)['data']
        if not any(e['ndr_id']==ndr and e['awb']==awb for e in events):
            raise ValueError('NDR no longer available')
        latest=max(events,key=lambda e:(e['attempted_at'],e['attempt_no'],e['ndr_id']))
        ship=self.request('shipments/'+path)
        if latest['ndr_id']!=ndr or ship['awb']!=awb or ship.get('status')!='NDR' or ship.get('opted_out'):
            raise ValueError('Shipment no longer open')
        return latest

    def closed_summary(self,awb,start):
        from .metrics import resolution_time
        ship=verification.fetch(self,awb)
        return ship['status'],resolution_time(ship.get('timeline',[]),start)

    def shipment_status(self,awb):
        status=self.request('shipments/'+quote(awb,safe=''))['status']
        if not isinstance(status,str) or not status:raise ValueError('Missing shipment status')
        return status

    def load(self,awb):
        awb=quote(awb,safe='')
        ship=self.request('shipments/'+awb)
        events=self.request('ndr?awb='+awb).get('data',[])
        e=events[0] if events else {}
        return {**e,**ship,'customer':{**e.get('customer',{}),**ship.get('customer',{})},'ndr_id':e.get('ndr_id',awb)}
    def serviceable(self,pin):
        return len(pin)==6 and pin.isdigit() and self.request('pincodes/'+pin).get('serviceable') is True
    def reconcile(self,awb,idem,action,body):
        state=self.request('shipments/'+awb)
        if state.get('awb') and quote(state['awb'],safe='')!=awb:return False
        if verification.matches(state,action,body):return True
        for change in state.get('timeline',[]):
            if not isinstance(change,dict):continue
            if change.get('idempotency_key')==idem and change.get('status') not in ('failed','pending'):return True
            details=change.get('details') or change.get('payload') or change
            if not isinstance(details,dict):continue
            if action=='reattempt' and change.get('event') in ('reattempt_scheduled','reattempt') and all(details.get(k)==body[k] for k in ('date','slot')):return True
        return False
    def execute(self,s,p):
        a=p['action'];shipment=s['shipment'];awb=quote(shipment['awb'],safe='')
        if a!='opt_out' and not s['confirmed']:raise ValueError('Unconfirmed')
        if a=='reattempt':body=dict(date=p['date'],slot=p['slot'],note='Confirmed by customer')
        elif a=='address_update':body={k:p[k] for k in ['line1','landmark','city','pincode']}
        elif a=='prepaid':body={'mode':'prepaid'}
        elif a=='rto':body={'reason':'Customer confirmed return'}
        else:body={}
        idem=digest('|'.join([self.tenant,awb,shipment['ndr'],a]))
        with self.store.lock('write:'+idem):
            s['write_key']=idem
            previous=self.store.get('actions',idem)
            if previous:
                if previous['payload']!=body:raise RuntimeError('Conflicting shipment action')
                if previous['status']=='done':return
            if s.get('channel')=='desk' and not previous and a!='opt_out':
                self.check_open(shipment['awb'],shipment['ndr'])
            rec={'payload':body,'action':a,'status':'pending','awb':awb}
            self.store.put('actions',idem,rec)
            try:
                if not previous or not self.reconcile(awb,idem,a,body):
                    result=self.request('shipments/'+awb+'/'+PATH[a],body,idem)
                    if result.get('success') is False or result.get('status') in ['failed','pending']:
                        audit.record('Write '+a,'failed')
                        raise RuntimeError()
            except Exception:
                if not self.reconcile(awb,idem,a,body):raise
            rec['status']='done'
            self.store.put('actions',idem,rec)

