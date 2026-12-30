"""Explainable, limited-sector research hypotheses, not investment approval."""
from .turkish import label, calculation_label
from dataclasses import asdict
from datetime import date,datetime,timedelta
from decimal import Decimal,localcontext

from .cache import encode
from . import cyclical_risk, cyclical_normalization
from .companyfacts import SecCompanyFacts,companyfacts_url
from .comparative import build_comparative_report
from .fields import SPECS
from .filingcheck import filing_derived_liabilities
from .market_history import parse_history,history_url
from .models import Fact,FactRequest,aware
from .policy import SCORE_WEIGHTS
from .sector_model_registry import (REGISTRY_VERSION, BASELINE_WEIGHTS,
    SectorModel, for_sic as sector_model_for_sic, rescale_component_points)
from .prices import PRICE_TTL
from .score_inputs import score_input_provenance
from .reporting import build_report
from .sec import DIRECTORY_URL
from .submissions import parse_submissions,submissions_url
from .sector_policy import definite_primary_activity_exclusion, excluded_banking_or_insurance
from .valuation import build_valuation_report
from .providers import ProviderFailure,Status
from .legal_evidence import registered_legal_contraindications as _legal_contraindications

from .sector_models import MODELS, PROFIT_BANDS
from .preliminary import (PRELIMINARY_MODEL_IDS, PRELIMINARY_MODEL_VERSION, PRELIMINARY_MODEL_VERSIONS,
    TWO_COMPONENT_MODEL_VERSION, allows_research_ranking, preliminary_price_key, preliminary_score)

MODEL_VERSION='technology-research-v1'
OPERATING_MODEL_V1='operating-sector-research-v1'
ACTIVE_MODEL_VERSION='operating-sector-research-batch-v2'
# v3 = v2 arithmetic plus declared alternates, used only when the exact required
# concept is absent. Every use is labeled; alternates are NOT equivalent concepts.
V3_MODEL_VERSION='operating-sector-research-batch-v3'
SECTOR_ADAPTIVE_MODEL_VERSION='operating-sector-research-sector-v1'
BATCH_MODELS=(ACTIVE_MODEL_VERSION,V3_MODEL_VERSION,SECTOR_ADAPTIVE_MODEL_VERSION,*PRELIMINARY_MODEL_VERSIONS)
ALTERNATE_DEFINITIONS=dict(revenue='revenue_total',capital_expenditure='productive_asset_cash_payments')
V3_ALTERNATE_POLICY='v3_declared_alternate_not_equivalent_to_required_definition'
# Batch artifacts are verified and transferred before scoring. This research
# policy allows that processing delay; live collectors keep their 15-minute TTL.
BATCH_MARKET_TTL=timedelta(hours=1)
LEGACY_MODELS={'3571':'electronic_computers_v1','3674':'semiconductors_v1',
               '7372':'prepackaged_software_v1'}
REQUIRED=('assets','liabilities','current_assets','current_liabilities','net_income',
          'operating_income','operating_cash_flow','capital_expenditure','revenue')
SHARE_UPLIFT=Decimal('.25')




def _at_least(value,bands):
    return next((Decimal(str(points)) for minimum,points in bands if value>=Decimal(str(minimum))),Decimal(0))


def _at_most(value,bands):
    return next((Decimal(str(points)) for maximum,points in bands if value<=Decimal(str(maximum))),Decimal(0))


def confirm_score_field(fact, companyfacts, payload, *, annual, original, as_of):
    """Apply the score's exact SEC confirmation to one selected annual fact."""
    spec = SPECS[fact.field]
    request = FactRequest(fact.issuer_id, fact.field, fact.period_start, fact.period_end,
                          'USD', 'currency', spec.accounting_definition, as_of)
    verified = SecCompanyFacts(None)._extract(request, spec.tag, companyfacts, payload)
    if verified is not None:
        if verified.value != fact.value:
            raise ValueError('current SEC confirmation mismatch')
        return dict(field=fact.field, selected=asdict(fact), confirmed=asdict(verified))
    if fact.field != 'liabilities':
        raise ValueError('current SEC confirmation missing')
    if (original is None or original.url != annual.source_url
            or not aware(original.retrieved_at) or original.retrieved_at > as_of):
        raise ValueError('original annual liabilities proof required')
    proof = filing_derived_liabilities(original.body, cik=fact.issuer_id, period_end=annual.report_end)
    if Decimal(proof['value']) != fact.value:
        raise ValueError('derived liabilities confirmation mismatch')
    return dict(field=fact.field, selected=asdict(fact),
                confirmation_method='original_filing_balance_equation',
                confirmation={**proof, 'source_url':original.url,
                              'retrieved_at':original.retrieved_at, 'raw_sha256':original.sha256})


def build_score_report(batch,current_comparison,prior_comparison,responses,*,as_of,model_version=MODEL_VERSION,sector_model_overrides=None):
    """Rebuild evidence and all components; incoming scores/approvals are ignored.

    Model coverage is restricted to explicitly reviewed SIC-exact operating routes.
    A score ranks research hypotheses, not purchases. All six components need
    verified inputs; critical review cannot be offset by any component points.
    """
    if not aware(as_of):raise ValueError('aware scoring cutoff required')
    if model_version not in (MODEL_VERSION, OPERATING_MODEL_V1, ACTIVE_MODEL_VERSION, V3_MODEL_VERSION, SECTOR_ADAPTIVE_MODEL_VERSION, *PRELIMINARY_MODEL_VERSIONS):
        raise ValueError('unsupported model version')
    model_registry=LEGACY_MODELS if model_version==MODEL_VERSION else MODELS
    if sector_model_overrides is not None:
        if model_version != SECTOR_ADAPTIVE_MODEL_VERSION:
            raise ValueError('sector overrides require adaptive model')
        if not isinstance(sector_model_overrides, dict) or any(
            not isinstance(value, SectorModel) or key != value.model_id
            for key, value in sector_model_overrides.items()
        ):
            raise ValueError('invalid sector model overrides')
    sources = {}
    sources_by_proof = {}
    for response in responses:
        if response.retrieved_at>as_of:continue
        sources_by_proof[(response.url,response.sha256)]=response
        old=sources.get(response.url)
        if old is None or response.retrieved_at>old.retrieved_at:sources[response.url]=response
        elif old.retrieved_at==response.retrieved_at and old.sha256!=response.sha256:raise ValueError('conflicting raw observations')
    financial=build_report(batch)
    no_comparisons = all(
        isinstance(period, dict) and period.get('schema_version') == 1 and period.get('companies') == []
        for period in (current_comparison, prior_comparison)
    )
    comparative = {}
    if not no_comparisons:
        comparison = build_comparative_report(current_comparison, prior_comparison)
        if datetime.fromisoformat(str(comparison['as_of'])) > as_of:
            raise ValueError('future comparison')
        comparative = {c['issuer_id']: c for c in comparison['companies']}
    provenance=score_input_provenance(batch,current_comparison,prior_comparison,as_of=as_of)
    market_ttl=BATCH_MARKET_TTL if model_version in BATCH_MODELS else PRICE_TTL
    valuations=build_valuation_report(batch,sources.values(),as_of=as_of,market_ttl=market_ttl,
        reviewed_classes=model_version==V3_MODEL_VERSION)
    by_valuation={c['issuer_id']:c for c in valuations['companies']}
    companies=[]
    for company in financial['companies']:
        cik,symbol=company['issuer_id'],company['symbol'];gate=company['financial_assessment']['quantitative_gate']
        row=dict(issuer_id=cik,symbol=symbol,status='review_required',model_version=model_version,
            model_id=None,components={k:dict(weight=w,score=None) for k,w in SCORE_WEIGHTS.items()},
            total_score=None,rank=None,blockers=[],model_scope_eligible=False,investment_approved=False,
            financial_review=company['financial_assessment'],valuation=None,market_risk=None,
            limitations=['research_threshold_hypotheses_not_validated_return_prediction',
                'qualitative_filings_news_governance_and_full_capital_changes_not_cleared'])
        if model_version in PRELIMINARY_MODEL_VERSIONS:
            row.update(score_type='unscored',data_coverage_pct=Decimal(0),confidence='low',
                missing_fields=[],risk_flags=[],used_weights={})
            if model_version == PRELIMINARY_MODEL_VERSION:
                row.update(ranking_eligible=False, decision_eligible=False)
        companies.append(row)
        # Permanent user policy takes precedence over financial quality and
        # model eligibility. Never publish bank/insurance research scores.
        metadata_for_exclusion=sources.get(submissions_url(cik))
        if metadata_for_exclusion is not None:
            try:
                exclusion_snapshot=parse_submissions(metadata_for_exclusion,cik)
            except (ProviderFailure,ValueError,KeyError,TypeError,ArithmeticError):
                exclusion_snapshot=None
            reason = None
            if exclusion_snapshot is not None:
                if model_version in (TWO_COMPONENT_MODEL_VERSION, PRELIMINARY_MODEL_VERSION):
                    if symbol in exclusion_snapshot.tickers and exclusion_snapshot.retrieved_at <= as_of:
                        reason = definite_primary_activity_exclusion(exclusion_snapshot.sic_label)
                elif (model_version == SECTOR_ADAPTIVE_MODEL_VERSION and
                      symbol in exclusion_snapshot.tickers and
                      definite_primary_activity_exclusion(exclusion_snapshot.sic_label)):
                    reason = definite_primary_activity_exclusion(exclusion_snapshot.sic_label)
                elif excluded_banking_or_insurance(exclusion_snapshot.sic_label):
                    reason = 'banking_or_insurance_permanently_excluded'
            if reason:
                row.update(status='excluded_sector',blockers=[reason])
                if model_version in PRELIMINARY_MODEL_VERSIONS:
                    row.update(score_type='excluded',hard_exclusion=reason)
                if model_version in (TWO_COMPONENT_MODEL_VERSION, PRELIMINARY_MODEL_VERSION):
                    row['exclusion_evidence'] = dict(sic=exclusion_snapshot.sic_label,
                        source_url=exclusion_snapshot.source_url, raw_sha256=exclusion_snapshot.raw_sha256)
                continue
        if gate=='critical_review_required':
            row.update(status='critical_review_required',blockers=['critical_financial_review']);continue
        if gate=='invalid_evidence':row['blockers']=['invalid_financial_evidence'];continue
        # A model-unsupported issuer cannot become scoreable by collecting
        # more prices. Check its observed SEC category first so that the
        # missing-valuation queue contains only potentially modeled issuers.
        # Unavailable/malformed metadata is not treated as evidence of an
        # unsupported SIC: its existing valuation/source gate still applies.
        metadata_for_scope=sources.get(submissions_url(cik))
        if metadata_for_scope is not None:
            try:
                scope_snapshot=parse_submissions(metadata_for_scope,cik)
            except (ProviderFailure, ValueError, KeyError, TypeError, ArithmeticError):
                scope_snapshot=None
            if (scope_snapshot is not None and
                    (scope_snapshot.entity_type_label!='operating'
                     or scope_snapshot.sic_label not in model_registry)):
                row['sector_evidence']=dict(sic=scope_snapshot.sic_label,
                    entity_type=scope_snapshot.entity_type_label,
                    source_url=metadata_for_scope.url,
                    raw_sha256=metadata_for_scope.sha256,
                    retrieved_at=metadata_for_scope.retrieved_at)
                row['blockers']=['specialized_or_unmodeled_sector']
                continue
        value=by_valuation[cik]['valuation']
        if value is None:
            row['blockers']=['valuation_source_evidence_required']
            row['valuation_diagnostics']={k:by_valuation[cik][k] for k in ('status','missing_source_urls','missing_evidence','provider_status','failed_validation_stage','failure_detail','source_observations') if k in by_valuation[cik]}
            continue
        validation_stage='metadata_and_sector'
        try:
            metadata=sources[submissions_url(cik)];snapshot=parse_submissions(metadata,cik)
            row['sector_evidence']=dict(sic=snapshot.sic_label,entity_type=snapshot.entity_type_label,
                source_url=metadata.url,raw_sha256=metadata.sha256,retrieved_at=metadata.retrieved_at)
            if snapshot.entity_type_label!='operating' or snapshot.sic_label not in model_registry:
                row['blockers']=['specialized_or_unmodeled_sector'];continue
            row['model_id']=model_registry[snapshot.sic_label]
            sector_spec = None
            if model_version == SECTOR_ADAPTIVE_MODEL_VERSION:
                sector_spec = (sector_model_overrides or {}).get(row['model_id']) or sector_model_for_sic(snapshot.sic_label)
                if sector_spec is None or sector_spec.model_id != row['model_id']:
                    row['blockers']=['specialized_or_unmodeled_sector'];continue
                row.update(sector_model_version=sector_spec.version,
                           sector_parent_version=sector_spec.parent_version,
                           used_weights=dict(sector_spec.weights))
                for name, weight in sector_spec.weights.items():
                    row['components'][name]['weight'] = weight
            validation_stage='original_share_filing_legal_flags'
            legal=_legal_contraindications(sources[value['disclosed_shares']['original_filing']['url']],cik)
            row['legal_disclosure_review']=legal
            if legal['blocked']:
                row['blockers']=['fund_bdc_or_shell_disclosure_requires_specialized_review'];continue
            facts={f['query']['field']:Fact(**f['fact']) for f in company['fields'] if f['fact']}
            alternates={f:a for f,a in ALTERNATE_DEFINITIONS.items() if model_version==V3_MODEL_VERSION and f not in facts and a in facts}
            src=lambda f:alternates.get(f,f)
            missing=[f for f in REQUIRED if f not in facts and f not in alternates]
            if missing or gate!='no_screen_trigger':
                row.update(status='pending_model_inputs',blockers=['complete_financial_review_required'],missing_fields=missing);continue
            annual=snapshot.latest_annual()
            if annual is None or annual.report_end.isoformat()!=company['period_end']:
                row['blockers']=['latest_annual_period_not_confirmed'];continue
            if not 350<=(date.fromisoformat(company['period_end'])-date.fromisoformat(company['period_start'])).days+1<=380:
                row['blockers']=['full_annual_period_required'];continue
            validation_stage='companyfacts_identity'
            cf=sources[companyfacts_url(cik)];payload=SecCompanyFacts._parse(cf,cik)[1];checks=[]
            for field in REQUIRED:
                validation_stage='financial_confirmation.'+field
                checks.append(confirm_score_field(facts[src(field)], cf, payload, annual=annual,
                    original=sources.get(annual.source_url), as_of=as_of))
                if field in alternates:checks[-1]['alternate_for']=field
            peer=comparative.get(cik)
            if peer is None or peer['symbol']!=symbol or peer['status']!='review_required':
                row['blockers']=['comparable_revenue_required'];continue
            rev=src('revenue')
            growth=next((c for c in peer['calculations'] if c['field']==rev),None)
            if growth is None or growth['value'] is None:
                row['blockers']=['comparable_revenue_required'];continue
            current,prior=(Fact(**f) for f in growth['inputs'])
            if any(getattr(current,k)!=getattr(facts[rev],k) for k in ('issuer_id','period_start','period_end','currency','accounting_definition','value')):
                row['blockers']=['growth_current_period_or_definition_conflict'];continue
            request=FactRequest(cik,rev,prior.period_start,prior.period_end,'USD','currency',SPECS[rev].accounting_definition,as_of)
            validation_stage='prior_revenue_confirmation'
            check_prior=SecCompanyFacts(None)._extract(request,SPECS[rev].tag,cf,payload)
            if check_prior is None or check_prior.value!=prior.value:raise ValueError('prior revenue confirmation mismatch')
            price=value['price'];shares=value['disclosed_shares']
            history=sources.get(history_url(symbol))
            if history is None:row['blockers']=['market_history_required'];continue
            validation_stage='market_history'
            market=parse_history(history,sources[DIRECTORY_URL],cik=cik,symbol=symbol,
                share_date=shares['disclosed_on'],price_market_at=price['market_at'],as_of=as_of,market_ttl=market_ttl)
            row['market_risk']=market
            if market['split_window_status']!='no_split_record_in_returned_window':
                row['blockers']=['split_since_disclosed_count_requires_review'];continue
            if abs(market['latest_daily_close']/price['value']-1)>Decimal('.20'):
                row['blockers']=['quote_history_price_disagreement_requires_review'];continue
            if market['median_63_session_close_times_volume']<Decimal(5000000):
                row['blockers']=['insufficient_observed_trading_liquidity'];continue
            assets,liabilities,ca,cl,ni,oi,ocf,ppe,revenue=(facts[src(f)].value for f in REQUIRED)
            if assets<=0 or cl<=0 or revenue<=0 or ppe<0:
                row['blockers']=['unsupported_ratio_base_or_payment_sign'];continue
            validation_stage='component_calculation'
            with localcontext() as ctx:
                magnitude=max(max(len(f.value.as_tuple().digits),abs(f.value.adjusted())) for f in facts.values())
                if magnitude>1000:raise ValueError('unsupported financial magnitude')
                ctx.prec=max(100,magnitude*2+20)
                leverage=liabilities/assets;liquidity=ca/cl;margin=oi/revenue;cash=ocf-ppe;cash_margin=cash/revenue
                precision=shares['decimals'];rounding=Decimal(0) if precision=='INF' else Decimal(10)**(-int(precision))
                stressed_cap=price['value']*(shares['value']+rounding)*(1+SHARE_UPLIFT)
                stressed_yield=cash/stressed_cap
                criteria = sector_spec.criteria if model_version == SECTOR_ADAPTIVE_MODEL_VERSION else None
                if criteria is None:
                    thresholds=PROFIT_BANDS[row['model_id']]
                    strength=_at_most(leverage,[('.3',10),('.5',7.5),('.7',5),('1',2.5)])+_at_least(liquidity,[('2',10),('1.5',7.5),('1',5),('.75',2.5)])
                    valuation=_at_least(stressed_yield,[('.08',20),('.06',15),('.04',10),('.02',5)])
                    growth_points=_at_least(growth['value'],[('.20',20),('.10',15),('.05',10),('0',5)])
                    profit=_at_least(margin,thresholds)
                    cash_points=_at_least(cash_margin,[('.20',15),('.10',10),('.05',5),('0',2)])
                    vol_penalty=_at_least(market['annualized_sample_volatility'],[('.60',3),('.40',2),('.25',1)])
                    dollar_volume=market['median_63_session_close_times_volume']
                    liquidity_penalty=Decimal(0) if dollar_volume>=50000000 else Decimal(1) if dollar_volume>=10000000 else Decimal(2)
                    income_loss_penalty=Decimal(2) if ni<0 else Decimal(0)
                    risk=max(Decimal(0),Decimal(10)-2*len(company['financial_assessment']['watch_flags'])-income_loss_penalty-vol_penalty-liquidity_penalty)
                    points=dict(financial_strength=strength,valuation=valuation,growth=growth_points,profitability=profit,cash_flow=cash_points,risk=risk)
                    component_weights=SCORE_WEIGHTS
                else:
                    thresholds=criteria['profitability']['operating_margin']
                    strength=_at_most(leverage,criteria['financial_strength']['liabilities_to_assets'])+_at_least(liquidity,criteria['financial_strength']['current_ratio'])
                    valuation=_at_least(stressed_yield,criteria['valuation']['fcf_yield'])
                    growth_points=_at_least(growth['value'],criteria['growth']['revenue_growth'])
                    profit=_at_least(margin,thresholds)
                    cash_points=_at_least(cash_margin,criteria['cash_flow']['fcf_margin'])
                    vol_penalty=_at_least(market['annualized_sample_volatility'],criteria['risk']['volatility_penalty'])
                    dollar_volume=market['median_63_session_close_times_volume']
                    tiers=criteria['risk']['dollar_volume_tiers']
                    liquidity_penalty=next((Decimal(str(penalty)) for minimum,penalty in tiers
                                            if dollar_volume>=Decimal(str(minimum))),Decimal(2))
                    income_loss_penalty=Decimal(str(criteria['risk']['net_loss_penalty'])) if ni<0 else Decimal(0)
                    watch_penalty=Decimal(str(criteria['risk']['watch_flag_penalty']))*len(company['financial_assessment']['watch_flags'])
                    risk=max(Decimal(0),BASELINE_WEIGHTS['risk']-watch_penalty-income_loss_penalty-vol_penalty-liquidity_penalty)
                    points=dict(financial_strength=strength,valuation=valuation,growth=growth_points,profitability=profit,cash_flow=cash_points,risk=risk)
                    component_weights=sector_spec.weights
                    points=rescale_component_points(points,BASELINE_WEIGHTS,component_weights)
                if any(not score.is_finite() or not 0<=score<=component_weights[name] for name,score in points.items()):
                    raise ValueError('component outside its published weight')
                row['components']={name:dict(weight=component_weights[name],score=score) for name,score in points.items()}
                bases=dict(
                    financial_strength=dict(formula='liabilities/assets band + current-assets/current-liabilities band',
                        liabilities_to_assets=leverage,current_ratio=liquidity),
                    valuation=dict(formula='OCF less PP&E payments / stressed indicated capitalization band',value=stressed_yield),
                    growth=dict(formula='exact annual contract revenue / prior comparable annual contract revenue - 1 band',value=growth['value']),
                    profitability=dict(formula='operating income / contract revenue, sector-specific band',value=margin),
                    cash_flow=dict(formula='OCF less PP&E payments / contract revenue band',value=cash_margin),
                    risk=dict(formula='max(0, 10 - 2*watch-count - net-loss penalty - observed-volatility penalty - dollar-volume penalty)',
                        watch_flags=company['financial_assessment']['watch_flags'],net_loss_penalty=income_loss_penalty,
                        volatility_penalty=vol_penalty,liquidity_penalty=liquidity_penalty))
                if criteria is not None:
                    bases['risk'].update(
                        formula='max(0, 10 - watch penalty - loss - volatility - liquidity) * weight / 10',
                        watch_flag_penalty=criteria['risk']['watch_flag_penalty'],
                        watch_penalty=watch_penalty)
                for name,basis in bases.items():row['components'][name]['basis']=basis
                row['total_score']=sum(points.values())
            if alternates:
                row['alternate_definitions']=[dict(required_field=f,used_field=a,required_definition=SPECS[f].accounting_definition,
                    used_definition=SPECS[a].accounting_definition,policy=V3_ALTERNATE_POLICY) for f,a in alternates.items()]
                row['limitations']=row['limitations']+['alternate_definitions_used_not_equivalent_to_required_concepts']
            row.update(status='scored_research_hypothesis',model_scope_eligible=True,
                evidence=dict(financial_confirmations=checks,prior_revenue_confirmation=asdict(check_prior),growth=growth),
                metrics=dict(liabilities_to_assets=leverage,current_ratio=liquidity,operating_margin=margin,
                    ocf_less_ppe_margin=cash_margin,contract_revenue_growth=growth['value']),
                valuation=dict(indication=value,stressed_capitalization=stressed_cap,stressed_ocf_less_ppe_yield=stressed_yield,
                    assumed_share_count_uplift=SHARE_UPLIFT,rounding_allowance_shares=rounding,
                    assumption='25% extra shares plus one reported precision quantum; stress scenario, not a confidence interval'),
                rationale=['all six required components computed from verified inputs','critical financial review checked before totals',
                    'valuation uses explicit dated-share stress assumption','qualitative risk clearance and investment approval remain absent'])
            if model_version in PRELIMINARY_MODEL_VERSIONS:
                row.update(score_type='full',data_coverage_pct=Decimal(100),confidence='high',missing_fields=[],
                    used_weights=dict(SCORE_WEIGHTS),
                    risk_flags=['participation_screen_pending','alcohol_activity_screen_pending'])
                if model_version == PRELIMINARY_MODEL_VERSION:
                    row.update(ranking_eligible=True, decision_eligible=True)
            if model_version==V3_MODEL_VERSION and cyclical_risk.applicable(snapshot.sic_label,cik):
                # This optional risk note never changes an accepted total.
                try:
                    cycle=cyclical_risk.historical_cyclical_risk(payload, annual=annual,
                        capex=facts[src('capital_expenditure')], revenue=facts[rev], operating_income=facts['operating_income'])
                except (ValueError,KeyError,TypeError,ArithmeticError):
                    cycle={'status':'unavailable_historical_comparables','risk_only':True}
                source=cyclical_risk.REVIEWED_NONSTANDARD_SIC.get((cik,snapshot.sic_label))
                if source:cycle['business_classification_source']=source
                row['cyclicality_review']=cycle
                if cycle.get('flagged'):
                    row.setdefault('risk_flags',[]).append(cyclical_risk.FLAG)
                    try:
                        row['score_variants']=cyclical_normalization.build_variants(payload,
                            annual=annual, revenue=facts[rev], operating_income=facts['operating_income'],
                            operating_cash_flow=facts['operating_cash_flow'], capex=facts[src('capital_expenditure')],
                            reported_points=points, profit_bands=thresholds, stressed_capitalization=stressed_cap,
                            source_sha256=cf.sha256, original_body=(
                                sources[annual.source_url].body if annual.source_url in sources else None))
                    except (ValueError,KeyError,TypeError,ArithmeticError):
                        row['score_variants']=cyclical_normalization.missing_variant(
                            row['total_score'],'historical_comparables_not_verified')
            assumption=shares.get('assumption')
            if assumption:
                row.setdefault('risk_flags',[]).append(assumption['label'])
                row['limitations'].append('unlisted_share_classes_use_listed_class_price_proxy')
        except (ProviderFailure,ValueError,KeyError,TypeError,ArithmeticError) as exc:
            row.update(status='evidence_rejected',failed_validation_stage=validation_stage,blockers=['source_period_definition_class_or_market_contract_failed'],
                provider_status=exc.status.value if isinstance(exc,ProviderFailure) else Status.INVALID_DATA.value,
                total_score=None,model_scope_eligible=False,components={k:dict(weight=w,score=None) for k,w in SCORE_WEIGHTS.items()})
    if model_version in PRELIMINARY_MODEL_VERSIONS:
        financial_by_id={c['issuer_id']:c for c in financial['companies']}
        for row in companies:
            if row['score_type']=='full' or row['score_type']=='excluded':continue
            source=financial_by_id[row['issuer_id']]
            peer=comparative.get(row['issuer_id'])
            valuation_row=by_valuation.get(row['issuer_id'])
            price_response=sources_by_proof.get(preliminary_price_key(source,valuation_row))
            partial=preliminary_score(source,peer,valuation_row,price_response,model_version=model_version)
            row.update(partial)
            if partial['score_type']=='preliminary':
                row['status']='preliminary_research_hypothesis' if allows_research_ranking(row) else 'preliminary_list_only'
                row['model_id']=PRELIMINARY_MODEL_IDS[model_version]
                row['model_scope_eligible']=False
                row['investment_approved']=False
                row['limitations']=row['limitations']+['preliminary_score_reweights_only_observed_components',
                    'participation_and_alcohol_activity_screens_not_cleared']
            else:
                if partial['score_status'] == 'insufficient_supported_components':
                    row['status']='unscored_insufficient_supported_components'
                    row['blockers'] = row['blockers'] + ['minimum_two_supported_core_components']
                else:
                    row['status']='unscored_no_observable_core_metrics'
                    row['blockers']=row['blockers'] or ['no_financial_core_component_with_definition_and_period_match']
    ordered=sorted((c for c in companies if ((c.get('score_type')=='full') if model_version in PRELIMINARY_MODEL_VERSIONS
        else c['status']=='scored_research_hypothesis') and c['total_score'] is not None),key=lambda c:(-c['total_score'],c['symbol'],c['issuer_id']))
    ranking=[]
    for i,c in enumerate(ordered,1):
        c['rank']=i;ranking.append(dict(rank=i,symbol=c['symbol'],issuer_id=c['issuer_id'],score=c['total_score'],model_id=c['model_id']))
    market_policy={} if model_version not in BATCH_MODELS else dict(market_evidence_policy=dict(
        mode='dated_batch_research',maximum_response_age_seconds=int(market_ttl.total_seconds()),
        live_price_ttl_seconds=int(PRICE_TTL.total_seconds()),live_price_service=False))
    preliminary_ordered=sorted((c for c in companies if c.get('score_type')=='preliminary' and c['total_score'] is not None and allows_research_ranking(c)),key=lambda c:(-c['total_score'],c['symbol'],c['issuer_id']))
    for i,c in enumerate(preliminary_ordered,1):c['preliminary_rank']=i
    if model_version in PRELIMINARY_MODEL_VERSIONS:
        summary=dict(candidates=len(companies),scored_companies=len(ranking),
            full_score_companies=sum(c.get('score_type')=='full' for c in companies),
            preliminary_score_companies=sum(c.get('score_type')=='preliminary' for c in companies),
            scored_with_full_or_preliminary=sum(c.get('score_type') in ('full','preliminary') for c in companies),
            excluded_companies=sum(c.get('score_type')=='excluded' for c in companies),
            unscored=sum(c.get('score_type')=='unscored' for c in companies),
            critical_review=sum(c['status']=='critical_review_required' for c in companies),
            preliminary_ranking=[dict(rank=i,symbol=c['symbol'],issuer_id=c['issuer_id'],score=c['total_score'],coverage_pct=c['data_coverage_pct'],confidence=c['confidence']) for i,c in enumerate(preliminary_ordered,1)])
        if model_version == PRELIMINARY_MODEL_VERSION:
            summary['single_component_very_low_companies']=sum(c.get('status')=='preliminary_list_only' for c in companies)
    else:
        summary=dict(candidates=len(companies),scored_companies=len(ranking),
            critical_review=sum(c['status']=='critical_review_required' for c in companies),
            unscored=len(companies)-len(ranking))
    return dict(**market_policy,schema_version=1,model_version=model_version,as_of=as_of,score_weights=dict(SCORE_WEIGHTS),
        **({'sector_model_registry_version': REGISTRY_VERSION, 'score_weights_scope': 'baseline',
            'score_weights_by_model': {r['model_id']: r['used_weights'] for r in companies if 'used_weights' in r}}
           if model_version == SECTOR_ADAPTIVE_MODEL_VERSION else {}),
        companies=companies,ranking=ranking,input_provenance=provenance,summary=summary,
        mvp_accepted=False,hundred_active_common_shares_accepted=False,new_network_requests=0,
        limitations=[('limited_SIC_model_coverage' if model_version==MODEL_VERSION else 'provisional_SIC_sector_hypotheses'),
                     'no_strategy_performance_validation','not_investment_or_trade_approval'])


def render_score_markdown(report):
    import html,json
    def cell(value):return html.escape(label(value)).replace('|','&#124;').replace('\n',' ')
    lines=['# ABD Hisse Araştırması — araştırma puanları','',f"Model: {cell(report['model_version'])}; kaynak verilerinin kesim zamanı: {cell(report['as_of'])}",'',
        'Puanlar araştırma varsayımlarıdır; yatırım onayı veya doğrulanmış getiri tahmini değildir. İlk sürümün (MVP) kabulü bekleniyor.','',
        '| Sıra | Sembol | Skor türü | Puan / 100 | Kapsam | Güven | Model |','| ---: | --- | --- | ---: | ---: | --- | --- |']
    if report.get('analysis_mode') == 'archived_source_replay_not_current_analysis':
        lines[2:2]=['Arşiv doğrulaması: kaynaklar özgün kesim zamanında yeniden hesaplandı. Güncel analiz veya bugüne ait yatırım önerisi değildir.', '']
    if report.get('input_provenance'):
        lines[4:4]=['Finansal ve karşılaştırma girdilerinin özgün kaynak tarihleri korunmuştur. Bu raporun üretilmesi 100 şirketin tüm finansal girdilerinin güncellendiği anlamına gelmez.', '']
        for name, source in report['input_provenance']['batches'].items():
            lines[4:4]=[cell(name)+': üretim zamanı '+cell(source['generated_at'])+'; seçili gözlemler '+cell(source['oldest_selected_observation'])+' ile '+cell(source['newest_selected_observation'])+'; SHA-256 '+cell(source['sha256'])+'.', '']
    if report.get('market_evidence_policy'):
        lines[4:4]=['Toplu araştırma puanı: fiyat ve piyasa geçmişi yanıtları en fazla 60 dakika önce alınmış olabilir. Özgün fiyat ve erişim tarihleri korunur; canlı fiyat hizmeti değildir.', '']
    sorted_rows=sorted((c for c in report['companies'] if c.get('total_score') is not None and allows_research_ranking(c)),
                       key=lambda c:(-Decimal(str(c['total_score'])),c['symbol']))
    for i,c in enumerate(sorted_rows,1):
        lines.append('| '+' | '.join(cell(v) for v in (i,c['symbol'],c.get('score_type'),c['total_score'],
            c.get('data_coverage_pct'),c.get('confidence'),c.get('model_id') or c.get('model_version')))+' |')
    list_only=sorted((c for c in report['companies'] if c.get('confidence')=='very_low'),
                     key=lambda c:(c['symbol'],c['issuer_id']))
    if list_only:
        lines.extend(['', '### Tek bileşen · çok düşük güven (sıralama ve karar dışında)', '',
                      '| Sembol | Ön puan | Kapsam % |', '| --- | ---: | ---: |'])
        for c in list_only:
            lines.append('| '+' | '.join(cell(v) for v in (c['symbol'],c['total_score'],c['data_coverage_pct']))+' |')
    lines.extend(['','| Aday | Durum | Puanın hesaplanmama nedenleri |','| --- | --- | --- |'])
    for c in report['companies']:lines.append('| '+' | '.join(cell(v) for v in (c['symbol'],c['status'],'; '.join(c['blockers']+([c['failed_validation_stage']] if c.get('failed_validation_stage') else [])) or 'none for numeric research model'))+' |')
    from .valuation_diagnostics import diagnostic_lines
    for c in report['companies']:
        if c['total_score'] is None:
            details=diagnostic_lines(c.get('valuation_diagnostics'))
            lines.extend(['','## '+cell(c['symbol']),'', 'Skor türü: '+cell(c.get('score_type'))+'.',
                'Eksik alanlar: '+cell(', '.join(c.get('missing_fields',[])) or 'yok')+'.',
                'Risk bayrakları: '+cell(', '.join(c.get('risk_flags',[])) or 'yok')+'.'])
            if details:lines.extend([cell(v) for v in details])
            continue
        lines.extend(['','## '+cell(c['symbol']),'','| Bileşen | Puan | Ağırlık |','| --- | ---: | ---: |'])
        for name,r in c['components'].items():lines.append('| '+' | '.join(cell(v) for v in (name,r['score'],r.get('effective_weight',r['weight'])))+' |')
        if c.get('score_type')=='preliminary':
            if c.get('company_stage') == 'gelirsiz_evre':
                lines.extend(['', 'Gelirsiz evre (`gelirsiz_evre`): Denetlenen yıllık gelir pozitif değil. Büyüme ve nakit akışı marjı bu evrede uygulanamaz; eksik veri olarak sayılmaz.'])
            lines.extend(['','Skor türü: ön puan; veri kapsamı '+cell(c.get('data_coverage_pct'))+'%; güven '+cell(c.get('confidence'))+'.',
                'Eksik alanlar: '+cell(', '.join(c.get('missing_fields',[])) or 'yok')+'.',
                'Risk bayrakları: '+cell(', '.join(c.get('risk_flags',[])) or 'yok')+'.',
                'Yeniden ölçeklenen ağırlıklar: '+cell(json.dumps(c.get('used_weights',{}),ensure_ascii=False,default=str))+'.'])
            continue
        lines.extend(['','Değerlemede bildirilen hisse adedine %25 ve bir raporlama hassasiyet birimi eklenir. Bu bir stres varsayımıdır; gözlenen hisse sayısı veya güven aralığı değildir.',
            'Finansal uygunluk, değerleme puanı ve gözlenen piyasa riski ayrı değerlendirilir. Nitel risk, yönetim ve sermaye değişiklikleri onaylanmamıştır; yatırım onayı verilmemiştir.',''])
        for field,value in c['metrics'].items():lines.append(cell(field)+': '+cell(format(Decimal(str(value)),'.6f'))+'.')
        market=c['market_risk'];valuation=c['valuation']['indication']
        assumption=valuation['disclosed_shares'].get('assumption')
        if assumption:
            lines.append('Risk bayrağı: '+cell(assumption['label'])+
                '. B ve F için A fiyatı yalnızca değerleme vekilidir; oy ve likidite eşit kabul edilmez. [Ana sözleşme]('+assumption['rights_source']+').')
        if c.get('cyclicality_review',{}).get('flagged'):
            lines.append('Risk bayrağı: '+cell(cyclical_risk.FLAG)+'. Bu uyarı puanı değiştirmez.')
            pair=c.get('score_variants',{}); adjusted=pair.get('normalized')
            if adjusted:
                lines.append('Raporlanan puan: '+cell(pair['reported']['score'])+
                    ' · Normalleştirilmiş puan: '+cell(adjusted['score'])+
                    ' · Doğrulanan mali yıl: '+str(len(adjusted['fiscal_periods']))+'.')
            else:
                lines.append('Normalleştirilmiş değerleme yok: '+cell(pair.get('reason','kanıt eksik'))+
                    '. Alım/yatırıma uygunluk etiketi kapalı.')
        lines.extend(['',cell(market['source_url'])+' · SHA-256 '+cell(market['raw_sha256'])+'.',
            cell(c['sector_evidence']['source_url'])+' · SHA-256 '+cell(c['sector_evidence']['raw_sha256'])+'.',
            cell(valuation['disclosed_shares']['original_filing']['url'])+' · SHA-256 '+cell(valuation['disclosed_shares']['original_filing']['raw_sha256'])+'.',
            'Tüm bileşen girdileri, doğrulamalar ve ilk geçerli kaynağa kadar yapılan denemeler JSON kaydında korunmuştur.'])
    return '\n'.join(lines)+'\n'
