from datetime import date,datetime,timezone
from unittest import TestCase
from scripts.radar_learning_prototype import state,gate_state,review_after,score,decision,evaluate,sample,ix,next_sessions

class TestPrototype(TestCase):
 def test_unknown_and_zero_data_not_excluded(self):
  self.assertEqual(state(None),'ÖN PUAN')
  a=score({},'RIGL')
  self.assertEqual((a['score'],a['confidence'],a['coverage'][0]),('50.0','Düşük',0))
  self.assertFalse(a['ranking_eligible'])

 def test_level_two_and_production_switch(self):
  self.assertEqual(state(None,qualified=True,participation=True,forensic=True),'ÖN PUAN')
  self.assertEqual(state(None,qualified=True,forensic=True,production=True),'ÖN PUAN')
  self.assertEqual(state(None,qualified=True,participation=True,forensic=True,production=True,missing=['x']),'ÖN PUAN')

 def test_confirmed_exclusion_expiry(self):
  self.assertTrue(gate_state('6021',None,'2026-12-07'))
  self.assertIsNone(gate_state('0000',{'verified':False},'2026-12-07'))
  record={'reason':'participation','verified':True,'source':'https://www.sec.gov/example','review_after':'2027-06-07'}
  self.assertEqual(gate_state(None,record,'2027-06-06'),'participation')
  self.assertIsNone(gate_state(None,record,'2027-06-07'))
  self.assertEqual(review_after(date(2026,8,31)),'2027-02-28')

 def test_missing_neutral_and_zero_valid(self):
  f={k:ix(v,'fixture','at','mapped') for k,v in {'operating_cash_flow':25,'capital_expenditure':0,'revenue':100}.items()}
  a=score(f,'RIGL')
  self.assertNotIn('cash',a['neutral_components'])
  self.assertEqual(a['confidence'],'Düşük')
  self.assertEqual(a['coverage'][0],3)
  self.assertIn('value',a['neutral_components'])

 def test_eog_yield_not_sole_factor(self):
  f={k:ix(v,'fixture','at','mapped') for k,v in {'operating_cash_flow':100,'capital_expenditure':1,'revenue':200,'shares':1,'price':1}.items()}
  self.assertIn('value',score(f,'EOG')['neutral_components'])

 def test_repeatable_sample(self):
  a=[(str(n),n) for n in range(200)]
  self.assertEqual(sample(a,100,'seed'),sample(list(reversed(a)),100,'seed'))
  self.assertEqual(len(set(sample(a,100,'seed'))),100)

 def test_future_check_diagnosis(self):
  pub=datetime(2026,12,7,23,tzinfo=timezone.utc)
  dates=next_sessions(pub,22)
  r=decision('EOG',{'price':{'value':'50'}},score({},'EOG'),pub,dates[0],dates[-1])
  self.assertEqual(r['entry_session'],'2026-12-08')
  self.assertEqual(evaluate(r,{},pub)['status'],'vade_bekliyor')
  end=datetime(2027,2,1,tzinfo=timezone.utc)
  self.assertEqual(evaluate(r,{},end)['status'],'gözlem_eksik')
  def b(d,x):return {'session':d,'value':x,'source':'alpaca_sip_daily','basis':'same_split_adjusted_basis'}
  ob={'entry':b(dates[0],100),'target':b(dates[-1],102)}
  self.assertEqual(evaluate(r,ob,end)['error_cause'],'inceleme bekliyor')
  self.assertEqual(evaluate(r,ob,end,{'cause':'piyasa olayı','evidence':'fixture'})['error_cause'],'piyasa olayı')
  ob['entry']['session']='2026-12-07'
  self.assertEqual(evaluate(r,ob,end)['status'],'gözlem_eksik')
