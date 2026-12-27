import threading
import time
from types import SimpleNamespace

import httpx
import pytest
from rescue.feed import Feed
from rescue.store import Store
from rescue.tms import TMS


def event(key, awb=None, attempt=1):
    return dict(ndr_id=key, awb=awb or key, reason_code='ADDRESS_ISSUE',
                brand='Sample', attempted_at='2026-12-22T10:00:00Z', attempt_no=attempt,
                customer=dict(name='Test',phone='secret',preferred_language='hi'),
                address=dict(city='Delhi',line1='secret'))


@pytest.fixture
def setup(monkeypatch):
    db=Store(path=':memory:')
    state={'open':[event('A')], 'closed':[], 'status':'REATTEMPT_SCHEDULED'}
    def request(req):
        assert req.method=='GET'
        if 'shipments/' in req.url.path:
            return httpx.Response(200,json={'status':state['status'],'awb':req.url.path.split('/')[-1]})
        q=req.url.params
        data=state[q['status']]
        page=int(q['page'])
        return httpx.Response(200,json=dict(page=page,total=len(data),data=data[page-1:page],
                                            next_page=page+1 if page<len(data) else None))
    db.throttle=lambda k:None
    desk=SimpleNamespace(db=db,live=TMS('test',db,httpx.Client(transport=httpx.MockTransport(request))))
    return Feed(desk),desk,state


def run(feed):
    assert feed.refresh()
    with feed.lock:pass
    return feed.status(True)


def test_reconciliation_and_restart(setup):
    feed,desk,state=setup
    first=run(feed)
    assert first['state']=='Synced' and first['changes']['new']==0 and 'secret' not in str(first)
    state['open']+=[event('B'), event('A2','A',2)]
    update=run(feed)
    assert len(update['rows'])==2 and update['changes']['new']==2
    assert update['rows'][0]['id']=='A2'
    feed=Feed(desk)
    repeat=run(feed)
    assert repeat['rows']==update['rows'] and repeat['changes']['new']==0
    state['closed']=[state['open'].pop()]
    closed=run(feed)
    assert closed['changes']['closed']==1 and closed['closed'][0]['status']=='REATTEMPT_SCHEDULED'
    assert [r['awb'] for r in closed['rows']]==['B']
    state['status']='DELIVERED'
    assert run(feed)['closed'][0]['status']=='DELIVERED'
    state['open'].extend(state['closed'])
    state['closed']=[]
    assert run(feed)['changes']['reopened']==1
    state['open']=[]
    assert run(feed)['changes']['removed']==2


@pytest.mark.parametrize('fault',['loop','missing','duplicate','conflict','bad_page','server','db','changed_total'])
def test_bad_scan_keeps_snapshot_and_recovers(setup,monkeypatch,fault):
    feed,desk,state=setup
    good=run(feed)
    state['open'].append(event('B'))
    request=desk.live.request
    def broken(path):
        r=request(path)
        if r['page']==2:
            if fault=='loop':r['next_page']=1
            if fault=='missing':r['data']=[]
            if fault=='duplicate':r['data']=[event('A')]
            if fault=='conflict':r['data']=[event('A','B')]
            if fault=='bad_page':r['page']=1
            if fault=='server':raise RuntimeError()
            if fault=='changed_total':r['total']=3
        return r
    with monkeypatch.context() as patch:
        patch.setattr(desk.live,'request',broken)
        if fault=='db':
            def fail(*args):raise OSError()
            patch.setattr(desk.db,'put',fail)
        failed=run(feed)
        assert failed['state']=='Failed' and failed['rows']==good['rows']
        assert Feed(desk).snapshot['updated']==good['updated']
    assert len(run(feed)['rows'])==2


def test_duplicate_across_pages_and_conflicting_states(setup,monkeypatch):
    feed,desk,state=setup
    original=desk.live.request
    def duplicate(path):
        r=original(path)
        if r['page']==2:r['data'].insert(0,event('A'))
        return r
    monkeypatch.setattr(desk.live,'request',duplicate)
    state['open'].append(event('B'))
    result=run(feed)
    assert result['state']=='Synced' and len(result['rows'])==2
    state['closed']=[event('A')]
    assert run(feed)['state']=='Failed'


def test_detail_retry(setup):
    feed,desk,state=setup
    state['closed']=[event('B')]
    state['status']=None
    partial=run(feed)
    assert partial['pending']==1 and partial['state']=='Partial'
    state['status']='RTO_CONFIRMED'
    assert run(feed)['closed'][0]['status']=='RTO_CONFIRMED'


def test_scheduler_and_concurrent_manual_sync(setup,monkeypatch):
    feed,desk,state=setup
    started,release,done=threading.Event(),threading.Event(),threading.Event()
    original=feed.collect
    def block():
        started.set()
        release.wait(3)
        return original()
    monkeypatch.setattr(feed,'collect',block)
    feed.interval=0
    feed.start(done)
    try:
        assert started.wait(3) and not feed.refresh()
        release.set()
        with feed.lock:pass
        state['open'].append(event('B'))
        for _ in range(60):
            if len(feed.snapshot['rows'])==2:break
            time.sleep(.05)
        assert feed.snapshot['changes']['new']==1
    finally:
        done.set()
        release.set()


def test_transient_transport_failures_and_limits(monkeypatch):
    waits,limits=[],[]
    def response(req):
        if len(limits)==1:return httpx.Response(429,headers={'Retry-After':'3'})
        if len(limits)==2:return httpx.Response(503)
        if len(limits)==3:raise httpx.ReadTimeout('timeout')
        return httpx.Response(200,json={'total':0,'page':1,'next_page':None,'data':[]})
    monkeypatch.setattr(time,'sleep',waits.append)
    tms=TMS('test',SimpleNamespace(throttle=limits.append),httpx.Client(transport=httpx.MockTransport(response)))
    assert list(tms.feed())==[]
    assert waits==[3,2,4] and limits==[tms.tenant]*4

