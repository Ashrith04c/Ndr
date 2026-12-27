"""Local customer role-play with real, confirmed training-TMS writes."""
import json
import os
import time

from fastapi import HTTPException
from . import bridge, nlu, audit, verification
from .messages import choices


ACTIVE=('Waiting','Agent','Needs agent','Awaiting reattempt')


def resume_addresses(desk,feed):
    """Upgrade verified local chats without submitting or sending anything."""
    opened={row['id'] for row in (feed.snapshot or {}).get('rows',[])}
    def eligible(s):
        receipt=s.get('receipt') or {}
        return (s['shipment']['ndr'] in opened and s['step']=='done' and
                s.get('outcome')=='address_update' and s.get('tms_status')=='succeeded'
                and s.get('verification')=='verified' and receipt.get('status')=='NDR'
                and not (s.get('address_corrected') or s.get('opted_out') or receipt.get('optedOut')))
    for item in sessions(desk):
        if not eligible(item):continue
        with desk.db.lock('session:'+item['id']):
            s=load(desk,item['id'])
            if not eligible(s):continue
            if desk.db.get('blocked',desk.live.tenant+':'+s['shipment']['awb']):continue
            if s.get('contact_key') and desk.db.get('blocked',s['contact_key']):continue
            verification.await_reattempt(s,append=True)
            desk.db.save(s)


def bucket(desk):
    if not desk.live:
        raise HTTPException(503, 'TMS unavailable')
    return 'desk-chat:' + desk.live.tenant


def sessions(desk):
    rows = desk.db.sql("""SELECT s.body FROM rescue_records c
        JOIN rescue_records s ON s.bucket='session' AND c.body='"' || s.name || '"'
        WHERE c.bucket=?""", (bucket(desk),))
    return [json.loads(body) for body, in rows]


def summary(s, detail=False):
    ship = s['shipment']
    result = bridge.present(s, dict(id=s['id'], awb=ship['awb'], name=ship['name'],
        ndr=ship['ndr'], brand=ship['brand'], city=ship['city'], amount=ship['amount'],
        mode=ship['mode'], attempt=ship['attempt'], reason=s['reason'],
        time=int(s['timeline'][0]['now']*1000), tms=s['tms_status']), detail)
    if s.get('address_corrected') and result['status']=='Waiting':
        result['status']='Awaiting reattempt'
    if s.get('outcome')=='prepaid' and (s.get('receipt') or {}).get('mode')!='PREPAID':
        result['status']='Payment pending'
    if s['step']=='review' or (s['step']=='done' and s.get('verification') in ('mismatch','unavailable')):
        result['status']='Review'
    if detail:
        result.update(options=choices(s), revision=len(s['timeline']), timeline=s['timeline'],
                      receipt=s.get('receipt'), takeover=s['takeover'],verification=s.get('verification'), requested=s.get('requested'))
    return result


def listing(desk):
    return sorted(map(summary,sessions(desk)), key=lambda x:x['updated'], reverse=True)


def write_label(s):
    if s['tms_status']=='unverified':return 'Needs verification'
    if s.get('opted_out'):return 'Opted out'
    if (s.get('receipt') or {}).get('mode')=='PREPAID_PENDING':return 'Link sent · payment pending'
    if s.get('address_corrected') and s['step']!='done':return 'Address updated'
    return {'address_update':'Address updated','prepaid':'Payment link requested',
            'reattempt':'Reattempt scheduled','rto':'RTO confirmed'}.get(s['outcome'])


def overlay(desk,feed,linked=None):
    view=feed.status(include_rows=True)
    if linked is None:linked={s['shipment']['ndr']:s for s in sessions(desk)}
    for group in ('rows','closed'):
        view[group]=[dict(row,chat=linked[row['id']]['id'],
                          chatStatus=summary(linked[row['id']])['status'],writeLabel=write_label(linked[row['id']]))
                     if row.get('id') in linked else row for row in view[group]]
    # Show a fresh verified terminal state while a full feed scan is still running.
    remaining=[]
    for row in view['rows']:
        receipt=linked.get(row.get('id'),{}).get('receipt') or {}
        if (receipt.get('status') in ('REATTEMPT_SCHEDULED','RTO_CONFIRMED','RTO_INITIATED','DELIVERED')
                and receipt['at']*1000 > (view.get('updated') or 0)):
            view['closed'].append(dict(row,state='closed',status=receipt['status']))
        else:
            remaining.append(row)
    view['rows']=remaining
    return view


def start(desk,feed,ndr):
    key=bucket(desk)
    if not isinstance(ndr,str) or not ndr:
        raise HTTPException(400,'Choose a synchronized NDR')
    with desk.db.lock(key+':'+ndr):
        sid=desk.db.get(key,ndr)
        if sid:
            return detail(desk,feed,sid)
        row=next((r for r in (feed.snapshot or {}).get('rows',[]) if r.get('id')==ndr),None)
        if not row:
            raise HTTPException(409,'Refresh the TMS feed and choose an open NDR')
        try:
            with audit.tracking(desk.live,row['awb']):
                event=desk.live.check_open(row['awb'],ndr)
        except ValueError:
            raise HTTPException(409,'Shipment closed, changed or opted out. Refresh TMS.')
        except Exception:
            raise HTTPException(503,'Cannot verify the open shipment. Try again.')
        # No external dispatch. Use the TMS data, never client-provided identity or payment fields.
        # Desk.start checks suppression and retains only a contact fingerprint.
        s=desk.start(event,'desk',desk.live,ai=bool(os.getenv('AGENT_API_KEY')))
        desk.db.put(key,ndr,s['id'])
        return summary(s,True)


def load(desk,sid):
    key=bucket(desk)
    s=desk.db.get('session',sid)
    if (not s or s['channel']!='desk' or s.get('tenant')!=desk.live.tenant or
            desk.db.get(key,s['shipment']['ndr'])!=sid):
        raise HTTPException(404,'Unknown TMS conversation')
    return s


def detail(desk,feed,sid):
    s=load(desk,sid)
    result=summary(s,True)
    row=next((x for x in (feed.snapshot or {}).get('closed',[]) if x.get('id')==result['ndr']),None)
    if row:
        result['currentStatus']=row.get('status') or 'Closed'
        if result['status'] in ACTIVE:
            result['status']='Closed'
    return result


def readback(desk,sid):
    with desk.db.lock('session:'+sid):
        s=load(desk,sid)
        with audit.tracking(desk.live,s['shipment']['awb']):
            verification.recover(desk.live,s)
        desk.db.save(s)


def timeline(desk,feed,ndr):
    key=bucket(desk)
    snapshot=feed.snapshot or {}
    row=next((r for r in snapshot.get('rows',[])+snapshot.get('closed',[]) if r.get('id')==ndr),None)
    sid=desk.db.get(key,ndr)
    session=load(desk,sid) if sid else None
    if not row and not session:
        raise HTTPException(404,'Shipment missing from this tenant')
    awb=row['awb'] if row else session['shipment']['awb']
    latest=None
    stale=False
    with audit.tracking(desk.live,awb):
        try:
            latest=verification.receipt(verification.fetch(desk.live,awb))
        except Exception:
            audit.record('Load TMS timeline','error')
            stale=True
    events=audit.history(desk.live,awb)
    for s in sessions(desk):
        if s['shipment']['awb']!=awb:continue
        if stale and s.get('receipt') and (not latest or latest['at']<s['receipt']['at']):
            latest=s['receipt']
        for m in s['messages']:
            events.append(dict(at=m['at'],source='Chat',title=m['role']+' message'))
        for e in s['timeline']:
            events.append(dict(at=e['now'],source='Workflow',title=e['event'],text=' · '.join(
                v for v in (e.get('intent'),e.get('step'),e.get('outcome')) if v),result=e['tms_status']))
    for e in (latest or {}).get('events',[]):
        events.append(dict(at=e['at'],source='TMS',title=e['event']))
    if row and not any(e['source']=='TMS' and e['title']=='DELIVERY_FAILED' for e in events):
        events.append(dict(at=row.get('time'),source='Feed',title=row.get('reason','Delivery failed')))
    return dict(awb=awb,stale=stale,status=(latest or {}).get('status'),events=events)


def turn(desk,feed,sid,body):
    s=load(desk,sid)
    event=body.get('event')
    if event=='verify':
        readback(desk,sid)
        return detail(desk,feed,sid)
    if event not in ('message','take','release','operator'):
        raise HTTPException(400,'Invalid action')
    text=str(body.get('text') or '').strip()[:600]
    button=body.get('button')
    if not isinstance(body.get('revision'),int) or (button and event!='message'):
        raise HTTPException(400,'Check conversation version')
    if event in ('message','operator') and not (text or button):
        raise HTTPException(400,'Enter a reply')
    stop=event=='message' and nlu.stop(text)
    if not stop and detail(desk,feed,sid)['status'] not in ACTIVE:
        raise HTTPException(409,'Conversation already closed or awaiting review')
    if s['takeover'] and button:
        raise HTTPException(409,'Resume automation first')
    try:
        with audit.tracking(desk.live,s['shipment']['awb']):
            result=desk.turn(sid,event,text,button,revision=body['revision'])
    except ValueError:
        raise HTTPException(409,'Invalid or stale action. Reopen the conversation.')
    if result['tms_status'] in ('succeeded','unverified') and result.get('write_key')!=s.get('write_key'):
        feed.refresh()
    return detail(desk,feed,sid)

