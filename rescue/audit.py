"""Tenant-specific operation history. Never log request bodies, URLs or credentials."""
import json
import time
import uuid
from contextvars import ContextVar
from contextlib import contextmanager
from .store import digest

_current=ContextVar('tms_history',default=None)


def bucket(api,awb):
    return 'audit:'+digest(api.tenant+'|'+awb)


@contextmanager
def tracking(api,awb):
    token=_current.set((api,awb))
    try:
        yield
    finally:
        _current.reset(token)


def record(operation,result,attempt=None,code=None):
    ctx=_current.get()
    if ctx is None:return
    api,awb=ctx
    item=dict(at=time.time(),source='API',title=operation,result=result,attempt=attempt,code=code)
    api.store.put(bucket(api,awb),str(uuid.uuid4()),item)


def history(api,awb):
    return [json.loads(row[0]) for row in api.store.sql(
        'SELECT body FROM rescue_records WHERE bucket=?',(bucket(api,awb),))]

