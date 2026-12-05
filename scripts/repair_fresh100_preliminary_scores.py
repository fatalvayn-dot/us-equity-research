"""Apply observable-data fallback scoring to Fresh100 rows left unscored."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

from equity_research.cache import encode
from equity_research.evidence_bundle import read_bundle
from equity_research.preliminary import (PRELIMINARY_MODEL_IDS, PRELIMINARY_MODEL_VERSION, PRELIMINARY_MODEL_VERSIONS,
    allows_research_ranking, preliminary_price_key, preliminary_score)
from equity_research.score_html import render_score_html
from equity_research.scoring import render_score_markdown


def repair(*, financial, valuation, sources, scoring):
    financial = json.loads(Path(financial).read_text())
    valuation = json.loads(Path(valuation).read_text())
    scoring = Path(scoring)
    report_path = scoring / 'report.json.gz'
    report = json.loads(gzip.decompress(report_path.read_bytes()))
    model_version = report.get('model_version', PRELIMINARY_MODEL_VERSION)
    if model_version not in PRELIMINARY_MODEL_VERSIONS:
        raise ValueError("repair expects a versioned Fresh100 preliminary report")
    raw_by_id = {row['issuer_id']: row for row in financial['companies']}
    valuations = {row['issuer_id']: row for row in valuation['companies']}
    responses = {}
    for bundle in sources:
        for response in read_bundle(bundle):
            key = (response.url, response.sha256)
            old = responses.get(key)
            if old is None or response.retrieved_at > old.retrieved_at:
                responses[key] = response

    repaired = []
    for row in report['companies']:
        if row.get('score_type') != 'unscored':
            continue
        source = raw_by_id.get(row['issuer_id'])
        valuation_row = valuations.get(row['issuer_id'])
        if source is None:
            continue
        source = {**source, 'financial_assessment': row.get('financial_review', {})}
        response = responses.get(preliminary_price_key(source, valuation_row))
        partial = preliminary_score(source, None, valuation_row, response, model_version=model_version)
        if partial.get('score_type') != 'preliminary' or partial.get('total_score') is None:
            continue
        row['unresolved_gates'] = list(row.get('blockers') or [])
        row['blockers'] = []
        row.update(partial)
        row.update(status=('preliminary_research_hypothesis' if allows_research_ranking(row) else 'preliminary_list_only'),
                   model_id=PRELIMINARY_MODEL_IDS[model_version],
                   model_scope_eligible=False, investment_approved=False)
        row['limitations'] = list(dict.fromkeys(row.get('limitations', []) + [
            'fallback_repaired_from_raw_batch_and_hash_matched_quote_evidence',
            'preliminary_score_reweights_only_observed_components',
            'participation_and_alcohol_activity_screens_not_cleared']))
        repaired.append(row['symbol'])

    companies = report['companies']
    full = [r for r in companies if r.get('score_type') == 'full' and r.get('total_score') is not None]
    preliminary = [r for r in companies if r.get('score_type') == 'preliminary' and r.get('total_score') is not None]
    ranked = [r for r in preliminary if allows_research_ranking(r)]
    ranked.sort(key=lambda r: (-float(r['total_score']), r['symbol'], r['issuer_id']))
    for row in preliminary:
        row['rank'] = None
        if not allows_research_ranking(row):
            row.pop('preliminary_rank', None)
    for index, row in enumerate(ranked, 1):
        row['rank'] = index
    report['summary'].update(
        preliminary_score_companies=len(preliminary),
        scored_with_full_or_preliminary=len(full) + len(preliminary),
        unscored=sum(r.get('score_type') == 'unscored' for r in companies),
    )
    if model_version == PRELIMINARY_MODEL_VERSION:
        report['summary']['single_component_very_low_companies'] = sum(r.get('confidence') == 'very_low' for r in preliminary)
    report['summary']['preliminary_ranking'] = [
        {'rank': i, 'symbol': r['symbol'], 'issuer_id': r['issuer_id'],
         'score': r['total_score'], 'coverage_pct': r['data_coverage_pct'],
         'confidence': r['confidence']}
        for i, r in enumerate(ranked, 1)
    ]

    report_path.write_bytes(gzip.compress(json.dumps(report, default=encode, sort_keys=True).encode(), mtime=0))
    (scoring / 'report.md').write_text(render_score_markdown(report), encoding='utf-8')
    (scoring / 'report.html').write_text(render_score_html(report), encoding='utf-8')
    columns = ('symbol', 'issuer_id', 'score_type', 'total_score', 'data_coverage_pct', 'confidence',
               'model_version', 'missing_fields', 'risk_flags', 'used_weights', 'hard_exclusion')
    table = io.StringIO(newline='')
    if model_version == PRELIMINARY_MODEL_VERSION:
        columns += ('observed_component_count', 'ranking_eligible', 'decision_eligible')
    writer = csv.DictWriter(table, fieldnames=columns, extrasaction='ignore')
    writer.writeheader()
    for row in companies:
        writer.writerow({k: json.dumps(row.get(k), default=encode, ensure_ascii=False)
                         if isinstance(row.get(k), (dict, list)) else row.get(k) for k in columns})
    (scoring / 'companies.csv').write_text(table.getvalue(), encoding='utf-8')
    manifest_path = scoring / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['summary'] = report['summary']
    manifest['files'] = {name: hashlib.sha256((scoring / name).read_bytes()).hexdigest()
                         for name in ('report.json.gz', 'report.md', 'report.html', 'companies.csv')}
    manifest_path.write_text(json.dumps(manifest, default=encode, indent=2) + '\n', encoding='utf-8')
    return repaired, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--financial', required=True, help='raw Fresh100 batch.json')
    parser.add_argument('--valuation', required=True, help='same-run valuation report.json')
    parser.add_argument('--sources', action='append', required=True, help='same-run evidence bundle; repeatable')
    parser.add_argument('--scoring', required=True, help='directory containing report.json.gz and companies.csv')
    args = parser.parse_args()
    repaired, report = repair(financial=args.financial, valuation=args.valuation,
                              sources=args.sources, scoring=args.scoring)
    print(json.dumps({'repaired_symbols': repaired,
                      'full': report['summary']['full_score_companies'],
                      'preliminary': report['summary']['preliminary_score_companies'],
                      'scored': report['summary']['scored_with_full_or_preliminary'],
                      'unscored': report['summary']['unscored']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
