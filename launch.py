import subprocess, time, socket, os
from dotenv import load_dotenv
load_dotenv('.env',encoding='utf-8-sig')
import uvicorn

def listening(port):
    with socket.socket() as sock:
        sock.settimeout(.2)
        return sock.connect_ex(('127.0.0.1',port))==0

if __name__=='__main__':
    if listening(3182):raise SystemExit('Desk already listening at http://127.0.0.1:3182')
    child=None
    try:
        if not listening(3181):
            child=subprocess.Popen(['node','local.js'])
            for _ in range(100):
                if listening(3181):break
                if child.poll() is not None:raise SystemExit('Demo backend failed')
                time.sleep(.1)
        print('Open http://127.0.0.1:3182',flush=True)
        uvicorn.run('rescue.api:app',host=os.getenv('DESK_HOST','127.0.0.1'),port=3182,access_log=False)
    finally:
        if child and child.poll() is None:child.terminate();child.wait()

