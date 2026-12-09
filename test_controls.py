import unittest
import test_launch
from test_launch import server

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        cls.url='http://127.0.0.1:'+str(cls.http.server_port)
        import threading
        threading.Thread(target=cls.http.serve_forever,daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown();cls.http.server_close()
    req=test_launch.Launch.req
    def test_review_and_pause(self):
        h={'Authorization':'Bearer '+server.OWNER}
        self.assertEqual(self.req('/api/owner/pause',{'paused':True})[0],401)
        try:
            self.assertEqual(self.req('/api/owner/pause',{'paused':True},h)[0],200)
            self.assertTrue(self.req('/api/owner',headers=h)[1]['paused'])
            self.assertEqual(self.req('/api/owner/run',{},h)[0],400)
            self.assertEqual(self.req('/api/owner/pause',{'paused':False},h)[0],200)
            report=self.req('/api/owner/run',{},h)[1]
            d={'day':report['day'],'agent':'ATLAS','status':'reviewed'}
            self.assertEqual(self.req('/api/owner/decision',d)[0],401)
            self.assertEqual(self.req('/api/owner/decision',d,h)[0],200)
            self.assertEqual(self.req('/api/owner',headers=h)[1]['decisions']['ATLAS']['status'],'reviewed')
            self.assertEqual(self.req('/api/owner/decision',{**d,'status':'execute'},h)[0],400)
        finally:
            self.req('/api/owner/pause',{'paused':False},h)
