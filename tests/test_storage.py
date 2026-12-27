import os,time,uuid
import pytest
from rescue.store import Store
from rescue.service import Desk
from rescue.graph import REMIND, ESCALATE

@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"),reason="optional PostgreSQL and Redis test")
def test_restart_with_redis():
    def connect():return Store(os.environ['TEST_DATABASE_URL'],os.environ['TEST_REDIS_URL'])
    desk=Desk(connect())
    creation=desk.start({'city':'Delhi'},now=time.time()-REMIND-1)
    sid=creation['id']
    desk.tick()
    assert desk.db.get('session',sid)['reminders']==1
    desk.db.db.close()
    second=Desk(connect())
    row=second.db.get('session',sid)
    assert sid in second.db.due(row['due'])
    assert second.turn(sid,'tick',now=row['due'])['outcome']=='no_reply'
    assert second.db.redis.zscore('ndr:due',sid) is None
    key=uuid.uuid4().hex
    second.db.queue(key,{'event':'mock'})
    assert key in second.db.queued()
    second.db.put('queue',key,{'done':True})
    second.db.db.close()

