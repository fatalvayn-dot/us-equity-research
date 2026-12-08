"""Isolated research only. Never print price, emit orders, update V1 or live ledger."""
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal as D
from hashlib import sha256
import argparse, json, os, re, subprocess
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, HTTPRedirectHandler, build_opener
from zoneinfo import ZoneInfo

from equity_research.forward_closing import close_for
from equity_research.sector_policy import definite_primary_activity_exclusion

VERSION = "neutral-core-paper-v1"
ROOT = Path(__file__).resolve().parents[1]
EVD = ROOT/'docs/evidence'
NY = ZoneInfo("America/New_York")
EXTRA = {"RIGL":"0001034842", "EOG":"0000821189"}
TAGS = {
 'assets': ('Assets',), 'liabilities': ('Liabilities',),
 'current_assets': ('AssetsCurrent',), 'current_liabilities': ('LiabilitiesCurrent',),
 'revenue': ('RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet'),
 'operating_income': ('OperatingIncomeLoss',),
 'operating_cash_flow': ('NetCashProvidedByUsedInOperatingActivities',),
 'capital_expenditure': ('PaymentsToAcquirePropertyPlantAndEquipment',),
}
INSTANT = set(list(TAGS)[:4])
WEIGHTS = {'strength':20,'value':20,'growth':20,'profit':15,'cash':15,'risk':10}
NEEDS = set(TAGS)|{'prior_revenue','price','shares','sic','financial_review'}
EXCLUSION_TYPES={'bank','insurance','alcohol','participation','severe_distress','bank_or_insurance_policy','alcohol_activity_confirmed_by_specific_sec_sic'}

class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**kw): return None

def stamp(): return datetime.now(timezone.utc).isoformat()

def get(url,headers):
 req=Request(url,headers={'Accept':'application/json','Accept-Encoding':'identity',**headers})
 try:
  with build_opener(NoRedirect()).open(req,timeout=12) as r:
   b=r.read(25_000_001)
   if len(b)>25_000_000: return None,'response_too_large',stamp()
   return json.loads(b,parse_float=D),None,stamp()
 except HTTPError as e: return None,'HTTP_'+str(e.code),stamp()
 except (OSError,ValueError,URLError): return None,'transport_or_parse_error',stamp()

def sec(url,headers):
 sleep(.2)
 j,err,at=get(url,headers)
 if err and err not in {'HTTP_403','HTTP_429','HTTP_404'}:
  sleep(.4)
  j,err,at=get(url,headers)
 return j,err,at

def ix(v,source,at,mapping,**rest):
 return {'value':str(v),'source':source,'retrieved_at':at,'mapping':mapping,**rest}

def next_sessions(at, n):
 day=at.astimezone(NY).date()
 days=[]
 for k in range(100):
  d=day+timedelta(days=k)
  when=close_for(d)
  if when and when>at: days.append(d.isoformat())
  if len(days)==n:return days
 raise ValueError("calendar range")

def sample(pairs, n, seed):
 return sorted(pairs,key=lambda x:(sha256(f"{seed}:{x[0]}:{x[1]}".encode()).digest(),x[0]))[:n]

def filed_rows(meta,cutoff):
 f=meta['filings']['recent']
 result=[]
 for a,b,c,d,e,t in zip(*(f[k] for k in ('accessionNumber','form','filingDate','reportDate','primaryDocument','acceptanceDateTime')),strict=True):
  if c<cutoff and b in {'10-K','10-K/A','20-F','40-F'} and d and re.fullmatch(r'[0-9-]+',a) and re.fullmatch(r'[a-zA-Z0-9_.-]+',e):
   result.append((d,c,a,b,e))
 return sorted(result,reverse=True)

def fact(facts,tags,annual,instant,source,at,cik,prior=False):
 end,filed,acc,form,primary=annual
 for tag in tags: # first preferred, at most one declared alternate
  if tags.index(tag)>=2: break
  rows=facts.get(tag,{}).get('units',{}).get('USD',[])
  chosen=[]
  for r in rows:
   if (r.get('accn'),r.get('filed'),r.get('form'))!=(acc,filed,form) or any(r.get(k) for k in ('segment','dimensions','dimension')):
    continue
   rend=r.get('end'); start=r.get('start')
   if not rend or (not prior and rend!=end):continue
   if prior and not 350<=(date.fromisoformat(end)-date.fromisoformat(rend)).days<=380:continue
   if instant and start or not instant and (not start or not 350<=(date.fromisoformat(rend)-date.fromisoformat(start)).days+1<=380): continue
   val=r.get('val')
   if type(val) in (int,D) and D(val).is_finite():chosen.append((str(val),start,rend))
  if len(set(chosen))==1:
   value,start,rend=chosen[0]
   return ix(value,source,at,'us-gaap:'+tag,accession=acc,period_start=start,period_end=rend,
    filing=f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace("-","")}/{primary}')
  if chosen:return None
 return None

def disclosed_shares(payload,cutoff,source,at):
 rows=payload.get('facts',{}).get('dei',{}).get('EntityCommonStockSharesOutstanding',{}).get('units',{}).get('shares',[])
 ok=[r for r in rows if r.get('form') in ('10-K','10-K/A','10-Q','10-Q/A')
     and str(r.get('filed','9999'))<cutoff and str(r.get('end','9999'))<cutoff
     and not any(r.get(x) for x in ('segment','dimensions','dimension'))
     and type(r.get('val')) is int and r['val']>0]
 if not ok:return None
 key=lambda r:(r['end'],r['filed'])
 top=[r for r in ok if key(r)==max(map(key,ok))]
 if len({r['val'] for r in top})!=1:return None
 r=top[0]
 return ix(r['val'],source,at,'dei:EntityCommonStockSharesOutstanding',accession=r['accn'],period_end=r['end'])

def fiscal(cik,symbol,cutoff,headers):
 meta_url=f'https://data.sec.gov/submissions/CIK{cik}.json'
 source=f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json'
 m,err,at=sec(meta_url,headers)
 if err or not m or str(m.get('cik')).zfill(10)!=cik or symbol not in m.get('tickers',[]):
  return {},err or 'sec_identity_mismatch',None,None
 sic=str(m.get('sic') or '')
 cells={'sic':ix(sic,meta_url,at,'SEC Submissions.sic')} if re.fullmatch(r'\d{4}',sic) else {}
 hard=definite_primary_activity_exclusion(sic)
 if hard:return cells,None,hard,None
 fy=filed_rows(m,cutoff)
 if not fy:return cells,'annual_filing_missing',None,None
 a=fy[0]
 p,e,when=sec(source,headers)
 if e or not p or str(p.get('cik')).zfill(10)!=cik:
  return cells,e or 'companyfacts_identity_mismatch',None,a
 f=p.get('facts',{}).get('us-gaap',{})
 for k,t in TAGS.items():
  value=fact(f,t,a,k in INSTANT,source,when,cik)
  if value:cells[k]=value
 prev=fact(f,TAGS['revenue'],a,False,source,when,cik,prior=True)
 if prev and ('revenue' not in cells or prev['mapping']==cells['revenue']['mapping']):cells['prior_revenue']=prev
 shares=disclosed_shares(p,cutoff,source,when)
 if shares:cells['shares']=shares
 return cells,None,None,a

def apply_reviewed(symbol,cells,fy):
 if symbol not in EXTRA:return
 arch=json.loads((EVD/'us-forward-rigl-eog-valuation-recheck-2026-12-07.json').read_bytes())
 a=arch[symbol]
 def overwrite(k, row):
  cells[k]=ix(row['value'],row['sec_url'],stamp(),row['xbrl_tag'],period_end=row['period'][-1],accession=row['accession'],retrieval_kind='verified_local_receipt')
 # Do not mix reviewed FY2025 with different fiscal-period inputs.
 if fy is not None and (fy[0]!='2025-12-31' or fy[2].replace('-','')!=a['operating_cash_flow']['accession'].replace('-','')):
  for k in set(TAGS)|{'prior_revenue'}:cells.pop(k,None)
 overwrite('operating_cash_flow',a['operating_cash_flow'])
 if symbol=='RIGL':
  overwrite('capital_expenditure',a['capex']); overwrite('liabilities',a['liabilities'])
  if 'revenue' not in cells:overwrite('revenue',a['revenue'])
  if 'shares' not in cells:overwrite('shares',a['shares'])
 else:
  ev=json.loads((EVD/'us-forward-eog-total-liabilities-2026-12-07.json').read_bytes())
  cells['liabilities']=ix(ev['model_value']['value_usd'],ev['model_value']['source_url'],stamp(),
   'SEC iki satırından türetildi (model kavramı)',period_end='2025-12-31',retrieval_kind='verified_local_receipt')
  cells['capital_expenditure']=ix(ev['retained_previous_eog']['organic_capex_usd'],a['capex_oil_gas']['sec_url'],stamp(),
   'organic_cash_capex: oil_gas_ppe + other_ppe, Encino excluded',period_end='2025-12-31',retrieval_kind='verified_local_receipt')
  if 'shares' not in cells:overwrite('shares',a['cover_crosscheck'])

def market(symbols, session):
 # One historical batch, no retry/pagination; all price operands kept inside sealed snapshot.
 if not symbols:return {},'no_symbols'
 key=os.environ.get('ALPACA_API_KEY_ID'); secret=os.environ.get('ALPACA_API_SECRET_KEY')
 if not key or not secret:return {},'missing_alpaca_secrets'
 url='https://data.alpaca.markets/v2/stocks/bars?'+urlencode(
  {'symbols':','.join(sorted(symbols)),'start':datetime.combine(date.fromisoformat(session),time.min,NY).isoformat(),'end':datetime.combine(date.fromisoformat(session),time(23,59,59),NY).isoformat(),'timeframe':'1Day','adjustment':'raw','feed':'sip','limit':1000})
 j,error,at=get(url,{'APCA-API-KEY-ID':key,'APCA-API-SECRET-KEY':secret})
 if error or not isinstance(j,dict) or j.get('next_page_token') or not isinstance(j.get('bars'),dict):
  return {},error or 'unverified_market_payload'
 result={}
 for symbol,bars in j['bars'].items():
  if symbol not in symbols or not isinstance(bars,list) or len(bars)!=1:continue
  b=bars[0]
  try:
   t=datetime.fromisoformat(b['t']); c=b['c']
   if t.tzinfo and t.astimezone(NY).date().isoformat()==session and type(c) in (int,D) and D(c).is_finite() and c>0:
    result[symbol]=ix(c,'alpaca_sip_daily',at,'raw daily close',session=session,bar_timestamp=b['t'])
  except (ValueError,KeyError,TypeError):continue
 return result,None

def review_after(day):
 import calendar
 total=day.year*12+day.month-1+6
 year, month=divmod(total,12); month+=1
 return date(year,month,min(day.day,calendar.monthrange(year,month)[1])).isoformat()

def gate_state(sic,prior,as_of):
 hard=definite_primary_activity_exclusion(sic)
 if hard:return hard
 if (prior and prior.get('verified') is True and prior.get('reason') in EXCLUSION_TYPES
     and str(prior.get('source','')).startswith(('https://www.sec.gov/','https://data.sec.gov/'))
     and isinstance(prior.get('review_after'),str) and prior['review_after']>as_of):
  return prior['reason']
 return None

def state(exclusion, *, qualified=False, participation=False, forensic=False, missing=(), production=False):
 if exclusion:return 'ELENDİ'
 if production and qualified and participation and forensic and not missing:return 'TAM PUAN/AL'
 return 'ÖN PUAN'

def score(cells,symbol):
 values={k:D(v['value']) for k,v in cells.items() if k in NEEDS-{'sic','financial_review'}}
 used={'sic'} if 'sic' in cells else set()
 taken={}
 def calc(name,fields,acceptable,func):
  if not set(fields)<=values.keys():return
  v=[values[k] for k in fields]
  if not acceptable(*v):return
  p=func(*v); used.update(fields); taken[name]=p
 def band(v,ranges):return next((D(str(p)) for t,p in ranges if v>=D(t)),D(0))
 def reverse(v,ranges):return next((D(str(p)) for t,p in ranges if v<=D(t)),D(0))
 calc('strength',('assets','liabilities','current_assets','current_liabilities'),
      lambda a,l,c,d:a>0 and l>=0 and c>=0 and d>0,lambda a,l,c,d:
      reverse(l/a,[('.3',10),('.5',7.5),('.7',5),('1',2.5)])+band(c/d,[('2',10),('1.5',7.5),('1',5),('.75',2.5)]))
 if symbol!='EOG':
  calc('value',('operating_cash_flow','capital_expenditure','price','shares'),
       lambda o,c,p,s:c>=0 and p>0 and s>0,lambda o,c,p,s:band((o-c)/(p*s*D('1.25')),[('.08',20),('.06',15),('.04',10),('.02',5)]))
 calc('growth',('revenue','prior_revenue'),lambda r,q:r>0 and q>0,
      lambda r,q:band(r/q-1,[('.2',20),('.1',15),('.05',10),('0',5)]))
 calc('profit',('operating_income','revenue'),lambda o,r:r>0,
      lambda o,r:band(o/r,[('.2',15),('.12',10),('.05',5),('0',2)]))
 calc('cash',('operating_cash_flow','capital_expenditure','revenue'),lambda o,c,r:c>=0 and r>0,
      lambda o,c,r:band((o-c)/r,[('.2',15),('.1',10),('.05',5),('0',2)]))
 # This broad scan does not certify review. True absence is neutral, not risk clearance.
 observed=len(taken)
 if 'price' in cells:used.add('price') # used by the research decision record
 numerator=len(used); denominator=len(NEEDS)
 conf=('Düşük' if 'price' not in cells or observed<=1 or numerator*10<6*denominator else
       'Yüksek' if observed>=4 and numerator*10>=9*denominator else 'Orta')
 total=sum((taken.get(k,D(w)/2) for k,w in WEIGHTS.items()),D(0))
 return {'score':format(total,'f'),'coverage':[numerator,denominator],'confidence':conf,
         'observed_components':observed,'neutral_components':sorted(WEIGHTS.keys()-taken.keys()),
         'used_inputs':sorted(used),'ranking_eligible':observed>=2,'preliminary_only':True}

def decision(symbol,cells,s,published,entry,due):
 price=cells.get('price',{}).get('value')
 return dict(symbol=symbol,status=state(None),date=published.isoformat(),price=price,
             target_price=str(D(price)*D('1.05')) if price else None,
             target_kind='reference times 1.05; experimental hurdle, not fair value or forecast',
             score=s['score'],coverage=s['coverage'],confidence=s['confidence'],
             suggestion='İZLE' if price and s['ranking_eligible'] and D(s['score'])>=65 else 'BEKLE',
             reason='Yalnız araştırma; katılım teyidi ve tam risk incelemesi yok.',
             entry_session=entry,target_check_date=due,model=VERSION,weight=0,orders=0)

def evaluate(row, observations, now, diagnosis=None):
 from datetime import date
 if now < close_for(date.fromisoformat(row['target_check_date'])): return {'status':'vade_bekliyor'}
 if row['target_price'] is None:return {'status':'gözlem_eksik','reason':'referans_fiyat_yok'}
 if not set(('entry','target'))<=observations.keys():return {'status':'gözlem_eksik','reason':'giriş_veya_hedef_kapanışı_yok'}
 entry,end=[observations[k] for k in ('entry','target')]
 # Endpoints must be supplied on the same split-adjusted basis; don't mix raw with adjusted.
 try:
  if any(bar.get('basis')!='same_split_adjusted_basis' or bar.get('source')!='alpaca_sip_daily' for bar in (entry,end)):
   return {'status':'gözlem_eksik','reason':'karşılaştırılabilir_fiyat_yok'}
  if entry['session']!=row['entry_session'] or end['session']!=row['target_check_date']:
   return {'status':'gözlem_eksik','reason':'yanlış_seans'}
  assert close_for(date.fromisoformat(entry['session']))>datetime.fromisoformat(row['date'])
  v,u=D(entry['value']),D(end['value'])
  assert v.is_finite() and u.is_finite() and v>0 and u>0
 except (AssertionError,KeyError,ValueError,ArithmeticError):
  return {'status':'gözlem_eksik','reason':'geçersiz_gözlem'}
 hit=u>=v*D('1.05')
 category=None
 if not hit:
  allowed={'veri hatası','model hatası','piyasa olayı'}
  category=diagnosis['cause'] if diagnosis and diagnosis.get('cause') in allowed and diagnosis.get('evidence') else 'inceleme bekliyor'
 return {'status':'vade_kontrol_edildi','hit':hit,'error_cause':category}

def run(cert, session, prior_exclusions=None):
 cutoff=session; start=stamp()
 rows=json.loads((ROOT/'data/analyst/us-forward-scored-input.json').read_bytes())['scores']
 frame=[(r['symbol'],r['issuer_id']) for r in rows if r['symbol'] not in EXTRA]
 if len(set(symbol for symbol,_ in frame))!=len(frame):raise ValueError("duplicate frame symbols")
 seed='abd-paper-random-20261207-v1'
 cohort=sample(frame,100,seed)
 roster=cohort+list(EXTRA.items())
 ua=os.environ.get('SEC_USER_AGENT')
 if not ua:raise SystemExit('SEC erişim kimliği yok')
 headers={'User-Agent':ua}
 gathered={}
 exclusions={}
 for symbol,cik in roster:
  previous=(prior_exclusions or {}).get(symbol)
  if gate_state(None,previous,datetime.now(timezone.utc).date().isoformat()) and previous.get('cik')==cik:
   exclusions[symbol]=previous
   gathered[symbol]=({},None,None)
   continue
  cells,err,why,fy=fiscal(cik,symbol,cutoff,headers)
  if why:
   exclusions[symbol]={'status':state(why),'cik':cik,'reason':why,'source':cells['sic']['source'],'verified':True,
        'date':datetime.now(timezone.utc).date().isoformat(),'review_after':review_after(datetime.now(timezone.utc).date())}
  else: apply_reviewed(symbol,cells,fy)
  gathered[symbol]=(cells,err,fy)
 prices,market_error=market([s for s,_ in roster if s not in exclusions],session)
 published=datetime.now(timezone.utc)
 sessions=next_sessions(published,22)
 records=[]; known=[]; scores={}
 for symbol,cik in roster:
  cells,err,fy=gathered[symbol]
  if symbol in prices:cells['price']=prices[symbol]
  if symbol in exclusions:continue
  for k in sorted(NEEDS-set(cells)):
   why=(market_error or 'no_matching_bar') if k=='price' else ('critical_review_deferred_to_level_2' if k=='financial_review' else err or 'annual_concept_missing_or_conflicting')
   known.append({'symbol':symbol,'input':k,'reason':why,'correction_attempt_limit':1})
  s=score(cells,symbol)
  scores[symbol]=s
  records.append(decision(symbol,cells,s,published,sessions[0],sessions[-1]))
 # Draw five from symbols with at least one source-verifiable annual SEC fact; disclose conditional frame.
 audit_frame=[(sym,cik) for sym,cik in cohort if sym not in exclusions and gathered[sym][1] is None and
              any(gathered[sym][0].get(k,{}).get('filing') for k in TAGS)]
 audit=sample(audit_frame,5,seed+':audit')
 internal={'schema':VERSION,'started':start,'publication':published.isoformat(),'price_session':session,
  'symbol_records':[{'symbol':sym,'cik':cik,'inputs':gathered[sym][0]} for sym,cik in roster],
  'decision_register':records,'planned_control':{'first_close_after_publication':sessions[0],'due':sessions[-1],'entry_to_due_sessions':21},
  'known_gaps':known,'verified_exclusions':exclusions,'audit_symbols':[a[0] for a in audit]}
 with open('private-snapshot.cms','wb') as f:
  subprocess.run(['openssl','cms','-encrypt','-aes-256-gcm','-binary','-outform','DER',str(cert)],
      input=json.dumps(internal,default=str,ensure_ascii=False).encode(),stdout=f,check=True)
 subset=set(s for s,_ in cohort)
 missing=Counter((r['input'],r['reason']) for r in known)
 public={'schema':VERSION,'run':os.environ.get('GITHUB_RUN_ID'),'frame':len(frame),'sample_size':len(cohort),
  'assessed':len(subset & scores.keys()),'excluded':len(subset & exclusions.keys()),
  'decision_records':sum(r['symbol'] in subset for r in records),'planned_checks':sum(r['symbol'] in subset for r in records),
  'due':sessions[-1],'completed_checks':0,'symbol_with_price_count':len(prices),'market_issue':market_error,
  'targets':{s:{**scores.get(s,{'status':state(exclusions.get(s))}),'gaps':[{'input':r['input'],'reason':r['reason']} for r in known if r['symbol']==s]} for s in EXTRA},
  'known_gaps':[{'input':k[0],'reason':k[1],'count':v} for k,v in sorted(missing.items())],
  'verified_exclusions':exclusions,'audit_symbols':[a[0] for a in audit],
  'snapshot_ciphertext_sha256':sha256(Path('private-snapshot.cms').read_bytes()).hexdigest(),
  'al_decisions':0,'full_scores':0,'orders':0}
 Path('public-receipt.json').write_text(json.dumps(public,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:public[k] for k in ('sample_size','assessed','excluded','decision_records','due','symbol_with_price_count')},ensure_ascii=False))

if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('--cert',type=Path,required=True)
 parser.add_argument('--prior-exclusions',type=Path)
 parser.add_argument('--session',default='2026-12-04')
 arg=parser.parse_args()
 date.fromisoformat(arg.session)
 run(arg.cert,arg.session,json.loads(arg.prior_exclusions.read_bytes()) if arg.prior_exclusions else None)
