import os,hmac,json,hashlib,time
import pytest,httpx
from rescue import graph as g
from rescue.evaluation import report,FIXED
from rescue.messages import REASONS,LANGS
from rescue.service import Desk
from rescue.store import Store
from rescue.tms import TMS
from rescue import whatsapp as wa
from fastapi.testclient import TestClient

def flow(*lines,reason='CUSTOMER_NOT_REACHABLE',lang='en'):
    s=g.create(dict(reason_code=reason,city='Mumbai',language=lang),FIXED)
    for line in lines:s=g.run(s,text=line,now=FIXED)
    return s
@pytest.mark.parametrize('reason',REASONS)
@pytest.mark.parametrize('lang',LANGS)
def test_languages(reason,lang):
    phrase,yes={'en':('tomorrow morning','Go ahead'),'hi':('कल सुबह','कर दीजिए'),'hinglish':('kal subah','Theek hai'),'ta':('நாளை காலை','உறுதி செய்கிறேன்'),'te':('రేపు ఉదయం','అవును')}[lang]
    s=flow(phrase,yes,reason=reason,lang=lang)
    assert s['messages'][0]['text'] and s['outcome']=='reattempt'
    assert len(s['writes'])==1 and s['writes'][0]['slot']=='morning'

def test_replay():
    m=report()['metrics']
    assert m['passed']==m['total']==300 and m['duplicate_writes']==m['incorrect_writes']==0

@pytest.mark.parametrize('text',['Unsubscribe',"Don't message me again",'Message mat bhejo','मुझे मैसेज मत भेजो','செய்தி அனுப்ப வேண்டாம்','Idiot! STOP'])
def test_stop(text):
    s=flow('Cancel it',text,'yes')
    assert s['opted_out'] and s['out']==[] and s['due'] is None
    assert [x['action'] for x in s['writes']]==['opt_out']
    assert not g.run(s,'operator','Hi')['out']

@pytest.mark.parametrize('phrase',['2026-12-20 morning','2026-12-25 evening','sunday morning','yesterday afternoon','kal ghar par tha'])
def test_invalid(phrase):
    assert not flow(phrase,'go ahead')['writes']
def test_sunday_inside_range():
    now=FIXED+5*86400
    s=g.run(g.create({},now),text='tomorrow morning',now=now)
    assert not s['pending'] and 'date' in s['missing']

def test_unseen():
    assert not flow('yes')['writes']
    s=flow('tomorrow afternoon','Yes, but change it to after three days morning')
    assert not s['writes'] and s['pending']['day_offset']==3
    assert flow('evng','tmrw','yes')['writes'][0]['slot']=='evening'
    assert flow('return it','I changed my mind. Deliver tomorrow','afternoon','confirm')['outcome']=='reattempt'
    assert flow('I will have cash tomorrow evening','go ahead',reason='COD_NOT_READY')['outcome']=='reattempt'
    assert not flow('UPI','Wait','yes')['writes']
    assert not flow('cancel','No','confirm')['writes']
    assert flow('stop wasting my time')['outcome']=='close_politely'
    assert flow('tomorrow morning','what is the weather today?','confirm')['outcome']=='reattempt'
    assert flow('Address galat hai','Flat 219, Park View, Gandhi Road','Post Office ke paas, 56003','sorry 560038','Haan ji')['writes'][0]['landmark']=='Post Office'
    assert not flow('Flat 805, Tower B, Main Road, near Library, 999999','Confirm')['writes']
    assert flow('I need a discount or return it')['outcome']=='no_promise'

def test_scheduler():
    import uuid
    from pathlib import Path
    path=Path('tests')/(uuid.uuid4().hex+'.sqlite')
    db=Store(path=path);desk=Desk(db)
    s=desk.start({},now=FIXED)
    assert not desk.turn(s['id'],'tick',now=s['due']-1)['out']
    s=desk.turn(s['id'],'tick',now=s['due'])
    assert s['reminders']==1 and not s['outcome']
    restart=Desk(Store(path=path))
    s=restart.turn(s['id'],'tick',now=s['due'])
    assert s['outcome']=='no_reply' and s['takeover'] and not s['out']
    assert not restart.turn(s['id'],'tick')['out']
    m=desk.start({});desk.turn(m['id'],text='tomorrow')
    assert not desk.turn(m['id'],'tick',now=m['due']+100)['out']
    db.db.close(); restart.db.db.close(); path.unlink()

def test_retry(monkeypatch):
    db=Store(path=':memory:')
    db.throttle=lambda k:None
    monkeypatch.setattr(time,'sleep',lambda x:None)
    keys=[]
    def transport(req):
        if req.method=='GET':
            return httpx.Response(200,json={'timeline':[{'idempotency_key':keys[0]}]})
        keys.append(req.headers['Idempotency-Key'])
        if len(keys)==1:return httpx.Response(429,headers={'Retry-After':'1'})
        raise httpx.ReadTimeout('lost')
    api=TMS('dummy',db,httpx.Client(transport=httpx.MockTransport(transport)))
    s=flow('tomorrow morning','yes')
    api.execute(s,s['writes'][0]);api.execute(s,s['writes'][0])
    assert len(set(keys))==1 and len(keys)==4

@pytest.fixture
def web(monkeypatch):
    from rescue import api
    d=Desk(Store(path=':memory:'))
    monkeypatch.setattr(api,'desk',d)
    monkeypatch.setenv('WHATSAPP_ENABLED','true')
    for k in ['APP_SECRET','VERIFY_TOKEN','ACCESS_TOKEN','PHONE_NUMBER_ID','API_VERSION']:monkeypatch.setenv('WHATSAPP_'+k,'test')
    return TestClient(api.app),d
def test_webhook(web,monkeypatch):
    http,d=web
    calls=[]
    monkeypatch.setattr(wa,'send_api',lambda b:calls.append(b) or {'messages':[{'id':'reply'}]})
    monkeypatch.setenv('WA_TEMPLATE_MISS','test_open')
    d.live=TMS('test',d.db)
    s=d.start({'awb':'WHATSAPP_TEST','customer':{'phone':'9000000000'}},'wa',d.live)
    assert calls[0]['type']=='template'
    url='/webhooks/whatsapp'
    assert http.get(url+'?hub.mode=subscribe&hub.verify_token=test&hub.challenge=123').text=='123'
    event={'entry':[{'changes':[{'value':{'metadata':{'phone_number_id':'test'},'messages':[{'id':'m1','from':'919000000000','text':{'body':'tomorrow'}}]}}]}]}
    raw=json.dumps(event).encode()
    assert http.post(url,content=raw).status_code==403
    sig=hmac.new(b'test',raw,hashlib.sha256).hexdigest()
    for i in range(2):
        assert http.post(url,content=raw,headers={'x-hub-signature-256':'sha256='+sig}).status_code==200
        d.incoming()
    assert len(calls)==3 and calls[1]['type']=='interactive' and calls[2]['status']=='read'
    assert d.db.get('session',s['id'])['responded']
def test_api(web,monkeypatch):
    http,d=web
    monkeypatch.setenv('ENABLE_EVAL','false')
    data={'awb':'sample','tms_api_key':'dummy'}
    url='/api/eval/conversations'
    assert http.post(url,json=data).status_code==404
    monkeypatch.setenv('ENABLE_EVAL','true')
    monkeypatch.setattr(TMS,'load',lambda self,awb:{'awb':awb})
    calls=[]
    monkeypatch.setattr(TMS,'execute',lambda self,s,p:calls.append(p))
    res=http.post(url,json=data).json()
    assert len(res['messages'])==1 and 'dummy' not in json.dumps(res)
    path=url+'/'+res['conversation_id']+'/messages'
    assert http.post(path,json={'text':'STOP'}).json()=={'messages':[]}
    assert http.post(path,json={'text':'Hello'}).json()=={'messages':[]}
    assert calls==[{'action':'opt_out'}]

