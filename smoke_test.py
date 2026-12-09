"""Disposable local subprocess smoke test; no network providers or real customer data."""
import json, os, secrets, socket, subprocess, sys, tempfile, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from pathlib import Path

def run():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    base = f'http://localhost:{port}'
    owner, invite = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory() as tmp:
        env = {k:v for k,v in os.environ.items() if not k.startswith(('STRIPE_', 'OPENAI_', 'ENABLE_', 'RENDER_'))}
        env.update(PORT=str(port), HOST='127.0.0.1', DATABASE_PATH=str(Path(tmp)/'test.sqlite3'), PUBLIC_BASE_URL=base, OWNER_ACCESS_TOKEN=owner, BETA_INVITE_CODE=invite, REGISTRATION_MODE='invite', STRIPE_MODE='test', ENABLE_LIVE_BILLING='0', ENABLE_DAILY_OPS='0', ENABLE_AI_OPS='0')
        p = subprocess.Popen([sys.executable, str(Path(__file__).with_name('server.py'))], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        def req(path, payload=None, headers=None):
            h = dict(headers or {})
            data = None if payload is None else json.dumps(payload).encode()
            if data is not None: h['Content-Type']='application/json'
            try:
                with urlopen(Request(base+path, data=data, headers=h), timeout=3) as r:
                    return r.status, json.load(r), r.headers
            except HTTPError as e:
                return e.code, json.load(e), e.headers
        def check(label, condition):
            if not condition: raise AssertionError(label)
            print('PASS:', label)
        try:
            for _ in range(50):
                try:
                    if req('/healthz')[0]==200: break
                except (URLError, OSError): time.sleep(.1)
            check('Backend starts and health check succeeds', req('/healthz')[1]=={'status':'ok'})
            cfg = req('/api/config')[1]
            check('AI and billing off; invitation gate on', not cfg['ai'] and not cfg['billing'] and cfg['registration_mode']=='invite')
            user={'name':'Synthetic Tester','email':'synthetic@example.invalid','password':'synthetic password 123'}
            check('No invitation rejected', req('/api/register',user)[0]==403)
            status, data, h = req('/api/register',dict(user,invite=invite))
            check('Valid invitation creates Basic account', status==200 and data['state']['plan']=='basic')
            cookie={'Cookie':h['Set-Cookie'].split(';')[0]}
            check('Session retrieves synthetic account', req('/api/me',headers=cookie)[1]['user']['email']==user['email'])
            check('Unauthenticated owner access rejected', req('/api/owner')[0]==401)
            auth={'Authorization':'Bearer '+owner}
            status, report, _=req('/api/owner/run',{},auth)
            check('Owner runs report with 25 management roles', status==200 and len(report['agents'])==25)
            check('Owner can pause management reports', req('/api/owner/pause',{'paused':True},auth)[0]==200 and req('/api/owner',headers=auth)[1]['paused'])
        finally:
            p.terminate(); p.wait(timeout=5)
if __name__=='__main__': run()
