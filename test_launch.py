import os,tempfile,unittest,time,hmac,hashlib,threading,json
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from unittest.mock import patch
TMP=tempfile.TemporaryDirectory();os.environ['DATABASE_PATH']=TMP.name+'/test.sqlite3';os.environ['OWNER_ACCESS_TOKEN']='test-owner-token-'+'x'*40
import server,operations
class Launch(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);cls.url='http://127.0.0.1:'+str(cls.http.server_port);threading.Thread(target=cls.http.serve_forever,daemon=True).start()
 @classmethod
 def tearDownClass(cls):cls.http.shutdown();cls.http.server_close()
 def req(self,path,data=None,headers=None):
  h=headers or {};payload=None
  if data is not None:h={**h,'Content-Type':'application/json'};payload=json.dumps(data).encode()
  try:
   with urlopen(Request(self.url+path,data=payload,headers=h)) as r:return r.status,json.load(r),r.headers
  except HTTPError as e:return e.code,json.load(e),e.headers
 def test_owner(self):
  self.assertEqual(self.req('/api/owner')[0],401)
  h={'Authorization':'Bearer '+server.OWNER};s,d,_=self.req('/api/owner',headers=h);self.assertEqual(s,200);self.assertEqual(len(d['agents']),25)
  a=self.req('/api/owner/run',{},h)[1];b=self.req('/api/owner/run',{},h)[1];self.assertEqual(a,b)
 def test_register_and_usage(self):
  s,d,h=self.req('/api/register',{'name':'Tester','email':'test@example.com','password':'some test password'});self.assertEqual(s,200);self.assertEqual(d['state']['plan'],'basic');cookie=h['Set-Cookie'].split(';')[0]
  self.assertEqual(self.req('/api/me',headers={'Cookie':cookie})[1]['user']['email'],'test@example.com')
  self.assertEqual(self.req('/api/agent',{'agent':'money','prompt':'test'}, {'Cookie':cookie})[0],400)
  with patch.object(server,'AI','mock'),patch.object(server,'external',return_value={'output':[{'type':'message','content':[{'type':'output_text','text':'test reply'}]}]}):
   for n in range(5):self.assertEqual(self.req('/api/agent',{'agent':'money','prompt':'test'}, {'Cookie':cookie})[0],200)
   self.assertEqual(self.req('/api/agent',{'agent':'money','prompt':'test'}, {'Cookie':cookie})[0],429)
 def test_signature(self):
  body=b'{"id":"evt_test"}';t=int(time.time());key='test';sig=hmac.new(key.encode(),str(t).encode()+b'.'+body,hashlib.sha256).hexdigest();head=f't={t},v1={sig}'
  self.assertTrue(server.verify_webhook(body,head,key,t));self.assertFalse(server.verify_webhook(body+b'!',head,key,t));self.assertFalse(server.verify_webhook(body,head,key,t+301))
 def test_webhook_replay(self):
  e={'id':'evt_test','type':'customer.subscription.updated','data':{'object':{'customer':'cus_mock'}}};body=json.dumps(e).encode();t=int(time.time());key='test';sig=hmac.new(key.encode(),str(t).encode()+b'.'+body,hashlib.sha256).hexdigest();h={'Stripe-Signature':f't={t},v1={sig}'}
  with patch.object(server,'BILLING',True),patch.object(server,'WEBHOOK',key):
   for repeat in (False,True):
    status,d,_=self.req('/api/stripe/webhook',e,h);self.assertEqual(status,200);self.assertEqual(d.get('duplicate',False),repeat)

class PhaseThree(unittest.TestCase):
 def test_ai_operations_and_cache(self):
  with tempfile.TemporaryDirectory() as temp:
   import sqlite3
   def db():
    c=sqlite3.connect(temp+'/ops.db');c.row_factory=sqlite3.Row;return c
   with db() as c:
    c.execute('CREATE TABLE users(plan TEXT,usage INTEGER,month TEXT)');operations.init(c)
   calls=[]
   def gen(payload):
    calls.append(payload);return {k:'Draft for '+k for k in operations.AGENTS}
   a=operations.run_daily(db,'2026-12',{},gen);b=operations.run_daily(db,'2026-12',{},gen)
   self.assertEqual(a,b);self.assertEqual(a['mode'],'AI-assisted');self.assertEqual(len(calls),1);self.assertEqual(set(calls[0]),{'metrics','configuration','roles'})
 def test_invalid_ai_fallback(self):
  with tempfile.TemporaryDirectory() as temp:
   import sqlite3
   def db():
    c=sqlite3.connect(temp+'/ops.db');c.row_factory=sqlite3.Row;return c
   with db() as c:
    c.execute('CREATE TABLE users(plan TEXT,usage INTEGER,month TEXT)');operations.init(c)
   report=operations.run_daily(db,'2026-12',{},lambda p:{'bad':'bad'})
   self.assertIn('fallback',report['mode']);self.assertEqual(len(report['agents']),25)
 def test_health(self):
  h=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=h.serve_forever,daemon=True).start()
  try:
   with urlopen('http://127.0.0.1:'+str(h.server_port)+'/healthz') as r:self.assertEqual(json.load(r),{'status':'ok'})
  finally:h.shutdown();h.server_close()

if __name__=='__main__':unittest.main()
