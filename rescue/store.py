import json,os,time,sqlite3,threading,contextlib,hashlib
from urllib.parse import urlsplit,unquote
def digest(text):return hashlib.sha256(text.encode()).hexdigest()
class Store:
    def __init__(self,url='',redis_url='',path='agent.sqlite'):
        self.pg=bool(url)
        self.guard=threading.RLock()
        self.locks={}
        if url:
            import pg8000.dbapi
            u=urlsplit(url)
            self.db=pg8000.dbapi.connect(host=u.hostname,user=unquote(u.username),password=unquote(u.password or ''),port=u.port or 5432,database=u.path[1:])
            self.db.autocommit=True
        else:self.db=sqlite3.connect(path,check_same_thread=False,isolation_level=None)
        self.redis=None
        if redis_url:
            import redis
            self.redis=redis.Redis.from_url(redis_url,decode_responses=True)
            self.redis.ping()
        self.sql('CREATE TABLE IF NOT EXISTS rescue_records (bucket TEXT, name TEXT, body TEXT NOT NULL, due DOUBLE PRECISION, PRIMARY KEY(bucket,name))')
        self.sql('CREATE INDEX IF NOT EXISTS rescue_due ON rescue_records(bucket,due)')
    def sql(self,query,args=()):
        with self.guard:
            cur=self.db.cursor()
            try:
                cur.execute(query.replace('?','%s') if self.pg else query,args)
                return list(cur.fetchall()) if cur.description else cur.rowcount
            finally:cur.close()
    def get(self,b,k,default=None):
        rows=self.sql('SELECT body FROM rescue_records WHERE bucket=? AND name=?',(b,k))
        return json.loads(rows[0][0]) if rows else default
    def put(self,b,k,obj,due=None,once=False):
        tail='NOTHING' if once else 'UPDATE SET body=excluded.body,due=excluded.due'
        return self.sql('INSERT INTO rescue_records(bucket,name,body,due) VALUES(?,?,?,?) ON CONFLICT(bucket,name) DO '+tail,(b,k,json.dumps(obj,ensure_ascii=False),due))
    def save(self,s):
        self.put('session',s['id'],s,s.get('due'))
        if self.redis:
            if s.get('due') is None:self.redis.zrem('ndr:due',s['id'])
            else:self.redis.zadd('ndr:due',{s['id']:s['due']})
    def due(self,now):
        keys={r[0] for r in self.sql("SELECT name FROM rescue_records WHERE bucket='session' AND due<=?",(now,))}
        if self.redis:keys.update(self.redis.zrangebyscore('ndr:due',0,now))
        return keys
    def lock(self,key):
        if self.redis:return self.redis.lock('ndr:lock:'+key,timeout=240,blocking_timeout=60)
        with self.guard:return self.locks.setdefault(key,threading.RLock())
    def throttle(self,tenant):
        with self.lock('rate:'+tenant):
            if self.redis:
                key='ndr:rate:'+tenant
                wait=self.redis.pttl(key)
                if wait>0:time.sleep(wait/1000)
                self.redis.set(key,'1',px=2050)
            else:
                time.sleep(max(0,self.get('next',tenant,0)-time.time()))
                self.put('next',tenant,time.time()+2.05)
    def queue(self,mid,event):
        if self.put('queue',mid,event,time.time(),once=True) and self.redis:self.redis.rpush('ndr:inbound',mid)
    def queued(self):
        ids=[]
        if self.redis:
            while len(ids)<25 and (item:=self.redis.lpop('ndr:inbound')):ids.append(item)
        ids.extend(x[0] for x in self.sql("SELECT name FROM rescue_records WHERE bucket='queue' AND due<=? ORDER BY due LIMIT 25",(time.time(),)))
        return list(dict.fromkeys(ids))

