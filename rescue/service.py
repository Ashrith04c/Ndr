import os,time,threading,logging
from . import graph,whatsapp as wa,audit,verification
from .store import digest
from .tms import TMS
from .messages import choices

log=logging.getLogger('rescue')
def public(s):
    fields=['id','reason','language','intent','workflow','step','fields','missing','pending','confirmed','opted_out','takeover','reminders','outcome','tokens','cost','ai_attempts','ai_valid','tms_status','messages','writes','rejected','timeline','delivery','valid_dates','due','now','channel']
    return {**{k:s.get(k) for k in fields},'options':choices(s)}
class Desk:
    def __init__(self,db):
        self.db=db
        self.clients={}
        self.key=os.getenv('TMS_KEY')
        self.live=TMS(self.key,db) if self.key else None
        self.next_poll=0
    def start(self,e,channel='sim',api=None,ai=False,now=None):
        phone=wa.number((e.get('customer') or {}).get('phone',''))
        contact=wa.contact_key(phone) if phone else None
        block=channel!='sim' and (e.get('opted_out') or wa.blocked(self.db,phone) or
                                 api and self.db.get('blocked',api.tenant+':'+e['awb']))
        s=graph.create(e,now,channel,ai)
        if channel=='desk':
            s.update(phone='',contact_key=contact)
        if block:s.update(opted_out=True,step='stopped',outcome='opt_out',messages=[],out=[],options=[],due=None)
        if api:
            s['tenant']=api.tenant
            if channel=='eval':self.clients[s['id']]=api
        if channel=='wa':
            s['consent']=True
            self.db.put('phones',phone,s['id'])
            self.db.put('wa-chat:'+api.tenant,s['shipment']['ndr'],s['id'])
        self.db.save(s)
        if channel=='wa':self.deliver(s)
        return s
    def deliver(self,s):
        try:wa.dispatch(self.db,s)
        except Exception:
            s.update(takeover=True,due=None,step='delivery_review')
            log.warning('Outbound delivery requires operator review')
        self.db.save(s)
    def turn(self,sid,event='message',text='',button=None,now=None,mid=None,received=None,revision=None):
        with self.db.lock('session:'+sid):
            s=self.db.get('session',sid)
            if not s:raise KeyError()
            if mid and mid in s.get('processed',[]):return s
            api=self.clients.get(sid) if s['channel']=='eval' else self.live if s['channel'] in ('wa','desk') else None
            if s['channel']=='desk':
                if not api or api.tenant!=s.get('tenant'):raise ValueError('Wrong tenant')
                if revision is not None and revision!=len(s['timeline']):raise ValueError('Stale conversation')
                if event=='operator' and (not s['takeover'] or graph.nlu.forbidden(text) or graph.nlu.injection(text)):raise ValueError()
                s['upi_enabled']=self.db.get('preferences','upi',True)
                if event=='take':s['operator_owned']=True
                if event=='release':s['operator_owned']=False
            phone=wa.number(s['phone'])
            if s['channel']!='sim':
                if graph.nlu.stop(text) and event=='message':
                    contact=s.get('contact_key') or (wa.contact_key(phone) if phone else None)
                    if contact:self.db.put('blocked',contact,True)
                    self.db.put('blocked',s['tenant']+':'+s['shipment']['awb'],True)
                    s.update(due=None,pending=None,options=[])
                    self.db.save(s)
                elif (s['opted_out'] or wa.blocked(self.db,phone) or
                      s.get('contact_key') and self.db.get('blocked',s['contact_key']) or
                      self.db.get('blocked',s['tenant']+':'+s['shipment']['awb'])):
                    s.update(opted_out=True,out=[],due=None,options=[],step='stopped')
                    self.db.save(s);return s
            if button:
                if button not in s['options']:raise ValueError('Stale option')
                s['button']=button;text=button
            if mid:
                s.setdefault('processed',[]).append(mid)
                s['last_inbound']=received or time.time()
            s=graph.run(s,event,text,now,api)
            if s.get('opted_out') and s.get('tms_status')=='unverified':
                self.db.put('stop_retry',sid,{'attempts':0},time.time()+30)
            self.db.save(s)
            if s['channel']=='wa':self.deliver(s)
            return s
    def tick(self):
        now=time.time()
        for sid in self.db.due(now):
            s=self.db.get('session',sid)
            if not s or not s['due'] or s.get('sample_index') is not None:continue
            if s['channel']=='desk' and s['tms_status']=='unverified':
                if not self.live or s.get('tenant')!=self.live.tenant:continue
                with self.db.lock('session:'+sid):
                    s=self.db.get('session',sid)
                    if s['tms_status']!='unverified' or not s.get('due') or s['due']>now:continue
                    with audit.tracking(self.live,s['shipment']['awb']):
                        verification.recover(self.live,s)
                    self.db.save(s)
                continue
            self.turn(sid,'tick',now=now)
    def retry_stops(self):
        for (sid,) in self.db.sql("SELECT name FROM rescue_records WHERE bucket='stop_retry' AND due<=?",(time.time(),)):
            with self.db.lock('session:'+sid):
                s=self.db.get('session',sid)
                api=self.clients.get(sid) or (self.live if s['channel'] in ('wa','desk') else None)
                if not api or api.tenant!=s.get('tenant'):continue
                try:
                    if s['channel']=='desk':
                        with audit.tracking(api,s['shipment']['awb']):
                            if s['tms_status']!='succeeded':
                                api.execute(s,{'action':'opt_out'})
                                if not verification.recover(api,s):raise RuntimeError()
                    else:
                        api.execute(s,{'action':'opt_out'})
                        s['tms_status']='succeeded'
                    self.db.save(s)
                    self.db.put('stop_retry',sid,{'done':True})
                except Exception:
                    self.db.put('stop_retry',sid,{},time.time()+300)
    def incoming(self):
        for mid in self.db.queued():
            with self.db.lock('inbound:'+mid):
                event=self.db.get('queue',mid)
                if not event or event.get('done'):continue
                sid=self.db.get('phones',event['phone'])
                if sid:
                    s=self.db.get('session',sid)
                    option=event['choice']
                    if option:
                        seq,_,option=option.partition('|')
                        if seq!=str(len(s['messages'])) or option not in s['options']:option=None
                    if option or event['text']:
                        self.turn(sid,text=event['text'],button=option,mid=mid,received=event['timestamp'])
                    elif not event['choice']:self.turn(sid,'take')
                    if not wa.blocked(self.db,event['phone']):
                        try:wa.send_api({'status':'read','message_id':mid})
                        except Exception:log.warning('Read receipt failed')
                self.db.put('queue',mid,{'done':True})
    def poll(self):
        if not self.live or not wa.enabled():return
        allowed={wa.number(n) for n in os.getenv('WA_CONSENTED_NUMBERS','').split(',') if n.strip()}
        if not allowed:return
        for e in self.live.feed():
            phone=wa.number(e['customer']['phone'])
            if not phone or phone not in allowed or wa.blocked(self.db,phone):continue
            event=self.live.tenant+':'+e['ndr_id']
            with self.db.lock('contact:'+phone):
                active=self.db.get('session',self.db.get('phones',phone,''))
                if active and active['step'] not in ['done','closed']:continue
                if self.db.put('open',event,True,once=True):self.start(e,'wa',self.live,True)
    def loop(self,done,job,interval):
        while not done.wait(interval):
            try:job()
            except Exception:log.warning('Background job failed: %s',job.__name__)
    def workers(self):
        done=threading.Event()
        for job,interval in [(self.tick,2),(self.retry_stops,30),(self.incoming,1),(self.poll,60)]:
            if job in (self.poll,self.incoming) and not wa.enabled():continue
            threading.Thread(target=self.loop,args=(done,job,interval),daemon=True).start()
        return done

