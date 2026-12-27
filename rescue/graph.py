import time,os,json,uuid
from contextvars import ContextVar
from pathlib import Path
from langgraph.graph import StateGraph,START,END
from .messages import REASONS,LANGS,say,choices
from . import nlu, verification, audit
from datetime import date,datetime,timedelta

client=ContextVar('tms',default=None)
PINS={str(json.loads(line)['address']['pincode']) for line in Path('data/ndr_events.jsonl').read_text(encoding='utf-8-sig').splitlines()}
verified=json.loads(Path('data/verified-pin.json').read_text(encoding='utf-8-sig'))
if verified['serviceable']:PINS.add(verified['pincode'])
REMIND=int(os.getenv('REMINDER_SECONDS','1800'))
ESCALATE=int(os.getenv('ESCALATION_SECONDS','1800'))
ACTIONS=['reattempt','address_update','prepaid','rto']
def create(event,now=None,channel='sim',ai=False):
    cust=event.get('customer') or {}
    lang=event.get('language') or cust.get('preferred_language') or 'en'
    shipment=dict(awb=event.get('awb','SIM'),name=event.get('customer_name') or cust.get('name') or 'Customer',
        brand=event.get('brand') or 'Dellivery',city=event.get('city') or (event.get('address') or {}).get('city',''),
        amount=event.get('cod_amount',799),mode=event.get('payment_mode','COD'),attempt=event.get('attempt_no',1),
        remark=event.get('courier_remark',''),ndr=event.get('ndr_id') or event.get('awb','SIM'))
    state=dict(id=str(uuid.uuid4()),shipment=shipment,reason=event.get('reason_code','CUSTOMER_NOT_REACHABLE'),
        language=lang if lang in LANGS else 'en',intent='opening',workflow='',step='opening',fields={},draft={},schedule={},
        pending=None,confirmed=False,missing=[],outcome=None,options=[],messages=[],timeline=[],writes=[],opted_out=False,
        takeover=False,reminders=0,due=None,responded=False,tms_status='not_started',channel=channel,ai=ai,
        tokens=0,cost=0.,ai_attempts=0,ai_valid=0,rejected=[],delivery={},phone=cust.get('phone',''))
    return run(state,'open',now=now)

def run(s,event='message',text='',now=None,tms=None):
    tok=client.set(tms)
    try:
        return GRAPH.invoke({**s,'event':event,'text':text.strip(),'now':time.time() if now is None else now,
            'reply':'','out':[],'route':'','action':None,'parsed':{},'custom':''})
    finally:client.reset(tok)

def node(name):
    def wrap(fn):
        def invoke(s):
            s['route']='response'
            fn(s)
            return s
        NODES[name]=invoke
        return fn
    return wrap
NODES={}
@node('loader')
def loader(s):
    s['valid_dates']=nlu.days(s['now'])
    s['route']='safety'
@node('safety')
def safety(s):
    event=s['event']
    if s['opted_out']:return
    if event=='message' and nlu.stop(s['text']):
        s.update(opted_out=True,takeover=False,step='stopped',intent='opt_out',outcome='opt_out',pending=None,due=None,
                 options=[],action={'action':'opt_out'},route='execution')
        return
    if event=='open':s['route']='router';return
    if s['step'] in ('closed','done','stopped'):return
    if event=='tick':s['route']='scheduler';return
    if event=='take':
        s.update(takeover=True,due=None,pending=None,options=[],step='operator');return
    if event=='release':
        s.update(takeover=False,step='listening',options=['schedule','agent']);return
    if event=='operator':
        if s['takeover'] and not nlu.forbidden(s['text']) and not nlu.injection(s['text']):s['reply']=s['text']
        return
    if event!='message' or not s['text']:return
    s['messages'].append({'role':'customer','text':s['text'],'at':s['now']})
    s.update(responded=True,due=None)
    if s['takeover']:return
    if nlu.match(r'\bstop\b(?! wasting)|don.t bother|leave me alone',s['text']):
        s.update(takeover=True,step='suppressed',pending=None,options=[]);return
    s['route']='language'
@node('router')
def opening(s):
    kind=REASONS.get(s['reason'],'miss')
    s.update(workflow={'cash':'prepaid','address':'address_update','refused':'refusal'}.get(kind,'reattempt'),
        reply=say(s,kind),step='listening',due=s['now']+REMIND,
        options={'cash':['pay','schedule','return'],'address':['update','agent','return'],
                 'later':s['valid_dates'],'refused':['keep','return','agent']}.get(kind,['schedule','update','return','agent']))
@node('language')
def language(s):
    if not s.get('button'):s['language']=nlu.detect(s['text'],s['language'])
    s['route']='entities'
@node('entities')
def extract(s):
    s['normalized']=nlu.norm(s['text'])
    s['parsed']=nlu.entities(s['normalized'],s['now'])
    s['route']='classification'
@node('classification')
def classify(s):
    t=s['normalized']
    choice=s.get('button')
    s['button']=None
    intent={'schedule':'reattempt','keep':'reattempt','update':'address_update','pay':'prepaid','return':'rto','agent':'human','yes':'yes','change':'change'}.get(choice) or nlu.intent(t,s['workflow'],s['parsed'])
    if not choice and (nlu.injection(t) or nlu.forbidden(t)):
        s.update(intent='no_promise' if nlu.forbidden(t) else 'redirect',
                 pending=None,confirmed=False,fields={},schedule={},draft={},missing=[],
                 step='listening',options=['schedule','update','agent'],outcome=None)
        s['outcome']=s['intent']
        s['reply']=say(s,s['intent'])
        return
    if not choice and intent not in ('human','close_politely','no_promise'):
        clarification=nlu.clarify(t,s['parsed'])
        if clarification=='uncertain':
            s.update(intent='uncertain',step='listening',reply=say(s,'uncertain'),
                     pending=None,confirmed=False,outcome=None,schedule={},fields={},draft={},missing=[],
                     options=['schedule','update','return','agent'])
            return
        if clarification in ('choose_day','choose_slot'):
            intent='reattempt'
            key='date' if clarification=='choose_day' else 'slot'
            s['parsed'][key]='ambiguous'
    if choice in nlu.SLOTS:
        intent='reattempt';s['parsed']={'slot':choice}
    if intent=='unknown' and s['workflow']=='address_update' and s['missing'] and 'street' in s['missing']:
        intent='address_update'
    if intent=='unknown' and s['ai']:
        result=nlu.advise(s)
        if result and not result.uncertain:
            if not nlu.match('[ऀ-ॿ஀-௿ఀ-౿]',t):s['language']=result.language
            intent=result.intent
            if intent=='reattempt':
                if result.day_offset is not None:s['parsed']['date']=(datetime.fromtimestamp(s['now'],nlu.IST).date()+timedelta(days=result.day_offset)).isoformat()
                if result.slot:s['parsed']['slot']=result.slot
            # No generated wording can authorize an action.
            if intent in ('redirect','reattempt') and result.reply.endswith('?') and not nlu.match(nlu.BLOCK+r'|[0-9:/@]|booked|confirmed|cancelled|paid|promise',result.reply):
                s['custom']=say(s,'redirect' if intent=='redirect' else 'slot' if 'date' in s['parsed'] else 'day')
    if intent=='unknown' and s['workflow']=='address_update' and s['missing'] and 'landmark' in s['missing'] and not nlu.match(r'[?]',t):
        s['draft']['landmark']=s['text'];intent='address_update'
    s.update(intent='redirect' if intent=='unknown' else intent,route='memory')
@node('memory')
def memory(s):
    action=s['intent']
    if action in ('redirect','no_promise','close_politely'):
        s.update(outcome=action,reply=s.get('custom') or say(s,action))
        if action=='no_promise':s.update(step='listening',pending=None,options=['schedule','return','agent'])
        if action=='close_politely':s.update(step='closed',pending=None,options=[])
        return
    if action=='human':s['route']='handoff';return
    if action in ('yes','change'):s['route']='confirmation';return
    if s['workflow']!=action or s['intent']=='reattempt' and not s['parsed']:s['schedule']={}
    s.update(workflow=action,pending=None,confirmed=False,outcome=None,fields={},missing=[],step='collecting',options=[])
    s['route']={'address_update':'address','prepaid':'payment','rto':'refusal','reattempt':'date'}[action]
def propose(s,body,summary):
    s.update(pending={'action':s['workflow'],**body},fields=body,step='awaiting_confirmation',
        reply=summary+'\n'+say(s,'ask')+'?',options=['yes','change'],missing=[])
@node('date')
def schedule(s):
    f=s['schedule']
    f.update(s['parsed'])
    if f.get('date') not in s['valid_dates']:f.pop('date',None)
    if f.get('slot') not in nlu.SLOTS:f.pop('slot',None)
    missing=[k for k in ('date','slot') if k not in f]
    s.update(fields=dict(f),missing=missing)
    if missing:
        s.update(options=s['valid_dates'] if 'date' in missing else nlu.SLOTS,reply=s['custom'] or say(s,'day' if 'date' in missing else 'slot'));return
    off=(date.fromisoformat(f['date'])-datetime.fromtimestamp(s['now'],nlu.IST).date()).days
    if s['ai'] and s['parsed'].get('date') and s['parsed'].get('slot'):
        advice=nlu.advise(s,ack=True)
        if advice and not advice.uncertain and advice.intent=='reattempt' and advice.language==s['language'] and not nlu.match(nlu.BLOCK+r'|[0-9:@/？?]|scheduled|confirm|booked|approved|paid|guarantee|पक्का|पुष्टि|உறுதி',advice.reply):
            s['custom']=say(s,'ack')
    propose(s,{**f,'day_offset':off},(s['custom']+'\n' if s['custom'] else '')+f['date']+' · '+say(s,f['slot']))
@node('address')
def address(s):
    a=nlu.address(s['text'],s['draft'],s['shipment']['city'])
    s['draft']=s['fields']=a
    missing=[k for k in ['line1','landmark','city','pincode'] if not a.get(k)]
    if 'line1' not in missing and not nlu.match(r'\d.*[ ,].*[^\W\d_]',a['line1']):missing.append('street')
    pin=a.get('pincode','')
    if pin and not nlu.re.fullmatch(r'[1-9]\d{5}',pin):
        s['rejected'].append(pin);missing.append('pincode')
    s['missing']=missing
    if missing:
        s['reply']=say(s,'address' if any(k in missing for k in ['line1','street','city']) else 'landmark' if 'landmark' in missing else 'pin')
    else:s['route']='serviceability'
@node('serviceability')
def validate(s):
    a=s['draft'];pin=a['pincode']
    try:ok=pin in PINS if s['channel']=='sim' else client.get().serviceable(pin)
    except Exception:
        s.update(reply=say(s,'failed'),tms_status='check_failed',route='handoff');return
    if not ok:
        s['rejected'].append(pin);s.update(reply=say(s,'pin'),missing=['pincode']);return
    propose(s,dict(a),', '.join(a[k] for k in ('line1','landmark','city','pincode')))
@node('payment')
def payment(s):
    if not s.get('upi_enabled',True) or s['shipment']['mode']!='COD':s['route']='handoff';return
    propose(s,{},say(s,'prepaid'))
@node('refusal')
def refusal(s):propose(s,{},say(s,'rto'))
@node('confirmation')
def confirm(s):
    p=s['pending']
    s.update(pending=None,options=[],confirmed=False,outcome=None)
    if not p or s['intent']!='yes':
        if s.get('address_corrected') and s['workflow']=='reattempt':
            s.update(schedule={},fields={},missing=['date','slot'],step='awaiting_reattempt',
                     reply=say(s,'address_saved'),options=s['valid_dates'])
            return
        s.update(step='listening',reply=say(s,'redirect'),options=['schedule','update','return','agent']);return
    if p['action']=='prepaid' and not s.get('upi_enabled',True):s['route']='handoff';return
    if p['action']=='reattempt' and p['date'] not in s['valid_dates']:
        s.update(route='date');return
    s.update(confirmed=True,action=p,route='execution')
@node('execution')
def execute(s):
    p=s['action']
    if not s['opted_out'] and not s['confirmed']:return
    s['tms_status']='pending'
    if s['channel']=='desk':
        api=client.get()
        verification.checkpoint(api,s,p)
        try:
            api.execute(s,p)
        except Exception:
            audit.record('Write '+p['action'],'error')
        if verification.verified_write(api,s):
            verification.finish(s)
            if s['step']=='done':s['reply']=say(s,'done')
        elif not s['opted_out']:
            s.update(takeover=True,reply=say(s,'failed'))
        return
    try:
        if s['channel']=='sim':s['tms_status']='simulated'
        else:
            client.get().execute(s,p)
            s['tms_status']='succeeded'
    except Exception:
        s.update(tms_status='unverified',options=[])
        if not s['opted_out']:s.update(step='review',takeover=True,reply=say(s,'failed'))
        return
    s['writes'].append(p)
    if not s['opted_out']:s.update(outcome=p['action'],step='done',reply=say(s,'done'),options=[])
    if s['channel']=='wa' and p['action']=='address_update' and not s['opted_out']:
        s['reply']=''
        if verification.check(client.get(),s):verification.await_reattempt(s)
        else:s.update(tms_status='unverified',step='review',takeover=True,reply=say(s,'failed'))
@node('scheduler')
def scheduler(s):
    if s['due'] is None or s['responded'] or s['takeover'] or s['now']<s['due']:return
    if s['reminders']==0:s.update(reminders=1,reply=say(s,'reminder'),due=s['now']+ESCALATE)
    else:s.update(route='handoff',outcome='no_reply')
@node('handoff')
def handoff(s):
    s.update(takeover=True,pending=None,due=None,options=[],step='operator')
    if s['event']!='tick' and not s['reply']:s['reply']=say(s,'human')
@node('response')
def response(s):
    if s['reply'] and not s['opted_out']:
        s['messages'].append({'role':'operator' if s['event']=='operator' else 'assistant','text':s['reply'],'at':s['now']})
        s['out']=[{'text':s['reply']}]
    s['route']='analytics'
@node('analytics')
def analytics(s):
    s['timeline'].append({k:s[k] for k in ('now','event','intent','step','outcome','tms_status')})
    if s.get('custom') and s['custom'] in s.get('reply',''):s['ai_used']=s.get('ai_used',0)+1
    for k in ('text','normalized','parsed','custom','reply','route','action'):s.pop(k,None)
def build():
    graph=StateGraph(dict)
    for name,fn in NODES.items():graph.add_node(name,fn)
    graph.add_edge(START,'loader')
    for name in NODES:
        if name!='analytics':graph.add_conditional_edges(name,lambda state:state['route'])
    graph.add_edge('analytics',END)
    return graph.compile()
GRAPH=build()

