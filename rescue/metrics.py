"""Operations metrics for the current TMS tenant. No generated demo records."""
from collections import defaultdict
from datetime import datetime
from statistics import median
import json
import os
from . import desk_chat, whatsapp
from .nlu import IST

RETURNED={'RTO_CONFIRMED','RTO_INITIATED','RTO'}
PROTECTED={'REATTEMPT_SCHEDULED','DELIVERED','PREPAID','PAYMENT_RECEIVED'}


def milliseconds(value):
    try:
        if isinstance(value,(int,float)):
            return int(value if value>10**11 else value*1000)
        return int(datetime.fromisoformat(value).timestamp()*1000)
    except (TypeError,ValueError,OverflowError):
        return None


def resolution_time(events,start):
    stamps=[milliseconds(e.get('at')) for e in events if e.get('event') in RETURNED|PROTECTED]
    times=[t for t in stamps if t and t>=start]
    return min(times) if times else None


def contacts(desk):
    # A provider acceptance alone is not evidence that a customer received a message.
    sessions=desk.db.sql("""SELECT s.body FROM rescue_records p JOIN rescue_records s
        ON s.bucket='session' AND p.body='"' || s.name || '"' WHERE p.bucket=?""",
        ('wa-chat:'+desk.live.tenant,))
    result={}
    for body, in sessions:
        s=json.loads(body)
        received=s.get('responded') or any(
            desk.db.get('receipts',mid,{}).get('status') in ('read','delivered')
            for mid in s.get('delivery',{}))
        if received and s.get('phone'):
            result[s['shipment']['ndr']]=s['phone']
    return result


def classify(row,chat):
    status=row.get('status') if not row.get('stale') else None
    receipt=(chat or {}).get('receipt') or {}
    verified=bool(chat and chat.get('tms_status')=='succeeded' and
                  chat.get('verification') not in ('mismatch','unavailable','not_submitted'))
    action=chat.get('outcome') if verified else None
    if status in RETURNED:return 'returned'
    if status in PROTECTED:return 'rescued'
    if row.get('stale') or chat and chat.get('tms_status')=='unverified':return 'review'
    if action=='rto':return 'returned'
    if action=='opt_out':return 'stopped'
    if action=='prepaid' and receipt.get('mode')!='PREPAID':return 'paymentPending'
    if action in ('reattempt','prepaid'):return 'rescued'
    if chat and chat.get('verification') in ('mismatch','unavailable','not_submitted'):return 'review'
    if chat and chat.get('takeover'):return 'escalated'
    if action=='address_update':return 'active'
    if chat and chat['step'] not in ('closed','done','stopped'):return 'active'
    return 'other'


def summarize(records):
    durations=[r['seconds'] for r in records if r['seconds'] is not None]
    rescued=[r for r in records if r['kind']=='rescued']
    resolved=[r for r in records if r['kind'] in ('rescued','returned')]
    return dict(total=len(records),rescued=len(rescued),resolved=len(resolved),
        contacted=len({r['phone'] for r in records if r['phone']}),
        simulated=sum(r['simulated'] for r in records),
        responded=sum(r['responded'] for r in records),
        cod=sum(r['cod'] for r in rescued),timed=len(durations),
        medianSeconds=round(median(durations)) if durations else None,
        rescuePercent=round(100*len(rescued)/len(records),2) if records else None,
        **{key:sum(r['kind']==key for r in records)
           for key in ('returned','review','paymentPending','stopped','active','escalated')})


def report(desk,feed,start=None,end=None):
    if start and end and start>end:raise ValueError('Invalid dates')
    chats=desk_chat.sessions(desk)
    linked={s['shipment']['ndr']:s for s in chats}
    reached=contacts(desk)
    view=desk_chat.overlay(desk,feed,linked)
    records=[]
    for row in view.pop('rows')+view.pop('closed'):
        ts=row.get('timestamp') or milliseconds(row.get('time'))
        if not ts:continue
        date=datetime.fromtimestamp(ts/1000,IST).date()
        if (start and date<start) or (end and date>end):continue
        key=row.get('id')
        s=linked.get(key)
        kind=classify(row,s)
        resolved=None
        if kind in ('rescued','returned'):
            receipt=(s or {}).get('receipt') or {}
            resolved=resolution_time(receipt.get('events',[]),ts) or row.get('resolved_at')
            if not resolved and s:
                resolved=next((milliseconds(e['now']) for e in s['timeline']
                               if e.get('tms_status')=='succeeded' and e.get('outcome') in ('reattempt','prepaid','rto')),None)
        records.append(dict(kind=kind,phone=reached.get(key),simulated=bool(s and s['messages']),
            responded=bool(s and s.get('responded')),cod=(row.get('amount') or 0) if row.get('mode')=='COD' else 0,
            seconds=(resolved-ts)/1000 if resolved and resolved>=ts else None,
            reason=row.get('reason'),brand=row.get('brand'),city=row.get('city'),
            lang=s['language'] if s else row.get('lang')))
    totals=summarize(records)
    rate=max(0,float(os.getenv('RTO_COST_INR','185')))
    totals.update(estimatedAvoided=round(rate*totals['rescued'],2),rate=rate)
    groups={}
    for field in ('reason','brand','city','lang'):
        mapping=defaultdict(list)
        for record in records:mapping[record[field] or 'Unknown'].append(record)
        groups[field]=[dict(label=k,**summarize(v)) for k,v in mapping.items()]
    return dict(sync=view,totals=totals,groups=groups,whatsapp=whatsapp.enabled(),
                activeChats=sum(s['step'] not in ('closed','done','stopped') for s in chats))

