from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from datetime import datetime,date,timedelta,timezone
from decimal import Decimal
from collections import Counter
import argparse,json,re
from equity_research.companyfacts import SecCompanyFacts,companyfacts_url
from equity_research.models import FactRequest
from equity_research.transport import Response,strict_json
from equity_research.providers import ProviderFailure
from equity_research.preliminary import PRELIMINARY_MODEL_VERSION, preliminary_score
from equity_research.fields import SPECS
from equity_research.forward_wide_risk import annotate, safe_receipt
arg=argparse.ArgumentParser(description="Bulk SEC financial-only preliminary scoring of already verified research candidates.")
arg.add_argument("--data",type=Path,required=True,help="Directory with official companyfacts.zip; outputs written here")
arg.add_argument("--extra-frontier",type=Path,action="append",default=[],help="Further already validated frontier evidence, in order")
arg.add_argument("--milestone-file",type=Path,default=Path("docs/evidence/us-500-research-milestone-2026-12-05.json"))
arg.add_argument("--source-last-modified",required=True)
arg.add_argument("--risk-info",action="store_true",help="Attach informational SEC risk only; unavailable checks stay unknown.")
arg.add_argument("--risk-receipt",type=Path,help="Optional verified v2 SEC risk receipt; implies --risk-info.")
args=arg.parse_args()
D=args.data
now=datetime.now(timezone.utc)
mfile=args.milestone_file
milestone=json.loads(mfile.read_bytes())
prior=set()
for i in json.loads(Path('data/expansion/us-200-research-roster-2026-12-04.json').read_bytes())['research']:
 if i['evidence_state'] in ('full','preliminary'):prior.add(i['issuer_id'])
prior|={r['issuer_id'] for r in json.loads(Path('docs/evidence/us-expansion-01-financial-preliminary-2026-12-04.json').read_bytes())['companies']}
assert len(prior)==101
queue=[v for v in milestone['candidates'] if v['issuer_id'] not in prior]
assert len(queue)==401
for file in args.extra_frontier:
 frontier=json.loads(file.read_bytes())
 assert frontier.get('research_only') is True
 queue.extend(frontier['accepted'])
assert len({r['issuer_id'] for r in queue})==len(queue)==len({r['symbol'] for r in queue})
assert not any(r['issuer_id'] in prior for r in queue)
fields=('assets','liabilities','current_assets','current_liabilities','net_income','operating_income','operating_cash_flow','capital_expenditure','revenue','revenue_total','profit_loss','gross_profit')
def compact(f):
 return {k:getattr(f,k) for k in ['issuer_id','value','period_start','period_end','currency','accounting_definition','filing_accession','filed_on']}
def score(c,z):
 cik=c['issuer_id']; member='CIK'+cik+'.json'
 def blank(reason):return dict(symbol=c['symbol'],issuer_id=cik,score_type='unscored',reason=reason,model_version=PRELIMINARY_MODEL_VERSION,observed_component_count=0,ranking_eligible=False,decision_eligible=False,investment_approved=False)
 try: raw=z.read(member)
 except KeyError:return blank('sec_bulk_member_missing')
 response=Response(companyfacts_url(cik),raw,now)
 try:
  payload=strict_json(raw)
  v=payload.get('cik')
  valid=(type(v) is int and v==int(cik)) or (type(v) is str and re.fullmatch(r'[0-9]{1,10}',v) and int(v)==int(cik))
  if not valid or not isinstance(payload.get('facts'),dict) or not isinstance(payload.get('entityName'),str):
   return blank('sec_payload_or_identity_invalid')
 except (ProviderFailure,ValueError,TypeError,AttributeError):return blank('sec_payload_or_identity_invalid')
 taxonomy=payload['facts'].get('us-gaap')
 if not isinstance(taxonomy,dict):return blank('no_us_gaap')
 def rows(spec):
  return taxonomy.get(spec.tag,{}).get('units',{}).get('USD',[])
 periods=Counter()
 for field in fields:
  spec=SPECS[field]
  if spec.instant:continue
  pset=set()
  for x in rows(spec):
   if x.get('form') not in ('10-K','10-K/A') or 'start' not in x:continue
   try:s,e,f=map(date.fromisoformat,(x['start'],x['end'],x['filed']))
   except (KeyError,ValueError,TypeError):continue
   if 350<=(e-s).days<=380 and 0<=(now.date()-e).days<=460 and f+timedelta(days=1)<=now.date():
    pset.add((s,e))
  periods.update(pset)
 if not periods:return blank('no_current_annual_usd_period')
 best_end=max(e for s,e in periods); chosen=max((k for k in periods if k[1]==best_end),key=lambda k:(periods[k],k[0]))
 start,end=chosen
 def get(field,start,end):
  spec=SPECS[field]
  req=FactRequest(cik,field,None if spec.instant else start,end,'USD','currency',spec.accounting_definition,now)
  try:
   f=SecCompanyFacts(None)._extract(req,spec.tag,response,payload)
  except ProviderFailure:return None
  return compact(f) if f else None
 facts={k:v for k in fields if (v:=get(k,start,end))}
 evidence=[dict(query={'field':k},state='collected',fact=v) for k,v in facts.items()]
 peer=None
 if (cur:=facts.get('revenue')) and cur['value']>0:
  spec=SPECS['revenue']; prev={}
  for x in rows(spec):
   if x.get('form') not in ('10-K','10-K/A') or 'start' not in x:continue
   try:s,e=map(date.fromisoformat,(x['start'],x['end']))
   except (KeyError,ValueError,TypeError):continue
   if 350<=(e-s).days<=380 and 350<=(end-e).days<=380 and 1<=(start-e).days<=15:
    prev[(s,e)]=True
  if len(prev)==1:
   s,e=next(iter(prev)); old=get('revenue',s,e)
   if old and old['value']>0:
    peer={'symbol':c['symbol'],'status':'review_required','calculations':[{'field':'revenue','value':(cur['value']-old['value'])/old['value'],'inputs':[cur,old]}]}
 comp=dict(c,fields=evidence,financial_assessment={'unresolved_checks':['full_financial_risk_review_not_run']},scope_status='research_candidate')
 value=preliminary_score(comp,peer,None)
 return dict(symbol=c['symbol'],issuer_id=cik,score_type=value['score_type'],total_score=value['total_score'],coverage_pct=value['data_coverage_pct'],confidence=value['confidence'],
  reason=value['score_status'],model_version=value['model_version'],observed_component_count=value['observed_component_count'],
  ranking_eligible=value['ranking_eligible'],decision_eligible=value['decision_eligible'],
  missing_fields=value['missing_fields'],risk_flags=value['risk_flags'],used_weights=value['used_weights'],
  source_member=member,source_sha256=response.sha256,annual_start=start,annual_end=end,
  fact_evidence=facts,prior_revenue_evidence=peer['calculations'][0]['inputs'][1] if peer else None,
  investment_approved=False,participation_status='unknown')
hashobj=sha256()
with (D/'companyfacts.zip').open('rb') as f:
 while b:=f.read(1024*1024):hashobj.update(b)
cache={}
if (D/'results.jsonl').exists() and (D/'summary.json').exists():
 previous=json.loads((D/'summary.json').read_bytes())
 if previous.get('source_zip_sha256')==hashobj.hexdigest() and previous.get('model_version')==PRELIMINARY_MODEL_VERSION:
  cache={r['issuer_id']:r for line in (D/'results.jsonl').read_text().splitlines() if (r:=json.loads(line)).get('model_version')==PRELIMINARY_MODEL_VERSION}
with ZipFile(D/'companyfacts.zip') as z:
 rows=[old if (old:=cache.get(c['issuer_id'])) and old.get('model_version')==PRELIMINARY_MODEL_VERSION and old.get('reason')!='sec_payload_or_identity_invalid' else score(c,z) for c in queue]
if args.risk_info or args.risk_receipt:
 try:
  risk_raw=args.risk_receipt.read_bytes() if args.risk_receipt else None
  risk_idx,risk_status=safe_receipt(risk_raw,now.date())
 except OSError:
  risk_raw=None
  risk_idx,risk_status={},"receipt_unreadable"
 # A cache may contain a previous sidecar: replace only that projection, never fields or score.
 rows=[annotate({k:v for k,v in row.items() if k!="sec_risk_info"},risk_idx,now.date()) for row in rows]
else:
 rows=[{k:v for k,v in row.items() if k!="sec_risk_info"} for row in rows]
dump=lambda x:json.dumps(x,ensure_ascii=True,default=str,separators=(',',':'))
counts=Counter(r['score_type'] for r in rows)
unscored=Counter(r.get('reason','no_observable_core_component') for r in rows if r['score_type']=='unscored')
report={'as_of':now,'cohort':len(queue)+101,'prior_scored_unchanged':101,'attempted':len(rows),'new_scored':counts['preliminary'],'all_version_scored_for_tracking_only':101+counts['preliminary'],'single_component_very_low':sum(r.get('confidence')=='very_low' for r in rows),'still_unscored':counts['unscored'],'score_counts':counts,'unscored_reasons':unscored,
 'model_version':PRELIMINARY_MODEL_VERSION,'source_url':'https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip','source_last_modified_utc':args.source_last_modified,'source_zip_sha256':hashobj.hexdigest(),'milestone_input_sha256':sha256(mfile.read_bytes()).hexdigest(),
 'scope':'financial preliminary; no market price valuation or full risk review', 'research_only':True,'investment_approved':False}
if args.risk_info or args.risk_receipt:
 report["sec_risk_info"]={"mode":"informational_only","affects_score_or_gate":False,
     "rows_with_any_check":sum(r["sec_risk_info"]["coverage"]>0 for r in rows),
     "receipt_status":risk_status,
     "receipt_sha256":sha256(risk_raw).hexdigest() if risk_raw else None}
(D/'results.jsonl').write_text(''.join(dump(r)+'\n' for r in rows))
(D/'summary.json').write_text(json.dumps(report,default=str,ensure_ascii=True,indent=2)+'\n')
print(json.dumps(report,default=str,indent=2))
