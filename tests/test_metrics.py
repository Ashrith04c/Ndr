from datetime import date
from types import SimpleNamespace
import pytest
from rescue import metrics
from rescue.store import Store

T=1798356000000


def row(i,**extra):
    return dict(awb=str(i),id=str(i),timestamp=T,mode='COD',amount=500,reason='ADDRESS_ISSUE',
                brand='Sample',city='Delhi',lang='en',**extra)


def setup(monkeypatch):
    db=Store(path=':memory:')
    desk=SimpleNamespace(live=SimpleNamespace(tenant='tenant'),db=db)
    rows=[row(1),row(2),row(3),row(4)]
    closed=[row(5,status='REATTEMPT_SCHEDULED',resolved_at=T+120000),
            row(6,status='RTO_CONFIRMED',resolved_at=T+600000)]
    feed=SimpleNamespace(status=lambda include_rows:dict(rows=rows,closed=closed,updated=T+900000))
    sessions=[]
    for i,action in enumerate(['address_update','prepaid','opt_out','reattempt'],1):
        s=dict(id='s'+str(i),shipment=dict(awb=str(i),ndr=str(i),name='Test',brand='Sample',city='Delhi',
                   mode='COD',amount=500,attempt=1),language='hi',reason='ADDRESS_ISSUE',
               outcome=action,tms_status='succeeded',verification='verified',
               receipt={'mode':'PREPAID_PENDING' if i==2 else 'COD','events':[]},
               now=T/1000+900,step='done',timeline=[dict(now=T/1000+60,tms_status='succeeded')],
               writes=[{'action':action}],messages=[{'role':'assistant','text':'Hi'}],responded=True)
        sessions.append(s)
    sessions[3].update(tms_status='unverified',step='review')
    monkeypatch.setattr(metrics.desk_chat,'sessions',lambda desk:sessions)
    monkeypatch.setenv('RTO_COST_INR','160')
    return desk,feed,sessions


def test_tenant_metrics_and_median(monkeypatch):
    desk,feed,sessions=setup(monkeypatch)
    r=metrics.report(desk,feed)
    t=r['totals']
    assert t['total']==6 and t['resolved']==3 and t['rescued']==2 and t['returned']==1
    assert t['paymentPending']==1 and t['review']==1 and t['stopped']==1
    assert t['rescuePercent']==33.33 and t['medianSeconds']==120
    assert t['simulated']==4 and t['contacted']==0 and t['cod']==1000
    assert t['estimatedAvoided']==320
    assert all(sum(g['total'] for g in groups)==6 for groups in r['groups'].values())
    sessions[0]['verification']='mismatch'
    assert metrics.report(desk,feed)['totals']['rescued']==1


def test_contact_receipts_unique_per_customer(monkeypatch):
    desk,feed,_=setup(monkeypatch)
    for i in range(1,5):
        sid='wa'+str(i)
        desk.db.put('wa-chat:tenant' if i<4 else 'wa-chat:other',str(i),sid)
        desk.db.put('session',sid,dict(shipment={'ndr':str(i)},phone='private-A' if i<3 else 'private-B',
                                     delivery={sid:'accepted'}))
        desk.db.put('receipts',sid,{'status':'accepted' if i==3 else 'delivered'})
    r=metrics.report(desk,feed)
    assert r['totals']['contacted']==1 and 'private-' not in str(r)


def test_no_data_and_date_validation(monkeypatch):
    desk,feed,_=setup(monkeypatch)
    t=metrics.report(desk,feed,start=date(2030,1,1))['totals']
    assert t['total']==0 and t['rescuePercent'] is None and t['medianSeconds'] is None
    with pytest.raises(ValueError):metrics.report(desk,feed,date(2030,1,1),date(2025,1,1))


def test_resolution_uses_first_matching_event_after_failure():
    assert metrics.resolution_time([{'at':T-1000,'event':'REATTEMPT_SCHEDULED'},
        {'at':T+15000,'event':'PAYMENT_LINK_SENT'},{'at':T+90000,'event':'ADDRESS_UPDATED'},
        {'at':T+45000,'event':'REATTEMPT_SCHEDULED'}],T)==T+45000

