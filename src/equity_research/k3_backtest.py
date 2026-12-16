"""K3 v1.1 pure offline contracts; no provider, storage or execution entry point.

All computations consume explicitly supplied in-memory evidence and derived
returns. They do not obtain or authenticate real source documents. A real run
requires a separate, reviewed implementation and a user-approved frozen receipt.
"""
from dataclasses import dataclass
from datetime import date, datetime, time
from hashlib import sha256
import json
import math
import re
from statistics import mean, median, stdev

SCHEMA="k3-synthetic-v1"
HEX=re.compile(r"[0-9a-f]{64}")
CIK=re.compile(r"[0-9]{10}")
ACCESSION=re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}")
ISSUER=re.compile(r"[A-Z0-9][A-Z0-9.-]{0,31}")
FORMS={"10-K","10-K/A","10-Q","10-Q/A"}
PARTITIONS=("development","validation","test")
NULL_COUNT=1000
PORTFOLIO_SIZE=5
MIN_MATCHED=30
MIN_COVERAGE=.8
MIN_TEST_MONTHS=12
MIN_CALENDAR_MONTHS=36
NULL_ALGORITHM="sha256-rank-v1"
STAT_KEYS={"scheduled_months","valid_months","mean_ic","sample_std","se","ci_low","ci_high","hac_lag","hac_se","hac_ci_low","hac_ci_high"}

def require(condition,code):
    if not condition:raise ValueError(code)

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi

def finite(x):
    return type(x) in (int,float) and math.isfinite(x)

def hex_digest(x):
    return isinstance(x,str) and HEX.fullmatch(x) is not None

def aware(x):
    return isinstance(x,datetime) and x.tzinfo is not None and x.utcoffset() is not None

def validate_calendar(cal):
    require(isinstance(cal,(tuple,list)) and 1<=len(cal)<=30000,"calendar")
    require(all(type(x) is date and x.weekday()<5 for x in cal),"calendar_date")
    require(all(a<b for a,b in zip(cal,cal[1:])),"calendar_order")
    return tuple(cal)

@dataclass(frozen=True)
class Filing:
    cik: str
    accession: str
    form: str
    period_end: date
    published: date
    accepted: datetime|None
    source_sha256: str

def validate_filing(f):
    require(isinstance(f,Filing) and isinstance(f.cik,str) and CIK.fullmatch(f.cik) and
            isinstance(f.accession,str) and ACCESSION.fullmatch(f.accession) and f.form in FORMS and
            type(f.period_end) is date and type(f.published) is date and f.period_end<=f.published and
            hex_digest(f.source_sha256),"filing_identity")
    # Publication date and acceptance timestamp must refer to the same supplied
    # source-local calendar date; ambiguous evidence is rejected, not backdated.
    require(f.accepted is None or (aware(f.accepted) and f.accepted.date()==f.published),"filing_timestamp")

def filing_available(f,decision,cal):
    validate_filing(f);cal=validate_calendar(cal)
    require(aware(decision) and decision.date() in cal,"decision_session")
    if f.accepted is not None:
        return f.published<=decision.date() and f.accepted<=decision
    # Date only: first actual supplied exchange session strictly after publication.
    return f.published<decision.date()

def latest_filing(filings,cik,period_end,decision,cal):
    require(isinstance(cik,str) and CIK.fullmatch(cik) and type(period_end) is date,"filing_query")
    rows=list(filings)
    for f in rows:validate_filing(f)
    require(len({(f.cik,f.accession) for f in rows})==len(rows),"duplicate_filing")
    eligible=[f for f in rows if f.cik==cik and f.period_end==period_end and filing_available(f,decision,cal)]
    if not eligible:return None
    latest_day=max(f.published for f in eligible)
    latest=[f for f in eligible if f.published==latest_day]
    if len(latest)==1:return latest[0]
    # An unknown intraday sequence cannot establish which version was latest.
    require(all(f.accepted is not None for f in latest),"ambiguous_filing_order")
    latest.sort(key=lambda f:f.accepted)
    require(latest[-1].accepted!=latest[-2].accepted,"ambiguous_filing_order")
    return latest[-1]

@dataclass(frozen=True)
class Component:
    name:str
    version:str
    source:str
    information_cutoff:str
    transformation:str
    status:str
    reason:str|None
    observed_sessions:int
    expected_sessions:int

def component_audit(expected,rows):
    expected=tuple(expected);rows=tuple(rows)
    require(expected and len(set(expected))==len(expected) and all(isinstance(x,str) and x for x in expected),"component_expected")
    seen=set()
    for r in rows:
        require(isinstance(r,Component) and all(isinstance(x,str) and x.strip() for x in
            (r.name,r.version,r.source,r.information_cutoff,r.transformation)),"component_identity")
        require(r.name in expected and r.name not in seen,"component_census")
        require(r.status in ("verified","partial","unavailable") and integer(r.expected_sessions,1,30000) and
                integer(r.observed_sessions,0,r.expected_sessions),"component_coverage")
        if r.status=="verified":
            require(r.reason is None and r.observed_sessions==r.expected_sessions,"component_verified")
        else:
            require(isinstance(r.reason,str) and bool(r.reason.strip()),"component_missing_reason")
        seen.add(r.name)
    return seen==set(expected) and all(r.status=="verified" for r in rows)

@dataclass(frozen=True)
class Span:
    name:str
    start:int
    stop:int  # exclusive

@dataclass(frozen=True)
class Formation:
    partition:str
    decision_index:int
    entry_index:int
    due_index:int
    overlapping_previous:bool

def formations(cal,spans,horizon):
    cal=validate_calendar(cal);spans=tuple(spans)
    require(integer(horizon,1,500) and len(spans)==3 and all(isinstance(s,Span) for s in spans),"split_schema")
    require(tuple(s.name for s in spans)==PARTITIONS,"split_order")
    gap=max(21,horizon)
    for s in spans:
        require(integer(s.start,0,len(cal)-1) and integer(s.stop,s.start+1,len(cal)),"split_bounds")
    require(all(b.start-a.stop>=gap for a,b in zip(spans,spans[1:])),"split_embargo")
    out=[]
    for s in spans:
        previous=None
        for i in range(s.start,s.stop):
            d=cal[i]
            # The first session of a calendar month, never a substitute after a split.
            if i and (cal[i-1].year,cal[i-1].month)==(d.year,d.month):continue
            if i==0 and d.day>7:continue
            entry=i+1;due=entry+horizon
            if due>=s.stop:continue
            overlap=previous is not None and entry<=previous
            out.append(Formation(s.name,i,entry,due,overlap))
            previous=due
    return tuple(out)

def pool_ids(pool):
    pool=tuple(pool)
    require(len(pool)<=667 and all(isinstance(x,str) and ISSUER.fullmatch(x) for x in pool),"pool_identity")
    require(len(set(pool))==len(pool),"pool_duplicate")
    return tuple(sorted(pool))

def null_portfolios(pool,formation_date,seed):
    pool=pool_ids(pool)
    require(len(pool)>=PORTFOLIO_SIZE and type(formation_date) is date and integer(seed,0,2**64-1),"null_input")
    # Deterministic uniform hash ranks per draw, with no score/outcome input.
    prefix=f"{NULL_ALGORITHM}:{seed}:{formation_date.isoformat()}:"
    return tuple(tuple(sorted(pool,key=lambda s:(sha256(f"{prefix}{draw}:{s}".encode()).digest(),s))[:PORTFOLIO_SIZE])
                 for draw in range(NULL_COUNT))

def validate_observations(pool,scores,net):
    require(isinstance(scores,dict) and isinstance(net,dict) and set(scores)==set(pool) and set(net)==set(pool),"observation_census")
    require(all(x is None or (finite(x) and 0<=x<=100) for x in scores.values()),"score_range")
    require(all(x is None or (finite(x) and x>=-100) for x in net.values()),"return_range")

def percentile(values,q):
    a=sorted(values);i=(len(a)-1)*q;lo=math.floor(i);hi=math.ceil(i)
    return a[lo]+(a[hi]-a[lo])*(i-lo)

def compare_null(pool,scores,net,formation_date,seed,benchmark_net_pct):
    pool=pool_ids(pool);validate_observations(pool,scores,net)
    require(type(formation_date) is date and integer(seed,0,2**64-1),"null_input")
    require(benchmark_net_pct is None or (finite(benchmark_net_pct) and benchmark_net_pct>=-100),"benchmark")
    n=sum(net[x] is not None for x in pool)
    result={"eligible_count":len(pool),"observed_count":n,"null_count":0,"reason":None,
            "top5_net_pct":None,"null_mean_pct":None,"null_median_pct":None,
            "null_p05_pct":None,"null_p95_pct":None,"top5_percentile":None,"tail_probability":None,
            "benchmark_excess_pp":None}
    # Strict predeclared economic policy: any missing eligible outcome blocks
    # the formation's comparison, rather than selecting a surviving pool.
    if len(pool)<PORTFOLIO_SIZE:result["reason"]="insufficient_pool"
    elif any(scores[x] is None for x in pool):result["reason"]="missing_score"
    elif n!=len(pool):result["reason"]="missing_outcome"
    elif benchmark_net_pct is None:result["reason"]="missing_benchmark"
    if result["reason"]:return result
    top=sorted(pool,key=lambda x:(-scores[x],x))[:PORTFOLIO_SIZE]
    top_return=mean(net[x] for x in top)
    values=[mean(net[x] for x in draw) for draw in null_portfolios(pool,formation_date,seed)]
    result.update(null_count=NULL_COUNT,top5_net_pct=top_return,
        null_mean_pct=mean(values),null_median_pct=median(values),
        null_p05_pct=percentile(values,.05),null_p95_pct=percentile(values,.95),
        top5_percentile=100*(sum(x<top_return for x in values)+.5*sum(x==top_return for x in values))/NULL_COUNT,
        tail_probability=(1+sum(x>=top_return for x in values))/(NULL_COUNT+1),
        benchmark_excess_pp=top_return-benchmark_net_pct)
    return result

def ranks(values):
    order=sorted(range(len(values)),key=lambda i:values[i]);out=[0.0]*len(values)
    i=0
    while i<len(order):
        j=i+1
        while j<len(order) and values[order[j]]==values[order[i]]:j+=1
        for index in order[i:j]:out[index]=(i+1+j)/2
        i=j
    return out

def spearman(x,y):
    require(len(x)==len(y) and all(finite(v) for v in (*x,*y)),"ic_inputs")
    if len(x)<3:return None
    a=ranks(x);b=ranks(y);ma=mean(a);mb=mean(b)
    da=[v-ma for v in a];db=[v-mb for v in b]
    den=math.sqrt(sum(v*v for v in da)*sum(v*v for v in db))
    return max(-1.,min(1.,sum(u*v for u,v in zip(da,db))/den)) if den else None

def monthly_ic(pool,scores,net):
    pool=pool_ids(pool);validate_observations(pool,scores,net)
    matched=[x for x in pool if scores[x] is not None and net[x] is not None]
    coverage=len(matched)/len(pool) if pool else 0.
    result={"eligible":len(pool),"matched":len(matched),"coverage_pct":100*coverage,"ic":None,"reason":None}
    if len(matched)<MIN_MATCHED or coverage<MIN_COVERAGE:
        result["reason"]="insufficient_coverage"
    else:
        result["ic"]=spearman([scores[x] for x in matched],[net[x] for x in matched])
        if result["ic"] is None:result["reason"]="constant_series"
    return result

def t_critical_95(df):
    # Exact Student-t CDF by angle substitution; integral cos^(df-1)(theta)
    # recurrence, then bisection. No external numerical dependencies.
    require(integer(df,1,1200),"degrees_of_freedom")
    def integral(theta):
        n=df-1
        si=math.sin(theta);co=math.cos(theta)
        if n%2:val=si;start=3
        else:val=theta;start=2
        for k in range(start,n+1,2):
            val=si*co**(k-1)/k+(k-1)*val/k
        return val
    normalizer=integral(math.pi/2);lo=0.;hi=100.
    for _ in range(70):
        mid=(lo+hi)/2
        if integral(math.atan(mid/math.sqrt(df)))/normalizer<.95:lo=mid
        else:hi=mid
    return (lo+hi)/2

def month_index(s):
    require(isinstance(s,str) and re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])",s),"month")
    return int(s[:4])*12+int(s[5:])-1

def ic_summary(months,hac_lag):
    months=tuple(months)
    require(1<=len(months)<=1201 and integer(hac_lag,0,len(months)-1),"monthly_scope")
    indices=[month_index(m) for m,v in months]
    require(all(b==a+1 for a,b in zip(indices,indices[1:])),"monthly_order_or_gap")
    require(all(v is None or (finite(v) and -1<=v<=1) for m,v in months),"ic_range")
    values=[v for m,v in months if v is not None];n=len(values)
    result={key:None for key in STAT_KEYS}
    result.update(scheduled_months=len(months),valid_months=n,hac_lag=hac_lag)
    if not n:return result
    avg=mean(values);result["mean_ic"]=avg
    if n<2:return result
    sd=stdev(values);se=sd/math.sqrt(n);critical=t_critical_95(n-1)
    result.update(sample_std=sd,se=se,ci_low=avg-critical*se,ci_high=avg+critical*se)
    # Conservative missing-month policy: no HAC claim on compressed months.
    if n!=len(months):return result
    residuals=[v-avg for v in values]
    variance=sum(x*x for x in residuals)
    for lag in range(1,hac_lag+1):
        weight=1-lag/(hac_lag+1)
        variance+=2*weight*sum(residuals[i]*residuals[i-lag] for i in range(lag,n))
    # Intercept-only Newey-West with Bartlett weights and n/(n-1) correction.
    require(variance>=-1e-12,"hac_variance")
    hse=math.sqrt(max(variance,0)*n/(n-1))/n
    result.update(hac_se=hse,hac_ci_low=avg-critical*hse,hac_ci_high=avg+critical*hse)
    return result

def synthetic_receipt(summary,calendar_months,historical_universe_verified,pit_verified,plan_sha256):
    """Closed aggregate output, no arbitrary strings or provider payload fields."""
    require(isinstance(summary,dict) and set(summary)==STAT_KEYS,"publication_schema")
    require(integer(calendar_months,1,1201) and type(historical_universe_verified) is bool and
            type(pit_verified) is bool and hex_digest(plan_sha256),"publication_metadata")
    scheduled=summary["scheduled_months"];n=summary["valid_months"]
    require(integer(scheduled,1,calendar_months) and integer(n,0,scheduled) and
            integer(summary["hac_lag"],0,scheduled-1),"publication_census")
    for key in STAT_KEYS-{"scheduled_months","valid_months","hac_lag"}:
        value=summary[key]
        require(value is None or finite(value),"publication_number")
        if value is not None:
            limit=1 if key=="mean_ic" else 100
            require(-limit<=value<=limit,"publication_range")
            if key in ("sample_std","se","hac_se"):require(value>=0,"publication_range")
    avg=summary["mean_ic"]
    require((avg is None)==(n==0),"publication_ic")
    ordinary=("sample_std","se","ci_low","ci_high")
    require(all((summary[x] is None)==(n<2) for x in ordinary),"publication_ci")
    if n>=2:
        se=summary["sample_std"]/math.sqrt(n)
        critical=t_critical_95(n-1)
        require(math.isclose(summary["se"],se,rel_tol=1e-12,abs_tol=1e-12) and
                math.isclose(summary["ci_low"],avg-critical*se,rel_tol=1e-12,abs_tol=1e-12) and
                math.isclose(summary["ci_high"],avg+critical*se,rel_tol=1e-12,abs_tol=1e-12),"publication_ci_binding")
    has_hac=n>=2 and n==scheduled
    require(all((summary[x] is not None)==has_hac for x in ("hac_se","hac_ci_low","hac_ci_high")),"publication_hac")
    if has_hac:
        require(math.isclose(summary["hac_ci_low"],avg-critical*summary["hac_se"],rel_tol=1e-12,abs_tol=1e-12) and
                math.isclose(summary["hac_ci_high"],avg+critical*summary["hac_se"],rel_tol=1e-12,abs_tol=1e-12),"publication_hac_binding")
    return {"schema":SCHEMA,"mode":"synthetic_only","decision":"synthetic_only","real_run_authorized":False,
            "plan_sha256":plan_sha256,"calendar_months":calendar_months,
            "survivorship_bias":not historical_universe_verified,"pit_verified":pit_verified,
            "statistics":{k:summary[k] for k in sorted(STAT_KEYS)}}

def draft_plan_receipt(cal,spans,horizon,seed,cutoff_utc,model_commit,model_digest,
                       universe_digest,policy_digest,component_digest,hac_lag,cost_bps):
    """A proposed, hash-bound plan, never an authorization or real run receipt.

    The fixed policies here are proposed offline defaults. Actual data provenance,
    calendar, cost/FX/entry conventions, and approved hash need separate review.
    """
    cal=validate_calendar(cal);spans=tuple(spans);fs=formations(cal,spans,horizon)
    require(type(cutoff_utc) is time and cutoff_utc.tzinfo is None,"plan_cutoff")
    require(isinstance(model_commit,str) and re.fullmatch(r"[0-9a-f]{40}",model_commit) and
            all(hex_digest(x) for x in (model_digest,universe_digest,policy_digest,component_digest)),"plan_identity")
    require(integer(seed,0,2**64-1) and integer(hac_lag,0,1200) and finite(cost_bps) and 0<=cost_bps<=10000,"plan_parameters")
    counts={name:sum(x.partition==name for x in fs) for name in PARTITIONS}
    require(all(counts.values()) and hac_lag<counts["test"],"plan_formation_scope")
    calendar_months=(cal[-1].year-cal[0].year)*12+cal[-1].month-cal[0].month+1
    plan={"schema":"k3-draft-plan-v1","approval":"required","real_run_authorized":False,
          "calendar_start":cal[0].isoformat(),"calendar_end":cal[-1].isoformat(),"calendar_months":calendar_months,
          "calendar_sha256":digest([d.isoformat() for d in cal]),
          "formation_sha256":digest([[x.partition,x.decision_index,x.entry_index,x.due_index,x.overlapping_previous] for x in fs]),
          "formation_counts":counts,"spans":[{"partition":s.name,"start_index":s.start,"stop_exclusive":s.stop} for s in spans],
          "horizon_sessions":horizon,"embargo_sessions":max(21,horizon),"cutoff_utc":cutoff_utc.isoformat(),
          "entry_policy":"next_session_close","due_policy":"entry_plus_h_sessions_close",
          "model_commit":model_commit,"model_sha256":model_digest,"universe_sha256":universe_digest,
          "input_policy_sha256":policy_digest,"component_matrix_sha256":component_digest,
          "null_algorithm":NULL_ALGORITHM,"null_seed":seed,"null_count":NULL_COUNT,"portfolio_size":PORTFOLIO_SIZE,
          "benchmark":"SPY","currency":"EUR","cost_model":"proposed_equal_roundtrip_bps","cost_bps":cost_bps,
          "fx_policy":"point_in_time_available_at_execution","corporate_actions":"verified_or_unmeasurable",
          "missing_economic_policy":"block_formation","missing_ic_policy":"report_coverage_and_exclude_missing_pairs",
          "hac_lag":hac_lag,"ic_method":"monthly_spearman_average_rank",
          "min_matched":MIN_MATCHED,"min_coverage_pct":80,"min_test_months":MIN_TEST_MONTHS,
          "preferred_calendar_months":MIN_CALENDAR_MONTHS,
          "success_gate":"positive_ic_t95_and_hac_lower_positive_and_top5_above_null_median",
          "inconclusive_gate":"insufficient_pit_coverage_or_duration_or_dependence",
          "survivorship_policy":"label_unverified_history_restrict_claim"}
    return {**plan,"plan_sha256":digest(plan)}
