"""Run inside the desk container via stdin. Uses an isolated disposable schema."""
import os
import uuid
from rescue.service import Desk
from rescue.store import Store
from rescue import whatsapp as wa

schema='safety_'+uuid.uuid4().hex
os.environ.update(TMS_KEY='fake-'+schema,AGENT_API_KEY='',WHATSAPP_ENABLED='false')
admin=Store(os.environ['DATABASE_URL'])
admin.sql('CREATE SCHEMA '+schema)
opened=[]


def connect():
    db=Store(os.environ['DATABASE_URL'],os.environ['REDIS_URL'])
    opened.append(db)
    db.sql('SET search_path TO '+schema)
    db.sql('CREATE TABLE IF NOT EXISTS rescue_records (LIKE public.rescue_records INCLUDING ALL)')
    desk=Desk(db)
    def transport(path,*args):
        if path.endswith('/opt-out'):
            attempts.append('opt_out')
            return {'success':True}
        assert path=='shipments/A'
        return {'awb':'A','status':'NDR','opted_out':True,'timeline':[]}
    desk.live.request=transport
    return desk


attempts=[]
ids=[]
try:
    original=connect()
    event={'awb':'A','ndr_id':'N1','customer':{'phone':'+91 98765 00123'}}
    s=original.start(event,'desk',original.live)
    ids.append(s['id'])
    assert original.db.redis.zscore('ndr:due',s['id']) is not None
    result=original.turn(s['id'],text='STOP')
    assert result['opted_out'] and result['tms_status']=='succeeded' and not result['out']
    original.db.db.close()
    reopened=connect()
    assert wa.blocked(reopened.db,'9876500123')
    assert reopened.db.redis.zscore('ndr:due',s['id']) is None
    for action in ['message','tick','take','release']:
        assert not reopened.turn(s['id'],event=action,text='hello')['out']
    fresh=reopened.start(dict(event,awb='B',ndr_id='N2'),'desk',reopened.live)
    ids.append(fresh['id'])
    assert fresh['opted_out'] and not fresh['messages'] and not fresh['out']
    assert attempts==['opt_out']
    print('PostgreSQL reconnect, Redis reminder removal, repeated messages and new AWB passed')
finally:
    if opened and ids:opened[-1].redis.zrem('ndr:due',*ids)
    for db in opened:
        try:db.db.close()
        except Exception:pass
    admin.sql('DROP SCHEMA '+schema+' CASCADE')
    admin.db.close()

