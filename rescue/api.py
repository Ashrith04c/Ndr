import os,hmac,json,time,threading,subprocess,hashlib,secrets
from urllib.parse import urlsplit
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
load_dotenv('.env',encoding='utf-8-sig')
import httpx,asyncio
from . import bridge
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import Response,FileResponse,JSONResponse,PlainTextResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel,Field,SecretStr
from . import evaluation as ev,whatsapp as wa,graph
from .messages import LANGS,REASONS
from .store import Store
from .service import Desk,public
from .tms import TMS, public_training_edits

def make_db():
    return Store(os.getenv('DATABASE_URL'),os.getenv('REDIS_URL'),os.getenv('AGENT_DB','agent.sqlite'))
from .feed import Feed
from . import desk_chat, metrics
from datetime import date
desk=Desk(make_db())
feed=Feed(desk)
REPORTS={}
REPORT_LOCK=threading.Lock()
@asynccontextmanager
async def lifetime(app):
    done=desk.workers()
    if desk.live:
        desk_chat.resume_addresses(desk,feed)
        feed.start(done)
    try:
        yield
    finally:
        done.set()
app=FastAPI(lifespan=lifetime,docs_url=None,redoc_url=None,openapi_url=None)
public_url = os.getenv('RENDER_EXTERNAL_URL','').rstrip('/')
editor_hash = os.getenv('SANDBOX_EDITOR_SHA256','')
editor_sessions = {}
editor_cookie = '__Host-ndr-editor'

def can_edit(req):
    return not public_url or public_training_edits() or bool(editor_hash and
        editor_sessions.get(req.cookies.get(editor_cookie,''),0)>time.monotonic())

@app.post('/sandbox/access')
async def access(request:Request,body:dict):
    if not public_url:raise HTTPException(404)
    token=request.cookies.get(editor_cookie,'')
    editor_sessions.pop(token,None)
    res=JSONResponse({'ok':True})
    if body.get('logout'):
        res.delete_cookie(editor_cookie,secure=True,httponly=True,samesite='strict')
        return res
    digest=hashlib.sha256(str(body.get('code','')).encode()).hexdigest()
    if not editor_hash or not hmac.compare_digest(digest,editor_hash):
        raise HTTPException(403,'Invalid sandbox access code')
    now=time.monotonic()
    for key,expiry in list(editor_sessions.items()):
        if expiry<=now:editor_sessions.pop(key,None)
    token=secrets.token_urlsafe(32)
    editor_sessions[token]=now+14400
    res.set_cookie(editor_cookie,token,secure=True,httponly=True,samesite='strict',max_age=14400)
    return res
@app.get('/healthz')
def health():
    return PlainTextResponse('ok')

@app.middleware('http')
async def guard(req,call_next):
    if public_url:
        if req.url.path == '/healthz' and req.method == 'GET':
            return await call_next(req)
        if req.headers.get('host','').lower() != urlsplit(public_url).netloc.lower():
            return Response(status_code=403)
        if req.headers.get('origin',public_url) != public_url:
            return Response(status_code=403)
        if req.method == 'POST' and req.headers.get('content-type','').split(';')[0] != 'application/json':
            return Response(status_code=415)
        if req.url.path.startswith(('/webhooks/', '/api/eval/')):
            return Response(status_code=404)
        if req.method=='POST' and req.url.path not in ('/tms/feed','/sandbox/access') and not can_edit(req):
            return JSONResponse({'detail':'Unlock sandbox edits in NDR Management first.'},status_code=403)
    elif req.url.path!='/webhooks/whatsapp':
        host=req.headers.get('host','')
        if host.split(':')[0] not in ('localhost','127.0.0.1','testserver'):return Response(status_code=403)
        if req.headers.get('origin') and req.headers['origin']!='http://'+host:return Response(status_code=403)
    if int(req.headers.get('content-length',0))>1024*1024:return Response(status_code=413)
    try:
        result=await call_next(req)
    except Exception:
        # Exception bodies can contain a customer message, a full URL or provider credentials.
        return JSONResponse({'error':'Request failed. Check connection and retry.'},500)
    result.headers['Cache-Control']='no-store'
    return result
@app.exception_handler(RequestValidationError)
async def invalid(req,ex):return JSONResponse({'error':'Check request fields'},422)
@app.exception_handler(ValueError)
async def invalid_value(req,ex):return JSONResponse({'error':'Invalid request or expired choice'},400)
@app.exception_handler(KeyError)
async def missing(req,ex):return JSONResponse({'error':'Unknown conversation'},404)

@app.get('/webhooks/whatsapp')
def verify(request:Request):
    q=request.query_params
    if not wa.enabled() or q.get('hub.mode')!='subscribe' or not hmac.compare_digest(q.get('hub.verify_token',''),os.environ['WHATSAPP_VERIFY_TOKEN']):raise HTTPException(403)
    return PlainTextResponse(q.get('hub.challenge',''))
@app.post('/webhooks/whatsapp')
async def webhook(request:Request):
    raw=await request.body()
    if not wa.enabled() or not wa.signature(raw,request.headers.get('x-hub-signature-256')):raise HTTPException(403)
    wa.inbound(desk.db,json.loads(raw))
    return {'received':True}
class Start(BaseModel):
    awb:str=Field(min_length=1,max_length=80)
    tms_api_key:SecretStr
class Message(BaseModel):
    text:str=Field(min_length=1,max_length=1000)
def eval_enabled():
    if os.getenv('ENABLE_EVAL','').lower() not in ('true','1'):raise HTTPException(404)
@app.post('/api/eval/conversations')
def evaluate(body:Start):
    eval_enabled()
    try:
        api=TMS(body.tms_api_key.get_secret_value(),desk.db)
        e=api.load(body.awb)
        s=desk.start(e,'eval',api,ai=bool(os.getenv('AGENT_API_KEY')))
        return {'conversation_id':s['id'],'messages':s['out']}
    except Exception:raise HTTPException(502,'TMS shipment lookup failed') from None
@app.post('/api/eval/conversations/{sid}/messages')
def reply(sid:str,body:Message):
    eval_enabled()
    if sid not in desk.clients:raise HTTPException(404,'Start a new authenticated evaluation session')
    s=desk.turn(sid,text=body.text)
    return {'messages':s['out']}

@app.get('/lab/config')
def config():
    return dict(whatsapp=wa.enabled(),ai=bool(os.getenv('AGENT_API_KEY')),storage='PostgreSQL' if desk.db.pg else 'SQLite',redis=bool(desk.db.redis),
        samples=[sample for sample in map(ev.sample,ev.dataset())],reasons=list(REASONS),languages=LANGS)
@app.get('/lab/operators')
def operators():
    result=[]
    for (sid,) in desk.db.sql("SELECT body FROM rescue_records WHERE bucket='phones'"):
        s=desk.db.get('session',json.loads(sid))
        if s:result.append({'id':s['id'],'label':s['shipment']['awb']+' · '+s['step']})
    return result
@app.get('/lab/session/{sid}')
def session(sid:str):
    s=desk.db.get('session',sid)
    if not s or s['channel'] in ('eval','desk'):raise HTTPException(404)
    for mid in s['delivery']:
        record=desk.db.get('receipts',mid)
        if record:s['delivery'][mid]=record['status']
    return public(s)
@app.post('/lab/start')
def start(body:dict):
    idx=body.get('sample')
    if idx is not None:
        if not isinstance(idx,int) or not 0<=idx<300:raise HTTPException(400)
        sample=ev.sample(ev.dataset()[idx])
        e={k:sample[k] for k in ['brand','language','reason_code','city']}
    else:
        e={k:str(body.get(k,'')).strip()[:100] for k in ['awb','customer_name','brand','city','language','reason_code']}
        e['cod_amount']=max(0,int(body.get('cod_amount') or 0))
    if e['reason_code'] not in REASONS or e['language'] not in LANGS:raise HTTPException(400)
    s=desk.start(e,ai=bool(body.get('ai')),now=ev.FIXED if idx is not None else None)
    if idx is not None:
        s.update(sample_index=idx,cursor=0)
        desk.db.save(s)
        desk.db.put('session',s['id'],s,None)
        if desk.db.redis:desk.db.redis.zrem('ndr:due',s['id'])
    return public(s)
@app.post('/lab/session/{sid}')
def turn(sid:str,body:dict):
    s=desk.db.get('session',sid)
    if not s or s['channel'] in ('eval','desk'):raise HTTPException(404)
    event=body.get('event','message')
    if event not in ('message','take','release','operator','next','tick'):raise HTTPException(400)
    if s['channel']=='wa' and event not in ('take','release','operator'):raise HTTPException(403)
    if s.get('sample_index') is not None:
        if event!='next':raise HTTPException(400)
        with desk.db.lock('session:'+sid):
            s=desk.db.get('session',sid)
            turns=ev.sample(ev.dataset()[s['sample_index']])['customer_turns']
            if s['cursor']<len(turns):s=graph.run(s,text=turns[s['cursor']],now=s['now']+1)
            elif not turns and s['due']:s=graph.run(s,'tick',now=s['due'])
            else:return public(s)
            s['cursor']+=1
            desk.db.put('session',sid,s,None)
            return public(s)
    if event=='next':raise HTTPException(400)
    if event=='operator' and (not s['takeover'] or s['opted_out'] or graph.nlu.match(graph.nlu.BLOCK,str(body.get('text','')))):raise HTTPException(409)
    return public(desk.turn(sid,event,str(body.get('text',''))[:1000],body.get('button'),now=s['due'] if event=='tick' else None))
@app.get('/lab/compare/{sid}')
def compare(sid:str):
    s=desk.db.get('session',sid)
    if not s or s.get('sample_index') is None:raise HTTPException(404)
    sample=ev.dataset()[s['sample_index']]
    if s['cursor']<max(len(sample['customer_turns']),1) or not sample['customer_turns'] and s['due']:raise HTTPException(409,'Finish replay first')
    return ev.compare(s,sample)
@app.post('/lab/report')
def report(body:dict):
    mode='ai' if body.get('ai') else 'offline'
    if mode=='ai' and not os.getenv('AGENT_API_KEY'):raise HTTPException(409)
    if not REPORT_LOCK.acquire(False):raise HTTPException(409,'Report in progress')
    try:
        r=ev.report(mode=='ai')
        REPORTS[mode]=r
        return r
    finally:REPORT_LOCK.release()
@app.get('/lab/download/{mode}/{fmt}')
def download(mode:str,fmt:str):
    if mode not in REPORTS:raise HTTPException(404)
    r=REPORTS[mode]
    return Response(ev.csv_text(r) if fmt=='csv' else json.dumps(r,ensure_ascii=False),media_type='text/csv' if fmt=='csv' else 'application/json',headers={'Content-Disposition':f'attachment; filename="ndr-{mode}.{fmt}"'})

@app.api_route('/api{path:path}',methods=['GET','POST'])
async def legacy(path:str,request:Request):
    if path and not path.startswith('/DLV'):raise HTTPException(404)
    async with httpx.AsyncClient(timeout=20,trust_env=False) as http:
        res=await http.get('http://127.0.0.1:3181/api'+path)
    if not res.is_success:raise HTTPException(404)
    if not path:
        data=await asyncio.to_thread(bridge.summary,desk.db,res.json())
        if public_url:
            data.update(hosted=True,readOnlyTms=not can_edit(request),
                        editorEnabled=bool(editor_hash) and not public_training_edits())
        if desk.live:
            data['tmsFeed']=feed.status()
            chats=await asyncio.to_thread(desk_chat.listing,desk)
            data['tmsChatCount']=sum(c['status'] in desk_chat.ACTIVE for c in chats)
        return data
    payload=await request.json() if request.method=='POST' else None
    return await asyncio.to_thread(bridge.legacy,desk,res.json(),payload)
@app.get('/tms/metrics')
def operations(start:date|None=None,end:date|None=None):
    if not desk.live:raise HTTPException(503,'TMS unavailable')
    return metrics.report(desk,feed,start,end)

@app.get('/tms/timeline/{ndr}')
def shipment_history(ndr:str):
    return desk_chat.timeline(desk,feed,ndr)

@app.get('/tms/chats')
def chats():
    return desk_chat.listing(desk)

@app.post('/tms/chats')
def outreach(body:dict):
    return desk_chat.start(desk,feed,body.get('ndr'))

@app.get('/tms/chats/{sid}')
def read_chat(sid:str):
    return desk_chat.detail(desk,feed,sid)

@app.post('/tms/chats/{sid}')
def chat_message(sid:str,body:dict):
    return desk_chat.turn(desk,feed,sid,body)

@app.api_route('/tms/feed',methods=['GET','POST'])
def shipment_feed(request:Request):
    if not desk.live:raise HTTPException(503,'TMS key missing')
    if request.method=='POST' and (not public_url or time.time() >= feed.next_run - feed.interval + 15):
        feed.refresh()
    return desk_chat.overlay(desk,feed)

@app.post('/config')
@app.post('/sync')
async def options(request:Request):
    response=await proxy(request.url.path,request)
    if request.url.path=='/config' and response.status_code==200:
        desk.db.put('preferences','upi',json.loads(response.body)['upi'])
    return response
async def proxy(path,request):
    async with httpx.AsyncClient(timeout=20,trust_env=False) as http:
        r=await http.request(request.method,'http://127.0.0.1:3181'+path,content=await request.body(),headers={'Content-Type':'application/json'})
    return Response(r.content,status_code=r.status_code,media_type='application/json')
@app.get('/{file:path}')
def static(file:str):
    if file in ['lab.js','lab.css']:return FileResponse('ui/'+file)
    if file in ['app.js','style.css','inter-latin-wght-normal.woff2','LICENSE']:return FileResponse('public-demo/'+file)
    if file:raise HTTPException(404)
    html=Path('public-demo/index.html').read_text(encoding='utf-8-sig')
    return Response(html.replace('</head>','<link rel="stylesheet" href="/lab.css"></head>').replace('</body>','<script src="/lab.js"></script></body>'),media_type='text/html')

