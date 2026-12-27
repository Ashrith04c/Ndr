import hashlib,hmac,os,time,re,httpx
from .messages import choices,REASONS
from .store import digest
from .nlu import stop

def enabled():
    return os.getenv('WHATSAPP_ENABLED','false').lower()=='true' and all(os.getenv('WHATSAPP_'+k) for k in ('ACCESS_TOKEN','PHONE_NUMBER_ID','VERIFY_TOKEN','APP_SECRET','API_VERSION'))
def signature(raw,provided):
    secret=os.getenv('WHATSAPP_APP_SECRET','')
    expected='sha256='+hmac.new(secret.encode(),raw,hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(expected,provided or '')
def number(phone):
    digits=re.sub('[^0-9]','',str(phone))
    return '91'+digits if len(digits)==10 else digits
def contact_key(phone):
    return 'contact:'+digest(number(phone))


def blocked(db,phone):
    # Also honor opt-outs persisted by older versions.
    return bool(phone and (db.get('blocked',contact_key(phone)) or db.get('blocked',number(phone))))


def inbound(db,body):
    for entry in body.get('entry',[]):
        for change in entry.get('changes',[]):
            v=change.get('value',{})
            if v.get('metadata',{}).get('phone_number_id')!=os.environ['WHATSAPP_PHONE_NUMBER_ID']:continue
            for status in v.get('statuses',[]):
                db.put('receipts',status['id'],{'status':status['status'],'time':status.get('timestamp')})
            for m in v.get('messages',[]):
                phone=number(m['from'])
                inter=m.get('interactive',{})
                choice=(inter.get('button_reply') or inter.get('list_reply') or {}).get('id')
                text=m.get('text',{}).get('body') or m.get('button',{}).get('text') or ''
                if stop(text):db.put('blocked',contact_key(phone),True)
                db.queue(m['id'],dict(phone=phone,choice=choice,text=text[:1000],timestamp=int(m.get('timestamp',time.time()))))
def send_api(body):
    version=os.environ['WHATSAPP_API_VERSION']
    phone_id=os.environ['WHATSAPP_PHONE_NUMBER_ID']
    response=httpx.post(f'https://graph.facebook.com/{version}/{phone_id}/messages',
        headers={'Authorization':'Bearer '+os.environ['WHATSAPP_ACCESS_TOKEN']},
        json={'messaging_product':'whatsapp',**body},timeout=10)
    response.raise_for_status()
    return response.json()
def interactive(s,text):
    opts=choices(s)
    if not opts:return {'type':'text','text':{'body':text}}
    prefix=str(len(s['messages']))+'|'
    items=[{'id':prefix+x['id'],'title':x['label'][:24]} for x in opts]
    msg={'body':{'text':text}}
    if len(items)<=3 and all(len(i['title'])<=20 for i in items):
        msg.update(type='button',action={'buttons':[{'type':'reply','reply':i} for i in items]})
    else:msg.update(type='list',action={'button':'Options','sections':[{'rows':items}]})
    return dict(type='interactive',interactive=msg)
def dispatch(db,s):
    if not enabled() or s['channel']!='wa' or not s['out'] or s['opted_out']:return
    phone=number(s['phone'])
    if blocked(db,phone) or not s.get('consent'):return
    tag=s['id']+':'+str(len(s['messages']))
    if s['event'] in ('open','tick') or time.time()-s.get('last_inbound',0)>=86400:
        kind='reminder' if s['event']=='tick' else REASONS[s['reason']] if s['event']=='open' else 'resume'
        name=os.getenv('WA_TEMPLATE_'+kind.upper())
        if not name:raise RuntimeError('Missing approved template')
        language={'hinglish':'en','en':'en_US','hi':'hi','ta':'ta','te':'te'}[s['language']]
        tpl={'name':name,'language':{'code':os.getenv('WA_LANG_'+s['language'].upper(),language)}}
        fields={'miss':['name','brand'],'later':['name'],'address':['name'],'cash':['name','amount'],'refused':['name','brand']}.get(kind,[])
        if fields:tpl['components']=[{'type':'body','parameters':[{'type':'text','text':str(s['shipment'][f])} for f in fields]}]
        payload={'type':'template','template':tpl}
    else:payload=interactive(s,s['out'][0]['text'])
    if not db.put('outbox',tag,{'status':'sending'},once=True):return
    try:
        if blocked(db,phone):return
        mid=send_api({'to':phone,**payload})['messages'][0]['id']
        db.put('outbox',tag,{'status':'accepted','mid':mid})
        s['delivery'][mid]='accepted'
    except Exception:
        db.put('outbox',tag,{'status':'unverified'})
        s['delivery'][tag]='unverified'
        raise

