from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
import json, os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo
from equity_research.forward_valuation import ratios

symbols=('RIGL','EOG')
session='2026-12-04'
endpoint='https://data.alpaca.markets/v2/stocks/bars'
params={'symbols':','.join(symbols),'start':session+'T05:00:00Z','end':'2026-12-05T04:59:59Z',
        'timeframe':'1Day','adjustment':'raw','feed':'sip','limit':10}
url=endpoint+'?'+urlencode(params)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kw): return None

def bars(raw):
    data=json.loads(raw,parse_float=D)
    grouped=data['bars']
    if data.get('next_page_token') or not isinstance(grouped,dict) or set(grouped)-set(symbols):
        raise ValueError('unverified response coverage')
    found={}
    for symbol in symbols:
        rows=grouped.get(symbol,[])
        if len(rows)!=1: continue
        b=rows[0]
        t=datetime.fromisoformat(b['t'])
        close=b['c']
        if t.tzinfo and t.astimezone(ZoneInfo('America/New_York')).date().isoformat()==session and type(close) in (D,int) and D(close).is_finite() and close>0:
            found[symbol]=(D(close),b['t'])
    return found

def valuation_rigl(close, sec):
    r=sec['RIGL']
    get=lambda k:D(r[k]['value'])
    cells={k:get(k) for k in ('revenue','operating_cash_flow','liabilities')}
    cells['capital_expenditure']=get('capex')
    assert r['capex']['format']=='ixt:fixed-zero' and get('capex')==0
    shares=get('shares')
    out=ratios(close,shares,cells)
    no_capex=ratios(close,shares,{k:v for k,v in cells.items() if k!='capital_expenditure'})
    checks={'fcf_yield_available':out['fcf_yield_pct'] is not None, 'sales_multiple_available':out['price_to_sales'] is not None,
       'sales_multiple_matches_archive':out['price_to_sales']=='2.68','liabilities_nonnegative':get('liabilities')>=0,
       'missing_capex_withholds_fcf_yield':no_capex['fcf_yield_pct'] is None,
       'zero_capex_no_subtraction':get('operating_cash_flow')-get('capex')==get('operating_cash_flow')}
    return checks

def main():
    sec=json.loads(Path('docs/evidence/us-forward-rigl-eog-targeted-sec.json').read_bytes())
    e=sec['EOG']; eocf=D(e['operating_cash_flow']['value'])
    assert (eocf,eocf-D(e['capex_oil_gas']['value'])-D(e['capex_other_ppe']['value']),D(e['cover_crosscheck']['value']))==(10044000000,3450000000,536491493)
    found={}; digest=None; code=None; error=None
    key=os.environ.get('ALPACA_API_KEY_ID'); secret=os.environ.get('ALPACA_API_SECRET_KEY')
    if key and secret:
        try:
            req=Request(url,headers={'APCA-API-KEY-ID':key,'APCA-API-SECRET-KEY':secret,'Accept':'application/json','Accept-Encoding':'identity'})
            with build_opener(NoRedirect()).open(req,timeout=25) as r:
                code=r.status
                raw=r.read(65537)
            if len(raw)>65536: raise ValueError('response too large')
            digest=sha256(raw).hexdigest()
            found=bars(raw)
        except HTTPError as exc:
            code=exc.code
            error='provider_http_error'
            raw=exc.read(65537)
            if len(raw)<=65536: digest=sha256(raw).hexdigest()
        except (URLError,TimeoutError,ValueError,TypeError,KeyError,AttributeError,ArithmeticError):
            error='transport_or_unverified_response'
    else: error='missing_actions_secrets'
    rows={}
    for s in symbols:
        status='GİRDİ EKSİK'
        checks={}
        if s=='RIGL' and s in found:
            checks=valuation_rigl(found[s][0],sec)
            status='GEÇTİ' if all(checks.values()) else 'KALDI'
        rows[s]={'status':status,'valuation_executed':bool(checks),'checks':checks,'price_receipt':{
          'source':'alpaca_sip_daily','session':session,'adjustment':'raw','field':'bars.'+s+'[0].c','url':url,
          'http_status':code,'bar_timestamp':found[s][1] if s in found else None,'response_sha256':digest,
          'verified_in_memory':s in found,'value_published':False,'issue':None if s in found else error or 'no_unique_matching_bar'}}
    verified=3+len(found)
    receipt={'kind':'gerçek Alpaca verisi; yalnız 4 Aralık seansı ve iki sembol; fiyat yayımlanmadı',
             'run':os.environ.get('GITHUB_RUN_ID'),'commit':os.environ.get('GITHUB_SHA'),
             'verified_inputs':verified,'missing_inputs':6-verified,'rows':rows}
    Path('targeted-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(receipt,ensure_ascii=False))
    if len(found)!=2: raise SystemExit(1)

if __name__=='__main__': main()
