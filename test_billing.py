import unittest
from unittest.mock import patch
import test_launch
from test_launch import server

class BillingTests(unittest.TestCase):
 def test_prices(self):
  good={'id':'price_pro','active':True,'livemode':False,'currency':'usd','unit_amount':999,'type':'recurring','billing_scheme':'per_unit','recurring':{'interval':'month','interval_count':1,'usage_type':'licensed'}}
  with patch.object(server,'PRICES',{'pro':'price_pro','family':'price_family'}),patch.object(server,'STRIPE_MODE','test'):
   with patch.object(server,'stripe',return_value=good):self.assertEqual(server.validate_price('pro'),good)
   for field,value in [('unit_amount',1000),('currency','eur'),('active',False),('livemode',True),('billing_scheme','tiered')]:
    with patch.object(server,'stripe',return_value={**good,field:value}):
     with self.assertRaises(ValueError):server.validate_price('pro')
   with patch.object(server,'stripe',return_value={**good,'recurring':{**good['recurring'],'interval':'year'}}):
    with self.assertRaises(ValueError):server.validate_price('pro')
 def test_checkout_and_duplicate(self):
  test_launch.Launch.setUpClass(); client=test_launch.Launch()
  try:
   _,_,h=client.req('/api/register',{'name':'Billing test','email':'billing@example.com','password':'long test password'}); auth={'Cookie':h['Set-Cookie'].split(';')[0]}
   created=[]; paid=[False]
   def provider(path,data=None,idempotency=None):
    if path=='prices/price_pro':return {'id':'price_pro','active':True,'livemode':False,'currency':'usd','unit_amount':999,'type':'recurring','billing_scheme':'per_unit','recurring':{'interval':'month','interval_count':1,'usage_type':'licensed'}}
    if path.startswith('subscriptions?'):return {'data':[{'status':'active','items':{'data':[{'price':{'id':'price_pro'}}]}}]} if paid[0] else {'data':[]}
    if path=='customers':return {'id':'cus_billing_test'}
    if path=='checkout/sessions':
     created.append((data,idempotency));return {'id':'cs_test_mock','url':'https://checkout.stripe.com/mock','expires_at':9999999999}
    if path=='checkout/sessions/cs_test_mock':return {'status':'open','url':'https://checkout.stripe.com/mock'}
    if path=='billing_portal/sessions':return {'url':'https://billing.stripe.com/mock'}
    raise AssertionError(path)
   with patch.object(server,'BILLING',True),patch.object(server,'PRICES',{'pro':'price_pro','family':'price_family'}),patch.object(server,'STRIPE_MODE','test'),patch.object(server,'stripe',side_effect=provider):
    for _ in range(2):self.assertEqual(client.req('/api/checkout',{'plan':'pro'},auth)[0],200)
    self.assertEqual(len(created),1);self.assertEqual(created[0][0]['mode'],'subscription');self.assertTrue(created[0][1]);self.assertEqual(client.req('/api/me',headers=auth)[1]['state']['plan'],'basic')
    paid[0]=True;self.assertEqual(client.req('/api/me',headers=auth)[1]['state']['plan'],'pro');self.assertEqual(client.req('/api/checkout',{'plan':'pro'},auth)[0],400);self.assertEqual(client.req('/api/portal',{},auth)[0],200)
    paid[0]=False;self.assertEqual(client.req('/api/me',headers=auth)[1]['state']['plan'],'basic')
  finally:test_launch.Launch.tearDownClass()
