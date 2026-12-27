import subprocess, time, socket, os
from dotenv import load_dotenv
load_dotenv('.env',encoding='utf-8-sig')
import uvicorn

def listening(port):
    with socket.socket() as sock:
        sock.settimeout(.2)
        return sock.connect_ex(('127.0.0.1',port))==0

if __name__=='__main__':
    public_url = os.getenv('RENDER_EXTERNAL_URL')
    port = int(os.getenv('PORT', '3182')) if public_url else 3182
    if public_url:
        # The public sandbox must never connect to live services or shared storage.
        for key in ('AGENT_API_KEY','WHATSAPP_ENABLED','ENABLE_EVAL','DATABASE_URL','REDIS_URL'):
            os.environ[key] = ''
        os.environ['TMS_KEY'] = os.environ.pop('RENDER_SANDBOX_TMS_KEY', '')
        from hashlib import sha256
        os.environ['TRAINING_TENANT'] = sha256(os.environ['TMS_KEY'].encode()).hexdigest()
        if os.environ['TMS_KEY'] and os.getenv('PUBLIC_TRAINING_EDITS') == 'true':
            os.environ['AGENT_API_KEY'] = os.environ.pop('TRAINING_CHAT_API_KEY', '')
            os.environ['AI_MODEL'] = 'nvidia/nemotron-3.5-lightning:free'
        os.environ.update(DEMO_DB='/tmp/reference.sqlite', AGENT_DB='/tmp/agent.sqlite')
    if port == 3181 or listening(port):raise SystemExit(f'Desk port {port} is unavailable')
    child=None
    try:
        if not listening(3181):
            child_env = os.environ.copy()
            if public_url:
                child_env.pop('TMS_KEY', None)
                child_env.pop('AGENT_API_KEY', None)
                child_env.pop('TRAINING_CHAT_API_KEY', None)
            child=subprocess.Popen(['node','local.js'],env=child_env)
            for _ in range(100):
                if listening(3181):break
                if child.poll() is not None:raise SystemExit('Demo backend failed')
                time.sleep(.1)
        print('Open', public_url or 'http://127.0.0.1:3182', flush=True)
        host = '0.0.0.0' if public_url else os.getenv('DESK_HOST','127.0.0.1')
        uvicorn.run('rescue.api:app',host=host,port=port,access_log=False)
    finally:
        if child and child.poll() is None:child.terminate();child.wait()

