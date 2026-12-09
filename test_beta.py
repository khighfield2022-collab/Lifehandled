import unittest
from unittest.mock import patch
import test_launch
import server
import test_launch

class Beta(unittest.TestCase):
 def test_invite_registration(self):
  server.RATE.clear();test_launch.Launch.setUpClass()
  try:
   client=test_launch.Launch(); data={'name':'Beta Tester','email':'beta@example.com','password':'beta tester password'}
   with patch.object(server,'REGISTRATION_MODE','closed'):
    self.assertEqual(client.req('/api/register',data)[0],403)
   with patch.object(server,'REGISTRATION_MODE','invite'),patch.object(server,'BETA_INVITE','x'*40):
    self.assertEqual(client.req('/api/register',data)[0],403)
    self.assertEqual(client.req('/api/register',dict(data,invite='incorrect'))[0],403)
    self.assertEqual(client.req('/api/register',dict(data,invite='x'*40))[0],200)
    self.assertEqual(client.req('/api/login',data)[0],200)
  finally:test_launch.Launch.tearDownClass();server.RATE.clear()
