"""Only run against a disposable sandbox tenant. Creates one new synthetic NDR."""
from pathlib import Path
from rescue.store import Store
from rescue.tms import TMS
from rescue.graph import create,run,nlu
import time
client=TMS(Path('.tms-graph-key').read_text().strip(),Store(path=':memory:'))
assert client.serviceable('110016')
entry=client.request('sandbox/ndr',{'reason_code':'CUSTOMER_NOT_REACHABLE','language':'en','customer_name':'Sandbox Test'},'check-'+str(time.time_ns()))
print('Created test event fields',list(entry))
awb=entry.get('awb') or entry.get('shipment',{}).get('awb') or entry.get('ndr',{}).get('awb')
assert awb,'No test shipment returned'
ship=client.load(awb)
s=create(ship,channel='eval')
s=run(s,text=s['valid_dates'][1]+' afternoon',tms=client)
assert s['pending'] and not s['writes']
s=run(s,text='Confirm',tms=client)
print('Reattempt',s['tms_status'])
assert s['tms_status']=='succeeded'
client.execute(s,s['writes'][0])
fresh=client.load(awb)
print('Post-write status',fresh.get('status'),'timeline entries',len(fresh.get('timeline',[])))

