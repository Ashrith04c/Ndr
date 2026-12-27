from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from rescue import desk_chat as chat
from rescue.store import Store
from rescue.service import Desk
from rescue.tms import TMS


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setenv('AGENT_API_KEY','')
    monkeypatch.setenv('TMS_KEY','')
    db=Store(path=':memory:')
    db.throttle=lambda k:None
    desk=Desk(db)
    desk.live=TMS('test',db)
    record=dict(awb='A',ndr_id='N',address={'city':'Bengaluru'},customer={'name':'Test','preferred_language':'en','phone':'1234567890'},
        reason_code='CUSTOMER_NOT_REACHABLE',payment_mode='COD',attempted_at='2026-12-12',attempt_no=1)
    ship=dict(awb='A',status='NDR',timeline=[])
    writes=[]
    def request(path,payload=None,idem=None):
        if path.startswith('pincodes/'):return {'serviceable':path.endswith('560038')}
        if path.startswith('ndr?'):return {'data':[record]}
        if path=='shipments/A':return ship
        writes.append((path,payload,idem))
        action=path.split('/')[-1]
        if action=='reattempt':ship.update(status='REATTEMPT_SCHEDULED',next_attempt=payload)
        if action=='address':ship.update(address=payload)
        if action=='rto':ship.update(status='RTO_CONFIRMED')
        if action=='payment-mode':ship.update(payment_mode='PREPAID_PENDING')
        if action=='opt-out':ship.update(opted_out=True)
        event={'payment-mode':'PAYMENT_LINK_SENT','address':'ADDRESS_UPDATED','reattempt':'reattempt_scheduled'}.get(action,action)
        ship['timeline'].append({'event':event,'at':'today'})
        return {'success':True}
    desk.live.request=request
    snapshot={'rows':[{'awb':'A','id':'N'}],'closed':[]}
    feed=SimpleNamespace(snapshot=snapshot,refresh=lambda:None,status=lambda **kw:dict(snapshot))
    return desk,feed,writes,ship


def turn(setup,c,text='',event='message',button=None):
    return chat.turn(*setup[:2],c['id'],dict(event=event,text=text,revision=c['revision'],button=button))


def test_confirm_once_and_readback(setup):
    desk,feed,writes,ship=setup
    c=chat.start(desk,feed,'N')
    assert chat.start(desk,feed,'N')['id']==c['id']
    assert len(chat.listing(desk))==1 and c['messages'] and not writes
    assert not chat.load(desk,c['id'])['phone']
    proposal=turn(setup,c,'tomorrow afternoon')
    assert proposal['pending']['action']=='reattempt' and not writes
    with pytest.raises(HTTPException):turn(setup,c,'yes')
    assert not writes
    result=turn(setup,proposal,button='yes')
    assert result['tms']=='succeeded' and result['receipt']['status']=='REATTEMPT_SCHEDULED'
    assert result['receipt']['events'][0]['event']=='reattempt_scheduled'
    with pytest.raises(HTTPException):turn(setup,proposal,'yes')
    assert len(writes)==1 and writes[0][0]=='shipments/A/reattempt'
    assert chat.overlay(desk,feed)['closed'][0]['chat']==c['id']
    desk.live=TMS('other',desk.db)
    with pytest.raises(HTTPException):chat.detail(desk,feed,c['id'])


def test_operator_and_stop(setup):
    desk,feed,writes,_=setup
    c=chat.start(desk,feed,'N')
    c=turn(setup,c,event='take')
    assert c['takeover']
    c=turn(setup,c,'Please confirm your availability','operator')
    assert c['messages'][-1]['from']=='Agent'
    c=turn(setup,c,event='release')
    assert not c['takeover']
    c=turn(setup,c,'STOP')
    assert c['status']=='Stopped' and len(writes)==1 and writes[0][0].endswith('/opt-out')
    with pytest.raises(HTTPException):turn(setup,c,'hello')


def test_reject_stale_shipments(setup):
    desk,feed,writes,ship=setup
    with pytest.raises(HTTPException):chat.start(desk,feed,'fake')
    ship['status']='DELIVERED'
    with pytest.raises(HTTPException):chat.start(desk,feed,'N')
    ship['status']='NDR'
    proposal=turn(setup,chat.start(desk,feed,'N'),'tomorrow morning')
    ship['status']='DELIVERED'
    result=turn(setup,proposal,'yes')
    assert result['tms']=='unverified' and not writes



@pytest.mark.parametrize('request_text,endpoint',[
    ('return it','rto'),
    ('UPI','payment-mode'),
    ('Flat 805, Tower B, Main Road, near Library, 560038','address')
])
def test_other_actions(setup,request_text,endpoint):
    desk,feed,writes,_=setup
    proposal=turn(setup,chat.start(desk,feed,'N'),request_text)
    assert not writes and proposal['pending']
    c=turn(setup,proposal,'confirm')
    assert c['tms']=='succeeded' and len(writes)==1
    assert writes[0][0]=='shipments/A/'+endpoint and writes[0][2]
    if endpoint=='address':assert writes[0][1]['pincode']=='560038'
    if endpoint=='payment-mode':assert writes[0][1]=={'mode':'prepaid'}


def test_invalid_pin_and_no_confirmation(setup):
    desk,feed,writes,_=setup
    c=turn(setup,chat.start(desk,feed,'N'),'Flat 805, Tower B, Main Road, near Library, 999999')
    assert not c['pending']
    turn(setup,c,'confirm')
    assert not writes


@pytest.mark.parametrize('failure',['timeout','stale','wrong_awb','partial'])
def test_readback_recovery_without_duplicate_write(setup,failure):
    desk,feed,writes,ship=setup
    proposal=turn(setup,chat.start(desk,feed,'N'),'tomorrow morning')
    real=desk.live.request
    def request(path,*args):
        if path=='shipments/A' and writes:
            if failure=='timeout':raise RuntimeError('temporarily down')
            if failure=='wrong_awb':return dict(ship,awb='B')
            if failure=='partial':return dict(ship,next_attempt={'date':writes[0][1]['date']})
            return dict(ship,next_attempt=dict(writes[0][1],slot='evening'))
        return real(path,*args)
    desk.live.request=request
    c=turn(setup,proposal,'confirm')
    assert c['tms']=='unverified' and c['status']=='Review' and len(writes)==1
    assert c['verification'] in ('unavailable','mismatch')
    state=chat.load(desk,c['id'])
    assert state['due'] and not state['writes']
    state['due']=1
    desk.db.save(state)
    restarted=Desk(desk.db)
    restarted.live=desk.live
    restarted.live.request=real
    restarted.tick()
    result=chat.detail(restarted,feed,c['id'])
    assert result['verification']=='verified' and result['tms']=='succeeded'
    assert result['status']=='Rescued' and len(writes)==1
    assert not chat.load(restarted,c['id'])['due']


def test_process_interrupted_after_tms_commit(setup):
    desk,feed,writes,ship=setup
    c=turn(setup,chat.start(desk,feed,'N'),'tomorrow afternoon')
    real=desk.live.request
    class Crash(BaseException):pass
    def interrupted(path,*args):
        r=real(path,*args)
        if path.endswith('/reattempt'):raise Crash()
        return r
    desk.live.request=interrupted
    with pytest.raises(Crash):turn(setup,c,'confirm')
    s=chat.load(desk,c['id'])
    assert s['tms_status']=='unverified' and s['due']
    desk.live.request=real
    s['due']=1
    desk.db.save(s)
    desk.tick()
    s=chat.load(desk,c['id'])
    assert s['tms_status']=='succeeded' and len(writes)==1
    assert desk.db.get('actions',s['write_key'])['status']=='done'
    desk.live.execute(s,s['requested'])
    assert len(writes)==1


def test_ongoing_outage_stops_rechecking_and_can_be_verified_manually(setup):
    desk,feed,writes,ship=setup
    c=turn(setup,chat.start(desk,feed,'N'),'UPI')
    real=desk.live.request
    def request(path,*args):
        if path=='shipments/A' and writes:raise RuntimeError()
        return real(path,*args)
    desk.live.request=request
    c=turn(setup,c,'confirm')
    for i in range(4):
        s=chat.load(desk,c['id'])
        assert s['due']
        s['due']=1
        desk.db.save(s)
        desk.tick()
    assert not chat.load(desk,c['id'])['due']
    assert chat.timeline(desk,feed,'N')['stale']
    desk.live.request=real
    result=turn(setup,c,event='verify')
    assert result['verification']=='verified' and len(writes)==1


def test_timeline_shows_transport_retries_without_secrets(setup,monkeypatch):
    import httpx,time
    desk,feed,_,_=setup
    c=chat.start(desk,feed,'N')
    calls=[]
    def handler(req):
        calls.append(req)
        if len(calls)==1:return httpx.Response(503,json={'message':'private error details'})
        return httpx.Response(200,json={'awb':'A','status':'NDR','timeline':[
            {'event':'DELIVERY_FAILED','at':'2026-12-22T10:00:00Z','detail':'private address'}]})
    monkeypatch.setattr(time,'sleep',lambda delay:None)
    del desk.live.request
    desk.live.http=httpx.Client(transport=httpx.MockTransport(handler))
    history=chat.timeline(desk,feed,'N')
    events=history['events']
    assert {e['source'] for e in events}=={'Workflow','Chat','TMS','API'}
    assert {e['code'] for e in events if e['source']=='API'}=={503,200}
    assert 'private' not in str(events) and 'Bearer' not in str(events)
    with pytest.raises(HTTPException):chat.timeline(desk,feed,'missing')
    assert len(calls)==2


@pytest.mark.parametrize('text',['UPI','return it','Flat 805, Tower B, Main Road, near Library, 560038','tomorrow morning'])
def test_lost_response_after_commit(setup,text):
    desk,feed,writes,ship=setup
    p=turn(setup,chat.start(desk,feed,'N'),text)
    real=desk.live.request
    def lost(path,*args):
        result=real(path,*args)
        if args:raise RuntimeError('response lost')
        return result
    desk.live.request=lost
    c=turn(setup,p,'confirm')
    assert c['verification']=='verified' and len(writes)==1
    assert chat.load(desk,c['id'])['tms_status']=='succeeded'


def test_stop_recovery_is_silent(setup):
    desk,feed,writes,ship=setup
    c=chat.start(desk,feed,'N')
    real=desk.live.request
    def lost(path,*args):
        r=real(path,*args)
        if args:raise RuntimeError()
        return r
    desk.live.request=lost
    result=turn(setup,c,'STOP')
    assert result['verification']=='verified' and result['status']=='Stopped'
    assert result['messages']==c['messages'] and len(writes)==1


def test_two_tabs_same_confirmation_and_conflicting_retry(setup):
    from concurrent.futures import ThreadPoolExecutor
    desk,feed,writes,ship=setup
    c=turn(setup,chat.start(desk,feed,'N'),'tomorrow afternoon')
    def send(_):
        try:return turn(setup,c,'yes')['tms']
        except HTTPException as exc:return str(exc.status_code)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(send,range(2)))==['409','succeeded']
    s=chat.load(desk,c['id'])
    with pytest.raises(RuntimeError,match='Conflicting'):
        desk.live.execute(s,dict(s['requested'],slot='evening'))
    assert len(writes)==1


@pytest.mark.parametrize('reject',[True,False])
def test_http_timeline_confirmation_and_rejection(setup,monkeypatch,reject):
    import httpx,time
    desk,feed,writes,ship=setup
    c=turn(setup,chat.start(desk,feed,'N'),'return it')
    real=desk.live.request
    def handler(req):
        if req.method=='GET':
            return httpx.Response(200,json=real(req.url.raw_path.decode().removeprefix('/v1/')))
        writes.append(req.headers['Idempotency-Key'])
        if reject:return httpx.Response(403,json={'message':'untrusted text'})
        if len(writes)==1:return httpx.Response(429,headers={'Retry-After':'1'})
        if len(writes)==2:return httpx.Response(503)
        ship['status']='RTO_CONFIRMED'
        return httpx.Response(200,json={'success':True})
    monkeypatch.setattr(time,'sleep',lambda n:None)
    del desk.live.request
    desk.live.http=httpx.Client(transport=httpx.MockTransport(handler))
    c=turn(setup,c,'yes')
    assert c['tms']==('unverified' if reject else 'succeeded')
    events=chat.timeline(desk,feed,'N')['events']
    posts=[e for e in events if e['title']=='POST rto']
    assert len(set(writes))==1
    assert sorted(e['code'] for e in posts)==([403] if reject else [200,429,503])
    assert 'untrusted text' not in str(events)
    if reject:
        assert c['status']=='Review'
        assert len(writes)==1

def corrected(setup):
    c=chat.start(*setup[:2],'N')
    c=turn(setup,c,'Flat 805, Tower B, Main Road, near Library, 560038')
    assert c['pending']['action']=='address_update'
    c=turn(setup,c,'confirm')
    assert c['status']=='Awaiting reattempt' and c['options'] and not c['pending']
    assert len(setup[2])==1 and setup[3]['status']=='NDR'
    return c


def test_address_then_independent_booking(setup):
    desk,feed,writes,ship=setup
    c=corrected(setup)
    c=turn(setup,c,'yes')
    assert len(writes)==1 and not c['pending']
    c=turn(setup,c,button=c['options'][1]['id'])
    c=turn(setup,c,button='afternoon')
    assert c['pending']['action']=='reattempt' and len(writes)==1
    result=turn(setup,c,'yes')
    assert result['status']=='Rescued' and result['receipt']['status']=='REATTEMPT_SCHEDULED'
    assert [e['event'] for e in result['receipt']['events']]==['ADDRESS_UPDATED','reattempt_scheduled']
    with pytest.raises(HTTPException):turn(setup,c,'yes')
    assert len(writes)==2 and writes[0][2]!=writes[1][2]


def test_restore_once_and_stop(setup):
    desk,feed,writes,ship=setup
    c=corrected(setup)
    s=chat.load(desk,c['id'])
    s.pop('address_corrected')
    s.update(step='done',options=[])
    desk.db.save(s)
    for _ in range(2):chat.resume_addresses(desk,feed)
    fresh=chat.detail(desk,feed,c['id'])
    assert fresh['revision']==c['revision']+1 and len(writes)==1
    c=turn(setup,fresh,event='take')
    assert c['takeover']
    c=turn(setup,c,'STOP')
    assert c['status']=='Stopped' and ship['opted_out'] and len(writes)==2
