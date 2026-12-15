"""Date-bound P9 measurement reference; never reuse stale eligibility."""
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
import subprocess
from scripts import estimated_shariah as e
from scripts import score_ledger as ledger

RUN_ID=49588026267
ARTIFACT_ID=16903686944
DIGEST="541fa88f7732c09429ab97140281ed91a69a7cf332f4598f4b6828d88881d1d4"
SESSION="2026-12-14"
STATUS_ORDER=("UYGUNSUZ","TAHMİNİ UYGUN","BELİRSİZ")
BASE_COUNTS=(4,22,186)
TOP_COUNTS=(0,4,16)
REVIEW_SYMBOLS=("INTU","AMAT","GMED")

def decode(data,digest):
    if len(data)>32_000_000 or sha256(data).hexdigest()!=digest:
        raise ValueError("P9 artifact digest")
    with ZipFile(BytesIO(data)) as z:
        infos=z.infolist()
        if len(infos)!=1 or infos[0].filename!="p9-participation.json" or infos[0].file_size>32_000_000:
            raise ValueError("P9 artifact layout")
        return ledger.loads(z.read(infos[0]))

def validated_measurement(obj,report,members,session):
    if session!=SESSION or obj["reference_session"]!=session or obj["method"]!=e.VERSION:
        return None
    rows=obj["rows"]
    if not isinstance(rows,list) or not 212<=len(rows)<=232:
        raise ValueError("P9 census")
    by={}
    for row in rows:
        e.validate_row(row)
        cik=row["issuer_id"]
        if cik in by or row["reference_session"]!=session:
            raise ValueError("P9 row binding")
        if "top20" in row["cohorts"] and members.get(cik)!=row["symbol"]:
            raise ValueError("P9 candidate identity")
        by[cik]=row
    counts=e.summarize(rows)
    if counts!=obj["counts"] or counts["base212"]["n"]!=212 or counts["top20"]["n"]!=20:
        raise ValueError("P9 group census")
    if tuple(counts["base212"][k] for k in STATUS_ORDER)!=BASE_COUNTS or tuple(counts["top20"][k] for k in STATUS_ORDER)!=TOP_COUNTS:
        raise ValueError("P9 measurement mismatch")
    expected={x["issuer_id"] for x in report["candidates"]}
    measured={x["issuer_id"] for x in rows if "top20" in x["cohorts"]}
    if expected!=measured:
        return None
    if type(obj["observed_month_ends"]) is not int or not 0<=obj["observed_month_ends"]<=36 or type(obj["sec_get"]) is not int or obj["sec_get"]<0:
        raise ValueError("P9 counters")
    # Recalculate review_list from current confidence, coverage and risks;
    # a measurement never overrides today's candidate constraints.
    return rows,session,obj["observed_month_ends"],obj["sec_get"]

def measurement_for_report(report,members,session):
    if session!=SESSION:return None
    try:
        data=ledger.api(f"repos/{ledger.REPO}/actions/artifacts/{ARTIFACT_ID}/zip")
        return validated_measurement(decode(data,DIGEST),report,members,session)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError):
        return None

def render_reference(reused):
    return ("\n## P9 tarihli ölçüm referansı\n"
            f"Referans seans: {SESSION}; [ölçüm koşusu #{RUN_ID}](https://github.com/{ledger.REPO}/actions/runs/{RUN_ID}).\n"
            "212 şirket: UYGUNSUZ 4; TAHMİNİ UYGUN 22; BELİRSİZ 186. "
            "Faaliyet: temiz 187; inceleme 20; doğrulanamadı 5.\n"
            "Ölçümün ilk 20'si: UYGUNSUZ 0; TAHMİNİ UYGUN 4; BELİRSİZ 16.\n"
            "Ölçümün inceleme listesi: INTU, AMAT, GMED.\n"
            +("Aynı seans ve aynı aday kümesi: doğrulanmış ölçüm satırları kullanıldı; güncel risk ve kapsam filtresi tekrar uygulandı.\n"
              if reused else "Tarihsel referans; güncel inceleme listesi yeni taramadan hesaplandı, eski uygunluk taşınmadı.\n"))
