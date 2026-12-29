"""Offline preflight. Never imports training code."""
import argparse,hashlib,json,pathlib,re,sqlite3
ROOT=pathlib.Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def run(h,permission=None,coverage=None,*,database=":memory:"):
    if h not in (5,21):raise ValueError('HORIZON')
    for ref in (permission,coverage):
        if ref is not None and not re.fullmatch('[0-9a-f]{64}',ref):raise ValueError('REFERENCE')
    pins=(ROOT/'pins').read_bytes()
    if sha(pins)!='ea269a1792524b809c19c6dbb6f53da2b673c309ea5a0bdfeaa365e43538ef86':raise ValueError('PIN_CHANGE')
    evidence={}
    for line in pins.decode().splitlines():
        expected,name=line.split()
        if sha((ROOT/name).read_bytes())!=expected:raise ValueError('EVIDENCE_CHANGE')
        evidence[name]=expected
    spec=dict(version=17,code=sha(pathlib.Path(__file__).read_bytes()),horizon=h,
              role='primary' if h==5 else 'conditional',sealed=[2024,2025],
              labels='known < min(first_validation,2023-12-29T21:00:00Z)',
              benchmarks=['up','down','momentum21','net_SPY'],permission_ref=permission,
              coverage_ref=coverage,prior='synthetic_only',evidence=evidence)
    key=sha(encode(spec).encode())
    reasons=['PERMISSION_UNVERIFIED' if permission else 'NO_PERMISSION',
             'COVERAGE_UNVERIFIED' if coverage else 'NO_REAL_COVERAGE']
    receipt=encode(dict(summary=spec,id=key,selection=False,status='REJECTED',reasons=reasons))
    with sqlite3.connect(database) as db:
        db.execute('CREATE TABLE IF NOT EXISTS decisions(id TEXT PRIMARY KEY, receipt TEXT NOT NULL)')
        new=db.execute('INSERT OR IGNORE INTO decisions VALUES (?,?)',(key,receipt)).rowcount
        old=db.execute('SELECT receipt FROM decisions WHERE id=?',(key,)).fetchone()[0]
        if old!=receipt:raise ValueError('RECEIPT_CONFLICT')
    return dict(replay=not new,receipt=json.loads(old))
if __name__=='__main__':
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--h',required=True,type=int,choices=(5,21))
    p.add_argument('--permission',type=str)
    p.add_argument('--coverage',type=str)
    try:print(encode(run(**vars(p.parse_args()))))
    except (ValueError,OSError,sqlite3.Error):raise SystemExit('PREFLIGHT_INVALID') from None
    raise SystemExit(2)
