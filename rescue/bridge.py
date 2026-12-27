"""Adapt the existing simulated Live Conversations REST payload to the shared graph."""
import json,os,time
from . import graph,nlu

def present(s,c,detail=True):
    status={'operator':'Agent' if s.get('operator_owned') else 'Needs agent','done':'Returned' if s['outcome']=='rto' else 'Rescued','stopped':'Stopped','closed':'Closed','suppressed':'Needs agent'}.get(s['step'],'Waiting')
    p=s.get('pending')
    c.update(status=status,lang=s['language'],updated=int(s['now']*1000),outcome=s['outcome'] if s['writes'] else None,
             caption=None,eligible=False,count=sum(m['role']!='customer' for m in s['messages']),
             preview=s['messages'][-1]['text'] if s['messages'] else '',pending=p['action'] if p else None)
    if detail:
        def body(a):return dict(action=a['action'],body={k:v for k,v in a.items() if k not in ('action','day_offset')}) if a else None
        roles={'customer':'Customer','operator':'Agent','assistant':'Relay'}
        c.update(messages=[{'from':roles[m['role']],'text':m['text'],'time':int(m['at']*1000)} for m in s['messages']],
                 pending=body(p),result=body(s['writes'][-1]) if s['writes'] else None)
    return c

def summary(db,data):
    updates={k:json.loads(v) for k,v in db.sql("SELECT name,body FROM rescue_records WHERE bucket='legacy'")}
    for row in data['rows']:
        if row['id'] in updates:
            s=db.get('session',updates[row['id']])
            if s:present(s,row,False)
    return data

def legacy(desk,c,payload):
    db=desk.db
    awb=c['awb']
    with db.lock('legacy:'+awb):
        sid=db.get('legacy',awb)
        s=db.get('session',sid) if sid else None
        if not payload:return present(s,c) if s else c
        kind=payload['type']
        text=str(payload.get('text',''))[:1000].strip()
        new=not s
        if new:
            if c['status'] in ('Stopped','Closed','Returned','Rescued') and not (kind=='customer' and nlu.stop(text)):raise ValueError()
            s=graph.create(dict(awb=awb,reason_code=c['reason'],language=c['lang'],brand=c['brand'],customer=c['customer'],city=c['city'],cod_amount=c['amount']),ai=bool(os.getenv('AGENT_API_KEY')))
            if c['messages']:
                s['messages']=[dict(role={'Relay':'assistant','Customer':'customer','Agent':'operator'}[m['from']],text=m['text'],at=m['time']/1000) for m in c['messages']]
                s['due']=None
                if c.get('pending'):
                    p=c['pending']
                    s.update(pending={'action':p['action'],**p['body']},workflow=p['action'],step='awaiting_confirmation')
                    if p['action']=='reattempt':s['schedule']=dict(p['body'])
                if c['status']=='Agent':s.update(takeover=True,operator_owned=True,step='operator')
            db.save(s)
            db.put('legacy',awb,s['id'])
        s['upi_enabled']=db.get('preferences','upi',True)
        db.save(s)
        if kind=='outreach':
            if not new:raise ValueError()
            if c['messages']:
                if len(c['messages'])!=1 or c.get('reminded') or time.time()-c['started']/1000<graph.REMIND:raise ValueError()
                s['due']=time.time()
                db.save(s)
                s=desk.turn(s['id'],'tick')
        elif kind=='propose':
            if text not in ('prepaid','rto','reattempt') or s['takeover']:raise ValueError()
            s['options']=[{'prepaid':'pay','rto':'return','reattempt':'schedule'}[text]]
            db.save(s)
            s=desk.turn(s['id'],button=s['options'][0])
        else:
            event={'customer':'message','take':'take','agent':'operator','release':'release'}[kind]
            if event=='operator' and (not s['takeover'] or nlu.forbidden(text) or nlu.injection(text)):raise ValueError()
            if event in ('take','release'):
                s['operator_owned']=event=='take'
                db.save(s)
            s=desk.turn(s['id'],event,text)
        return present(s,c)

