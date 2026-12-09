import unittest, threading
import test_launch
from test_launch import server
class Growth(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler);cls.url='http://127.0.0.1:'+str(cls.http.server_port);threading.Thread(target=cls.http.serve_forever,daemon=True).start()
 @classmethod
 def tearDownClass(cls):cls.http.shutdown();cls.http.server_close()
 req=test_launch.Launch.req
 def test_campaign_controls(self):
  h={'Authorization':'Bearer '+server.OWNER}; d={'day':1,'state':'measured','views':20,'clicks':4,'signups':1}
  self.assertEqual(self.req('/api/owner/campaign',d)[0],401)
  self.assertEqual(self.req('/api/owner/campaign',{**d,'views':-1},h)[0],400)
  self.assertEqual(self.req('/api/owner/campaign',{**d,'state':'draft'},h)[0],400)
  self.assertEqual(self.req('/api/owner/campaign',d,h)[0],200)
  result=self.req('/api/owner',headers=h)[1]['campaign'];self.assertEqual(len(result),30);self.assertEqual(result[0]['progress']['views'],20)
  with server.db() as c:c.execute('DELETE FROM campaign_progress')
