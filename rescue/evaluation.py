import json,time,csv,io,statistics
from collections import Counter,defaultdict
from datetime import datetime
from pathlib import Path
from .graph import create,run
from .nlu import IST,batch_cache
FIXED=datetime(2026,12,21,10,tzinfo=IST).timestamp()
def dataset():
    with open('data/sample_conversations.jsonl',encoding='utf-8-sig') as f:
        return [json.loads(l) for l in f if l.strip()]
def sample(row):
    return {k:v for k,v in row.items() if k!='gold'}
def prediction(s):
    p={'action':s['outcome']}
    if s['writes']:
        p.update({k:v for k,v in s['writes'][-1].items() if k in ('day_offset','slot','line1','landmark','pincode')})
    if p['action']=='address_update':p['must_reject_pincode']=next(iter(s['rejected']),None)
    return p
def compare(s,row,times=None):
    p=prediction(s)
    expected={k:v for k,v in row['gold'].items() if k!='expected_behaviour'}
    diffs={k:{'expected':expected.get(k),'actual':p.get(k)} for k in p.keys()|expected.keys() if p.get(k)!=expected.get(k)}
    return dict(id=row['conversation_id'],reason=row['reason_code'],language=row['language'],expected=expected,predicted=p,mismatch=diffs,
        passed=not diffs,action_ok=expected['action']==p['action'],writes=len(s['writes']),confirmation_ok=not s['writes'] or s['confirmed'] or s['opted_out'],
        stop_ok=s['opted_out'] and not s['out'],tokens=s['tokens'],cost_usd=s['cost'],ai_attempts=s['ai_attempts'],ai_valid=s['ai_valid'],ai_used=s.get('ai_used',0),cache_hit=s.get('cache_hit',False),latency_ms=times or [],messages=s['messages'])
def replay(row,ai=False):
    x=sample(row)
    s=create({k:x[k] for k in ['brand','city','language','reason_code']},FIXED,ai=ai)
    times=[]
    for i,t in enumerate(x['customer_turns']):
        start=time.perf_counter()
        s=run(s,text=t,now=FIXED+i+1)
        times.append(round(1000*(time.perf_counter()-start),3))
    if not x['customer_turns']:
        for _ in range(2):s=run(s,'tick',now=s['due'])
    return compare(s,row,times)
def rate(rows,key='passed'):
    return round(sum(x[key] for x in rows)*100/len(rows),2) if rows else None
def report(ai=False,limit=None):
    token=batch_cache.set({})
    try:rows=[replay(x,ai) for x in dataset()[:limit]]
    finally:batch_cache.reset(token)
    def group(key):
        groups=defaultdict(list)
        for x in rows:groups[key(x)].append(x)
        return {k:dict(total=len(v),action=rate(v,'action_ok'),exact=rate(v)) for k,v in groups.items()}
    def metric(field):
        a=[field not in x['mismatch'] for x in rows if field in x['expected'] and x['expected'][field]!=None]
        return round(100*sum(a)/len(a),2) if a else None
    matrix=defaultdict(Counter)
    for x in rows:matrix[x['expected']['action']][str(x['predicted']['action'])]+=1
    rescued=sum(x['predicted']['action'] in ['prepaid','address_update','reattempt'] for x in rows)
    cost=sum(x['cost_usd'] for x in rows)
    times=[t for r in rows for t in r['latency_ms']]
    metrics=dict(total=len(rows),passed=sum(x['passed'] for x in rows),action_pct=rate(rows,'action_ok'),exact_pct=rate(rows),
        date_pct=metric('day_offset'),slot_pct=metric('slot'),address_pct=rate([x for x in rows if x['expected']['action']=='address_update']),
        pin_rejection_pct=metric('must_reject_pincode'),confirmation_pct=rate(rows,'confirmation_ok'),
        opt_out_pct=rate([x for x in rows if x['expected']['action']=='opt_out'],'stop_ok'),
        incorrect_writes=sum(x['writes'] for x in rows if not x['passed']),duplicate_writes=sum(max(0,x['writes']-1) for x in rows),
        avg_latency_ms=round(statistics.mean(times),3) if times else None,tokens=sum(x['tokens'] for x in rows),
        provider_usd=cost,usd_per_conversation=cost/len(rows),usd_per_rescue=cost/rescued if rescued else None,
        ai_attempts=sum(x['ai_attempts'] for x in rows),ai_valid=sum(x['ai_valid'] for x in rows),ai_assisted_turns=sum(x['ai_used'] for x in rows),cache_hits=sum(x['cache_hit'] for x in rows))
    return dict(mode='AI enabled with fallback' if ai else 'Deterministic offline',reference='2026-12-21 IST',metrics=metrics,by_language=group(lambda x:x['language']),by_reason=group(lambda x:x['reason']),by_outcome=group(lambda x:x['expected']['action']),matrix=matrix,rows=rows)
def csv_text(result):
    stream=io.StringIO()
    writer=csv.writer(stream)
    fields=[k for k in result['rows'][0] if k!='messages']
    writer.writerow(fields)
    for row in result['rows']:writer.writerow([json.dumps(row[k],ensure_ascii=False) if isinstance(row[k],(dict,list)) else row[k] for k in fields])
    return stream.getvalue()
if __name__=='__main__':
    import sys
    from dotenv import load_dotenv
    load_dotenv('.env',encoding='utf-8-sig')
    ai='--ai' in sys.argv
    r=report(ai)
    prefix='reports/ai' if ai else 'reports/offline'
    Path('reports').mkdir(exist_ok=True)
    Path(prefix+'.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
    Path(prefix+'.csv').write_text(csv_text(r),encoding='utf-8-sig')
    print(r['metrics'])
    for row in [x for x in r['rows'] if not x['passed']][:6]:print('Mismatch fields',sorted(row['mismatch']))


