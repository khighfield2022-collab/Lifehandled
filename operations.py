"""Owner-only operations, no outbound actions or customer content."""
import json, os, time, threading
RUN_LOCK=threading.Lock()
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
AGENTS = {'ATLAS': ('Executive leadership', 'Review business readiness and identify the highest-priority owner decision.'), 'TITAN': ('Operations leadership', 'Recommend one process improvement and define a measurable success criterion.'), 'VISIONARY': ('Strategy', 'Draft one testable positioning hypothesis for the service.'), 'NEXUS': ('Agent coordination', 'Prioritize the next three actions using aggregate metrics and readiness flags.'), 'GUARDIAN': ('Risk oversight', 'Review privacy, billing and security readiness; recommend a safety check.'), 'VIRAL': ('Social marketing', 'Draft a truthful educational social post with an opt-in call to action.'), 'HUNTER': ('Customer research', 'Propose an opt-in customer discovery experiment; do not scrape or contact anyone.'), 'CLOSER': ('Sales', 'Draft a non-deceptive membership comparison or upgrade message.'), 'STUDIO': ('Content production', 'Draft an educational content concept and production checklist.'), 'MAGNET': ('Advertising', 'Design a small acquisition experiment with a proposed spending cap for owner review; spend nothing.'), 'CONCIERGE': ('Onboarding', 'Draft an onboarding checklist explaining demo vs live functionality.'), 'SUPPORT': ('Customer service', 'Draft a useful FAQ improvement; escalate unresolved support issues.'), 'RESOLVE': ('Complaints', 'Draft a complaint triage and escalation procedure; do not issue refunds.'), 'LOYALTY': ('Retention', 'Suggest an optional customer feedback experiment and clear cancellation guidance.'), 'FEEDBACK': ('Customer research', 'Draft an opt-in feedback question and evaluation rubric.'), 'CODE': ('Engineering', 'Suggest a code review or regression test; do not alter production.'), 'SENTINEL': ('Security', 'Recommend a security configuration or backup check; do not access secrets.'), 'AUTOMATE': ('Workflow design', 'Propose a bounded, permission-aware automation with failure handling.'), 'CLOUD': ('Infrastructure', 'Draft an uptime, persistence and recovery verification checklist.'), 'DEBUG': ('Troubleshooting', 'Recommend one reproducible diagnostic step; do not claim an incident occurred.'), 'LEDGER': ('Bookkeeping', 'Report estimated recurring list-price revenue only; never equate it to cash or profit.'), 'REVENUE': ('Subscription analysis', 'Compare aggregate paid-plan counts and recommend a billing reconciliation check.'), 'RADAR': ('Market research', 'Propose a research question and verification plan; do not invent findings.'), 'PULSE': ('Analytics', 'Interpret the provided usage totals without inventing trends.'), 'EMPIRE': ('Expansion', 'Recommend a milestone that must be met before expanding to another market.')}
def init(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS campaign_progress(day INTEGER PRIMARY KEY,state TEXT NOT NULL,views INTEGER NOT NULL,clicks INTEGER NOT NULL,signups INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS ops_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE IF NOT EXISTS ops_decisions(day TEXT,agent TEXT,status TEXT NOT NULL,updated INTEGER NOT NULL,PRIMARY KEY(day,agent)); CREATE TABLE IF NOT EXISTS ops_runs(day TEXT PRIMARY KEY,created INTEGER,report TEXT); CREATE TABLE IF NOT EXISTS stripe_events(id TEXT PRIMARY KEY,created INTEGER); CREATE TABLE IF NOT EXISTS pending_checkout(uid TEXT PRIMARY KEY,plan TEXT,session_id TEXT,expires INTEGER);''')
def metrics(c,month):
 counts={p:0 for p in ('basic','pro','family')}
 for r in c.execute('SELECT plan,COUNT(*) AS n FROM users GROUP BY plan'):
  if r['plan'] in counts:counts[r['plan']]=r['n']
 usage=c.execute('SELECT COALESCE(SUM(usage),0) FROM users WHERE month=?',(month,)).fetchone()[0]
 return {'accounts':sum(counts.values()),'plans':counts,'paid_plan_accounts':counts['pro']+counts['family'],'estimated_mrr_cents':counts['pro']*999+counts['family']*1999,'requests_this_month':usage}
def build(c,month,config):
 m=metrics(c,month); p=m['paid_plan_accounts']; total=m['accounts']; paid=m['estimated_mrr_cents']/100
 actions={name:instruction+' Owner review required; no action taken.' for name,(role,instruction) in AGENTS.items()}
 actions.update({
 'ATLAS':f'{total} accounts and {p} paid-plan records. Review launch readiness before recruitment.',
 'NEXUS': '1. Verify hosting and persistence. 2. Test AI and billing in staging. 3. Review launch readiness.',
 'LEDGER':f'Estimated monthly list-price value: ${paid:,.2f}. Not verified collected cash or profit.',
 'PULSE':f'{m["requests_this_month"]} metered requests this UTC month. No trend can be inferred from one total.',
 'REVENUE':f'{p} paid-plan records. Reconcile against Stripe before reporting collected revenue.',
 'VIRAL':'Draft: Too many tasks? Try organizing your day with LIFEHANDLED AI. Explore the preview. Review before posting.',
 'CLOSER':'Draft: Basic includes five monthly requests; compare paid plans only if you need more.',
 'SUPPORT':'FAQ: How do I cancel? Use the billing portal for a connected paid account. Escalate billing disputes to the owner.'})
 return {'metrics':m,'configuration':config,'agents':[{'name':name,'role':role,'instruction':instruction,'output':actions[name],'status':'draft / review only'} for name,(role,instruction) in AGENTS.items()]}
def run_daily(db,month,config,generate=None):
 # One report per day, single-process staging deployment. No external actions.
 day=datetime.now(ZoneInfo('America/Detroit')).date().isoformat()
 with RUN_LOCK:
  with db() as c:
   r=c.execute('SELECT report FROM ops_runs WHERE day=?',(day,)).fetchone()
   if r:
    saved=json.loads(r['report'])
    if {a['name'] for a in saved.get('agents',[])}==set(AGENTS):return saved
    c.execute('DELETE FROM ops_runs WHERE day=?',(day,))
   report=build(c,month,config)
  report['day']=day;report['mode']='rule-based'
  if generate:
   try:
    outputs=generate({'metrics':report['metrics'],'configuration':config,'roles':{k:v[1] for k,v in AGENTS.items()}})
    if not isinstance(outputs,dict) or set(outputs)!=set(AGENTS) or any(not isinstance(v,str) or not v.strip() or len(v)>1800 for v in outputs.values()):raise ValueError('Invalid report')
    for a in report['agents']:
     a['output']=outputs[a['name']];a['status']='AI-generated draft / review only'
    report['mode']='AI-assisted'
   except Exception:
    report['mode']='rule-based fallback (AI unavailable or invalid)'
  with db() as c:
   c.execute('INSERT OR IGNORE INTO ops_runs VALUES(?,?,?)',(day,int(time.time()),json.dumps(report)))
   return json.loads(c.execute('SELECT report FROM ops_runs WHERE day=?',(day,)).fetchone()['report'])


def paused(c):
 r=c.execute("SELECT value FROM ops_settings WHERE key='paused'").fetchone()
 return bool(r and r[0]=='1')
def set_paused(c,value):
 c.execute("INSERT OR REPLACE INTO ops_settings VALUES('paused',?)",('1' if value else '0',))
def decision(c,day,agent,status):
 if agent not in AGENTS or status not in ('reviewed','dismissed','pending'):raise ValueError('Invalid decision')
 r=c.execute('SELECT report FROM ops_runs WHERE day=?',(day,)).fetchone()
 if not r or agent not in {a['name'] for a in json.loads(r[0])['agents']}:raise ValueError('Generate a saved report first.')
 c.execute('INSERT OR REPLACE INTO ops_decisions VALUES(?,?,?,?)',(day,agent,status,int(time.time())))
def decisions(c,day):
 return {r[0]:{'status':r[1],'updated':r[2]} for r in c.execute('SELECT agent,status,updated FROM ops_decisions WHERE day=?',(day,))}


def campaign(c):
 from pathlib import Path
 items=json.loads((Path(__file__).resolve().parent/'campaign.json').read_text())
 logged={r[0]:{'state':r[1],'views':r[2],'clicks':r[3],'signups':r[4]} for r in c.execute('SELECT day,state,views,clicks,signups FROM campaign_progress')}
 return [{**item,'progress':logged.get(item['day'])} for item in items]

def campaign_update(c,d):
 day=d.get('day');state=d.get('state'); fields=[d.get(k) for k in ('views','clicks','signups')]
 if type(day) is not int or not 1<=day<=30 or state not in ('draft','reviewed','published','measured') or any(type(v) is not int or not 0<=v<=1000000000 for v in fields):raise ValueError('Invalid campaign progress')
 if state in ('draft','reviewed') and any(fields):raise ValueError('Record metrics only for published or measured content')
 c.execute('INSERT OR REPLACE INTO campaign_progress VALUES(?,?,?,?,?)',(day,state,*fields))
