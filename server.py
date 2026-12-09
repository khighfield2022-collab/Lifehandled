"""Local development server. Deploy behind HTTPS and a production reverse proxy.
No third-party Python packages required. See README.md before public use.
"""
import os, json, sqlite3, secrets, hashlib, hmac, time, re, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from urllib.request import Request, urlopen
from urllib.parse import urlencode, urlsplit
from urllib.error import HTTPError
from datetime import datetime, timezone
import operations
ROOT=Path(__file__).resolve().parent
DB=os.getenv('DATABASE_PATH',str(ROOT/'lifehandled.sqlite3'))
BASE=(os.getenv('PUBLIC_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or 'http://localhost:8080').rstrip('/')
REGISTRATION_MODE=os.getenv('REGISTRATION_MODE','open' if BASE.startswith('http://localhost:') else 'closed')
BETA_INVITE=os.getenv('BETA_INVITE_CODE','')
AI=os.getenv('OPENAI_API_KEY',''); MODEL=os.getenv('OPENAI_MODEL','gpt-4.1-mini')
STRIPE=os.getenv('STRIPE_SECRET_KEY',''); PRICES={p:os.getenv('STRIPE_'+p.upper()+'_PRICE_ID','') for p in ('pro','family')}
WEBHOOK=os.getenv('STRIPE_WEBHOOK_SECRET',''); OWNER=os.getenv('OWNER_ACCESS_TOKEN','')
STRIPE_MODE=os.getenv('STRIPE_MODE','test')
LIVE_ALLOWED=os.getenv('ENABLE_LIVE_BILLING')=='1' and REGISTRATION_MODE=='open'
BILLING=bool(WEBHOOK and all(PRICES.values()) and len(set(PRICES.values()))==2 and ((STRIPE_MODE=='test' and STRIPE.startswith(('sk_test_','rk_test_'))) or (STRIPE_MODE=='live' and LIVE_ALLOWED and BASE.startswith('https://') and STRIPE.startswith(('sk_live_','rk_live_')))))
EXPECTED_CENTS={'pro':999,'family':1999}
AI_OPS=os.getenv('ENABLE_AI_OPS')=='1'
CHECKOUT_LOCK=threading.Lock()
LIMITS={'basic':5,'pro':100,'family':300}
AGENTS={'daily': 'Create a prioritized daily plan; help draft messages and organize tasks.', 'chronos': 'Organize appointments using supplied dates; identify conflicts without booking or setting alarms.', 'remind': 'Extract supplied deadlines into a checklist; never claim to send reminders.', 'organize': 'Organize documents and belongings; summarize redacted paperwork and flag uncertain obligations.', 'simplify': 'Break a problem into manageable steps; flag scam warning signs and explain independent verification.', 'penny': 'Create a household budget using supplied figures; distinguish fixed and variable expenses.', 'saver': 'Identify possible savings, compare recurring costs and verify cancellation terms.', 'billbot': 'Create a bill checklist with supplied amounts and dates; never pay or access accounts.', 'debtfree': 'Explain debt payoff methods and estimate examples using supplied figures; no individualized legal or investment advice.', 'dealfinder': 'Compare supplied options by price, features and return policy; never invent live prices.', 'homebase': 'Organize chores and household routines; assign realistic priorities.', 'chef': 'Suggest recipes and meal plans; note allergies and food safety where relevant.', 'cart': 'Make a grocery checklist by aisle using supplied meal plans and budget.', 'family': 'Create household schedules and shared task suggestions without contacting family members.', 'fixit': 'Suggest safe basic maintenance and when to hire a professional; avoid hazardous repair instructions.', 'career': 'Plan job searches and applications; never fabricate openings or experience.', 'resume': 'Draft truthful résumé bullets using supplied experience; use placeholders for missing facts.', 'interview': 'Create realistic practice questions and answer frameworks based on supplied experience.', 'professor': 'Explain concepts and offer practice examples; distinguish uncertain claims.', 'skillset': 'Plan a practical learning path with milestones and exercises.', 'wellness': 'Offer general wellness education, not diagnosis or treatment; flag urgent symptoms for professional help.', 'fit': 'Suggest general, adaptable fitness routines; recommend professional input for health concerns.', 'nutri': 'Provide general nutrition education and balanced meal ideas; no medical nutrition prescriptions.', 'rest': 'Suggest general sleep habits; recommend medical evaluation for persistent problems.', 'motivate': 'Help define a realistic goal, small milestones and a progress check.', 'money': 'Identify possible savings, compare recurring costs and verify cancellation terms.', 'personal': 'Create a prioritized daily plan; help draft messages and organize tasks.', 'paperwork': 'Organize documents and belongings; summarize redacted paperwork and flag uncertain obligations.', 'shopping': 'Compare supplied options by price, features and return policy; never invent live prices.', 'communication': 'Create a prioritized daily plan; help draft messages and organize tasks.', 'scam': 'Break a problem into manageable steps; flag scam warning signs and explain independent verification.', 'household': 'Organize chores and household routines; assign realistic priorities.'}
LOCK=threading.Lock(); RATE={}
def month():return datetime.now(timezone.utc).strftime('%Y-%m')
def db():
 c=sqlite3.connect(DB,timeout=20);c.row_factory=sqlite3.Row;return c
with db() as c:c.executescript('''CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,name TEXT,email TEXT UNIQUE,salt TEXT,pw TEXT,plan TEXT DEFAULT 'basic',usage INTEGER DEFAULT 0,month TEXT,tasks TEXT DEFAULT '[]',history TEXT DEFAULT '[]',stripe_customer TEXT);CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid TEXT,expires INTEGER);''')
with db() as c:operations.init(c)
def config_flags():return {'ai':bool(AI),'ai_operations':bool(AI and AI_OPS),'billing':BILLING,'webhooks':bool(WEBHOOK),'owner_access':len(OWNER)>=32,'https':BASE.startswith('https://'),'registration_mode':REGISTRATION_MODE,'stripe_test_mode':STRIPE_MODE=='test'}
def verify_webhook(body,header,secret,now=None):
 try:
  parts=[p.split('=',1) for p in header.split(',')]; stamp=int(next(v for k,v in parts if k=='t'))
  if abs((time.time() if now is None else now)-stamp)>300:return False
  expected=hmac.new(secret.encode(),str(stamp).encode()+b'.'+body,hashlib.sha256).hexdigest()
  return bool(secret) and any(k=='v1' and hmac.compare_digest(expected,v) for k,v in parts)
 except (ValueError,StopIteration):return False
def password(p,s):return hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex()
def tokenhash(t):return hashlib.sha256(t.encode()).hexdigest()
def external(url,key,data=None,form=False,idempotency=None):
 headers={'Authorization':'Bearer '+key}; payload=None
 if idempotency:headers['Idempotency-Key']=idempotency
 if data is not None:payload=(urlencode(data) if form else json.dumps(data)).encode();headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
 try:
  with urlopen(Request(url,data=payload,headers=headers),timeout=45) as response:return json.load(response)
 except HTTPError as e:raise ValueError('Provider request failed (HTTP '+str(e.code)+'). Check server configuration.') from None
 except Exception:raise ValueError('Provider unavailable. Please try again.') from None
def generate_ops(payload):
 result=external('https://api.openai.com/v1/responses',AI,{'model':MODEL,'instructions':'Produce a JSON object whose keys exactly match all 25 supplied roles and whose values are concise operational drafts (max 65 words each). Use only aggregate metrics and configuration supplied. Do not invent facts, claim completed actions, include personal data, promise outcomes, or give professional advice. No external actions. LEDGER must label estimates, not actual cash. NEXUS should prioritize the next three actions.','input':json.dumps(payload),'text':{'format':{'type':'json_object'}},'max_output_tokens':4200,'store':False})
 raw=''.join(c.get('text','') for o in result.get('output',[]) if o.get('type')=='message' for c in o.get('content',[]) if c.get('type')=='output_text')
 return json.loads(raw)
def daily_report():
 with db() as c:
  if operations.paused(c):raise ValueError('Management operations are paused by the owner.')
 return operations.run_daily(db,month(),config_flags(),generate_ops if AI and AI_OPS else None)
def owner_controls(report):
 with db() as c:
  report['paused']=operations.paused(c)
  report['campaign']=operations.campaign(c)
  report['decisions']=operations.decisions(c,report.get('day') or report.get('last_daily_run'))
 return report
def stripe(path,data=None,idempotency=None):return external('https://api.stripe.com/v1/'+path,STRIPE,data,True,idempotency)
def validate_price(plan):
 price=stripe('prices/'+PRICES[plan]); recurring=price.get('recurring') or {}
 if (price.get('id')!=PRICES[plan] or price.get('active') is not True or price.get('livemode')!=(STRIPE_MODE=='live') or price.get('currency')!='usd' or price.get('unit_amount')!=EXPECTED_CENTS[plan] or price.get('type')!='recurring' or recurring.get('interval')!='month' or recurring.get('interval_count')!=1 or recurring.get('usage_type')!='licensed' or price.get('billing_scheme')!='per_unit' or price.get('transform_quantity')):
  raise ValueError('Membership price configuration does not match the advertised monthly price. Contact support.')
 return price

def sync_plan(u):
 if not BILLING or not u['stripe_customer']:return u
 subs=stripe('subscriptions?'+urlencode({'customer':u['stripe_customer'],'status':'all','limit':100}));active='basic'
 for s in subs.get('data',[]):
  if s.get('status') not in ('active','trialing'):continue
  for item in s.get('items',{}).get('data',[]):
   for p,price in PRICES.items():
    if item.get('price',{}).get('id')==price and LIMITS[p]>LIMITS[active]:active=p
 with db() as c:c.execute('UPDATE users SET plan=? WHERE id=?',(active,u['id']));return c.execute('SELECT * FROM users WHERE id=?',(u['id'],)).fetchone()
def workspace(u):return {'plan':u['plan'],'usage':u['usage'] if u['month']==month() else 0,'month':month(),'tasks':json.loads(u['tasks']),'history':json.loads(u['history'])}
def account(u):return {'user':{'name':u['name'],'email':u['email']},'state':workspace(u)}
class Handler(BaseHTTPRequestHandler):
 def send_json(self,status,obj,cookie=None):
  b=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(b))); 
  if cookie:self.send_header('Set-Cookie',cookie)
  self.end_headers();self.wfile.write(b)
 def cookie(self):
  c=SimpleCookie();c.load(self.headers.get('Cookie',''));return c['lh_session'].value if 'lh_session' in c else ''
 def user(self):
  with db() as c:return c.execute('SELECT users.* FROM users JOIN sessions ON users.id=sessions.uid WHERE token=? AND expires>?',(tokenhash(self.cookie()),int(time.time()))).fetchone()
 def login_cookie(self,uid):
  t=secrets.token_urlsafe(32)
  with db() as c:c.execute('INSERT INTO sessions VALUES(?,?,?)',(tokenhash(t),uid,int(time.time())+86400*7))
  return 'lh_session='+t+'; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800'+('; Secure' if BASE.startswith('https://') else '')
 def is_owner(self):
  return len(OWNER)>=32 and hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+OWNER)
 def webhook(self):
  if not BILLING or not WEBHOOK:return self.send_json(503,{'error':'Webhook not configured'})
  n=int(self.headers.get('Content-Length','0'))
  if not 0<n<=1000000:return self.send_json(413,{'error':'Invalid size'})
  body=self.rfile.read(n)
  if not verify_webhook(body,self.headers.get('Stripe-Signature',''),WEBHOOK):return self.send_json(400,{'error':'Invalid signature'})
  e=json.loads(body); eid=e['id']; typ=e['type']; obj=e['data']['object']
  with db() as c:
   if c.execute('SELECT 1 FROM stripe_events WHERE id=?',(eid,)).fetchone():return self.send_json(200,{'ok':True,'duplicate':True})
   u=c.execute('SELECT * FROM users WHERE stripe_customer=?',(obj.get('customer'),)).fetchone()
  if typ in ('checkout.session.completed','checkout.session.async_payment_succeeded','customer.subscription.created','customer.subscription.updated','customer.subscription.deleted','invoice.paid','invoice.payment_failed') and u:
   sync_plan(u)
  with db() as c:c.execute('INSERT OR IGNORE INTO stripe_events VALUES(?,?)',(eid,int(time.time())))
  return self.send_json(200,{'ok':True})
 def do_GET(self):
  path=urlsplit(self.path).path
  try:
   if path=='/healthz':
    with db() as c:c.execute('SELECT 1').fetchone()
    return self.send_json(200,{'status':'ok'})
   if path=='/api/owner':
    if not self.is_owner():return self.send_json(401,{'error':'Owner authentication required'})
    with db() as c:
     report=operations.build(c,month(),config_flags());last=c.execute('SELECT day,report FROM ops_runs ORDER BY day DESC LIMIT 1').fetchone()
    report['last_daily_run']=last['day'] if last else None
    if last:
     saved=json.loads(last['report'])
     if {a['name'] for a in saved.get('agents',[])}==set(operations.AGENTS):
      report['agents']=saved['agents'];report['mode']=saved.get('mode','rule-based')
     else:report['last_daily_run']=None
    return self.send_json(200,owner_controls(report))
   if path=='/api/config':return self.send_json(200,{'server':True,'ai':bool(AI),'billing':BILLING,'registration_mode':REGISTRATION_MODE})
   if path=='/api/me':
    u=self.user();return self.send_json(200,account(sync_plan(u)) if u else {'user':None})
   if path not in ('/','/index.html','/owner','/owner.html'):return self.send_json(404,{'error':'Not found'})
   b=(ROOT/('owner.html' if path.startswith('/owner') else 'index.html')).read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(b)
  except Exception as e:self.send_json(503,{'error':str(e) if isinstance(e,ValueError) else 'Service unavailable'})
 def do_POST(self):
  path=urlsplit(self.path).path.removeprefix('/api/')
  try:
   if path=='stripe/webhook':return self.webhook()
   origin=self.headers.get('Origin'); allowed={BASE}
   if origin and origin not in allowed:return self.send_json(403,{'error':'Invalid origin'})
   if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.send_json(415,{'error':'JSON required'})
   n=int(self.headers.get('Content-Length','0')); 
   if n<0 or n>1000000:return self.send_json(413,{'error':'Request too large'})
   d=json.loads(self.rfile.read(n) or b'{}');
   if not isinstance(d,dict):raise ValueError('Invalid request')
   if path=='owner/run':
    if not self.is_owner():return self.send_json(401,{'error':'Owner authentication required'})
    return self.send_json(200,owner_controls(daily_report()))
   if path in ('owner/pause','owner/decision','owner/campaign'):
    if not self.is_owner():return self.send_json(401,{'error':'Owner authentication required'})
    with db() as c:
     if path=='owner/pause':
      if type(d.get('paused')) is not bool:raise ValueError('Invalid pause setting')
      operations.set_paused(c,d['paused'])
     elif path=='owner/campaign':operations.campaign_update(c,d)
     else:operations.decision(c,d.get('day'),d.get('agent'),d.get('status'))
    return self.send_json(200,{'ok':True})
   if path in ('register','login'):
    ip=self.client_address[0];now=time.time()
    with LOCK:
     hits=[t for t in RATE.get(ip,[]) if now-t<60];
     if len(hits)>=10:return self.send_json(429,{'error':'Too many attempts. Try again in a minute.'})
     RATE[ip]=hits+[now]
    if path=='register' and REGISTRATION_MODE!='open':
     if REGISTRATION_MODE!='invite' or len(BETA_INVITE)<32:return self.send_json(403,{'error':'New registrations are closed.'})
     code=d.get('invite','')
     if not isinstance(code,str) or len(code)>256 or not hmac.compare_digest(code.encode(),BETA_INVITE.encode()):return self.send_json(403,{'error':'A valid beta invitation is required.'})
    email=str(d.get('email','')).strip().lower();pw=str(d.get('password',''));name=str(d.get('name','')).strip()[:80]
    if len(pw)>256 or len(email)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise ValueError('Enter a valid email and password.')
    with db() as c:
     u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
     if path=='register':
      if not name or len(pw)<12:raise ValueError('Enter a name and a password of at least 12 characters.')
      if u:raise ValueError('Account already exists. Sign in instead.')
      uid=secrets.token_hex(16);salt=secrets.token_hex(16);c.execute('INSERT INTO users(id,name,email,salt,pw,month) VALUES(?,?,?,?,?,?)',(uid,name,email,salt,password(pw,salt),month()));u=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone()
     elif not u or not hmac.compare_digest(password(pw,u['salt']),u['pw']):return self.send_json(401,{'error':'Email or password is incorrect.'})
    u=sync_plan(u);return self.send_json(200,account(u),self.login_cookie(u['id']))
   u=self.user()
   if not u:return self.send_json(401,{'error':'Sign in first.'})
   if path=='logout':
    with db() as c:c.execute('DELETE FROM sessions WHERE token=?',(tokenhash(self.cookie()),))
    return self.send_json(200,{'ok':True},'lh_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0')
   if path=='workspace':
    tasks=d.get('tasks',[]);hist=d.get('history',[])
    if not isinstance(tasks,list) or not isinstance(hist,list) or len(tasks)>500 or len(hist)>30:raise ValueError('Workspace limit exceeded.')
    clean=[]
    for t in tasks:
     if not isinstance(t,dict) or not re.fullmatch(r'[a-zA-Z0-9.\-]{1,80}',str(t.get('id',''))):raise ValueError('Invalid task.')
     date=str(t.get('date',''))
     if date and not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date):raise ValueError('Invalid due date.')
     clean.append({'id':t['id'],'text':str(t.get('text',''))[:200],'date':date,'done':bool(t.get('done'))})
    cleanh=[{'agent':str(h.get('agent',''))[:80],'date':str(h.get('date',''))[:80],'result':str(h.get('result',''))[:20000]} for h in hist if isinstance(h,dict)]
    with db() as c:c.execute('UPDATE users SET tasks=?,history=? WHERE id=?',(json.dumps(clean),json.dumps(cleanh),u['id']))
    return self.send_json(200,{'ok':True})
   if path=='agent':
    if not AI:raise ValueError('Live AI is not configured. The owner must set OPENAI_API_KEY.')
    agent=d.get('agent');p=str(d.get('prompt','')).strip()
    if agent not in AGENTS or not p or len(p)>6000:raise ValueError('Invalid assistant or request.')
    u=sync_plan(u);uid=u['id'];m=month()
    with db() as c:
     c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone();usage=r['usage'] if r['month']==m else 0
     if usage>=LIMITS[r['plan']]:return self.send_json(429,{'error':'Monthly limit reached.'})
     c.execute('UPDATE users SET usage=?,month=? WHERE id=?',(usage+1,m,uid))
    try:
     result=external('https://api.openai.com/v1/responses',AI,{'model':MODEL,'instructions':'You are a LIFEHANDLED AI assistant. '+AGENTS[agent]+' Give practical, concise, accurate help. You cannot browse, access external accounts, schedule notifications, purchase, or send messages. Never claim you have done so. Ask users to redact sensitive details. If an urgent safety issue is described, recommend appropriate professional or emergency help.','input':p,'max_output_tokens':1100,'store':False})
     reply='\n'.join(c.get('text','') for o in result.get('output',[]) if o.get('type')=='message' for c in o.get('content',[]) if c.get('type')=='output_text').strip()
     if not reply:raise ValueError('No text returned; try a shorter request.')
    except Exception:
     with db() as c:c.execute('UPDATE users SET usage=MAX(usage-1,0) WHERE id=? AND month=?',(uid,m))
     raise
    with db() as c:r=c.execute('SELECT usage,plan FROM users WHERE id=?',(uid,)).fetchone()
    return self.send_json(200,{'result':reply,'usage':r['usage'],'plan':r['plan']})
   if path in ('checkout','portal'):
    if not BILLING:raise ValueError('Stripe billing is not configured.')
    u=sync_plan(u);cid=u['stripe_customer']
    if path=='portal':
     if not cid:raise ValueError('No billing account exists.')
     return self.send_json(200,{'url':stripe('billing_portal/sessions',{'customer':cid,'return_url':BASE+'/'})['url']})
    p=d.get('plan');
    if p not in PRICES:raise ValueError('Invalid membership.')
    validate_price(p)
    if u['plan']!='basic':raise ValueError('Manage your existing subscription in the billing portal.')
    with CHECKOUT_LOCK:
     u=sync_plan(self.user());cid=u['stripe_customer']
     if u['plan']!='basic':raise ValueError('Manage your existing subscription in the billing portal.')
     if not cid:
      cid=stripe('customers',{'email':u['email'],'name':u['name'],'metadata[lifehandled_id]':u['id']},'lh-customer-'+u['id'])['id']
      with db() as c:c.execute('UPDATE users SET stripe_customer=? WHERE id=?',(cid,u['id']))
     with db() as c:pending=c.execute('SELECT * FROM pending_checkout WHERE uid=?',(u['id'],)).fetchone()
     if pending:
      old=stripe('checkout/sessions/'+pending['session_id'])
      if old.get('status')=='open':
       if pending['plan']==p:return self.send_json(200,{'url':old['url']})
       stripe('checkout/sessions/'+pending['session_id']+'/expire',{})
      elif old.get('status')=='complete':
       if sync_plan(u)['plan']!='basic':raise ValueError('Your subscription already exists. Use the billing portal.')
       raise ValueError('Previous checkout completed. Contact support if your membership is not active.')
     # Persist the request key before calling Stripe, so a crash can retry safely.
     with db() as c:
      c.execute('CREATE TABLE IF NOT EXISTS checkout_attempts(uid TEXT PRIMARY KEY,plan TEXT,key TEXT)')
      attempt=c.execute('SELECT * FROM checkout_attempts WHERE uid=?',(u['id'],)).fetchone()
      if attempt and attempt['plan']!=p:raise ValueError('A previous checkout is unresolved. Retry the same membership first.')
      key=attempt['key'] if attempt else 'lh-checkout-'+secrets.token_hex(16)
      c.execute('INSERT OR IGNORE INTO checkout_attempts VALUES(?,?,?)',(u['id'],p,key))
     session=stripe('checkout/sessions',{'mode':'subscription','customer':cid,'line_items[0][price]':PRICES[p],'line_items[0][quantity]':'1','success_url':BASE+'/?checkout=success','cancel_url':BASE+'/?checkout=cancel','client_reference_id':u['id']},key)
     with db() as c:
      c.execute('INSERT OR REPLACE INTO pending_checkout VALUES(?,?,?,?)',(u['id'],p,session['id'],session.get('expires_at',0)))
      c.execute('DELETE FROM checkout_attempts WHERE uid=?',(u['id'],))
     return self.send_json(200,{'url':session['url']})
   return self.send_json(404,{'error':'Not found'})
  except (ValueError,TypeError,KeyError) as e:return self.send_json(400,{'error':str(e) if isinstance(e,ValueError) else 'Invalid request'})
  except Exception as e:print(type(e).__name__,flush=True);return self.send_json(500,{'error':'Unexpected server error. Try again.'})
def ops_loop():
 while True:
  try:
   from zoneinfo import ZoneInfo
   with db() as c: is_paused=operations.paused(c)
   if not is_paused and datetime.now(ZoneInfo('America/Detroit')).hour>=7:daily_report()
  except Exception as e:print('Operations run failed:',type(e).__name__,flush=True)
  time.sleep(60)
if __name__=='__main__':
 if os.getenv('ENABLE_DAILY_OPS')=='1':threading.Thread(target=ops_loop,daemon=True).start()
 port=int(os.getenv('PORT','8080'));print(f'LIFEHANDLED AI on http://localhost:{port}',flush=True);ThreadingHTTPServer((os.getenv('HOST','127.0.0.1'),port),Handler).serve_forever()
