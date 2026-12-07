"""Pure evaluator + PostgreSQL statement doubles; no new DB/environment."""
from copy import deepcopy
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import datetime, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql.dml import Insert

from app.core.authorization import VerifiedIdentity, AccountState, CompanyMembership, MembershipState, Role
from app.core.caller_session import CallerForbidden
from app.b2b_runtime import B2BRouteRuntime
from app.p101_dev.contracts import AssetIdentity, Measurement, EvaluationInput, DeclaredProvenance, EvidenceReference
from app.p101_dev.evaluation import evaluate
from app.services.r102_recommendation import recommend
from app.services.r102_history import R102HistoryService, RecordConflict, WRITE
from app.schemas.p101_analysis import ComputedAnalysis, AbstainedAnalysis, AnalysisRequest
from app.schemas.r102_record import RecordRequest
from p101_recipe_plan import recipe


@pytest.fixture
def case():
    manifest=recipe(); asset=AssetIdentity(**manifest['scope'])
    rows=tuple(Measurement(i+19,asset,r['timestamp'],r['value'],r['quality'],'°C') for i,r in enumerate(manifest['rows']))
    provenance=DeclaredProvenance(manifest['source_id'],manifest['schema'],True,(EvidenceReference('source_manifest','recipe','a'*64),))
    domain=evaluate(EvaluationInput(asset,'temperature',rows[-1],rows[:-1],rows[-1].timestamp,'2026-12-02T00:00:00Z',provenance))
    outcome=ComputedAnalysis(equipment_id=4,target_measurement_id=29,provenance_source=provenance.source_id,
        synthetic=True,score=1,is_alert=True,reference_ids=list(domain.reference_ids),statistics=asdict(domain.statistics),recommendation=recommend(domain,provenance))
    request=RecordRequest(analysis=AnalysisRequest(company_id=2,site_id=3,sensor_id=5,target_measurement_id=29,
        cutoff_utc='2026-11-11T08:00:00Z'), expected_business_sha256=outcome.recommendation.evidence['business_sha256'])
    now=datetime(2026,12,2,tzinfo=timezone.utc)
    identity=VerifiedIdentity(17,'https://issuer.example','test',AccountState.ACTIVE)
    state=NS(permissions=frozenset(WRITE),company=2,stored=None,outcome=outcome,domain=domain,statements=[])
    def caller():
        return NS(identity=identity,memberships=(CompanyMembership(17,state.company,MembershipState.ACTIVE,Role.COMPANY_ADMIN,state.permissions),))
    db=Mock()
    def row(r): return dict(id=r.measurement_id,sensor_id=5,timestamp=datetime.fromisoformat(r.timestamp),value=r.value,quality=r.quality)
    state.target=[row(rows[-1])];state.refs=[row(r) for r in rows[:-1]]
    def execute(statement,*args):
        sql=str(statement.compile(dialect=postgresql.dialect()));state.statements.append(sql)
        result=Mock()
        if isinstance(statement,Insert):
            assert 'ON CONFLICT ON CONSTRAINT uq_r102_business DO NOTHING' in sql
            created=state.stored is None
            if created: state.stored=NS(id=1,**statement.compile().params)
            result.scalar_one_or_none.return_value=1 if created else None
        elif 'identity_user_id' in sql:
            result.mappings.return_value.all.return_value=[]
        elif 'JOIN public.equipments' in sql:
            result.mappings.return_value.all.return_value=[dict(company_id=2,site_company_id=2,site_id=3,equipment_site_id=3,
                equipment_id=4,sensor_equipment_id=4,sensor_id=5,sensor_type='temperature',unit='°C')]
        elif 'FROM public.measurements' in sql:
            result.mappings.return_value.all.return_value=state.refs if 'measurements.id !=' in sql else state.target
        else: result.scalar_one_or_none.return_value=5
        return result
    db.execute.side_effect=execute
    def scalar(statement):
        sql=str(statement.compile(dialect=postgresql.dialect()))
        params=statement.compile().params
        assert params['company_id_1']==2 and params['equipment_id_1']==4
        if 'count(' in sql:return int(state.stored is not None)
        return state.stored if params.get('id_1',1)==1 else None
    db.scalar.side_effect=scalar
    db.scalars.return_value.all.side_effect=lambda:[state.stored] if state.stored else []
    @contextmanager
    def authorized(*,company_id=None,equipment_id,permissions,**kwargs):
        if equipment_id!=4 or not B2BRouteRuntime._allowed(caller(),2,permissions):raise CallerForbidden()
        yield db,NS(id=4,company_id=2,site_id=3)
    runtime=NS(current_caller=lambda **kw:caller(),_caller=lambda *args:caller(),_allowed=B2BRouteRuntime._allowed,
        authorized_equipment=authorized,clock=lambda:now,
        analysis=NS(analyze_with_evidence=Mock(side_effect=lambda **kw:(state.outcome,state.domain))))
    service=R102HistoryService(runtime)
    return NS(state=state,db=db,runtime=runtime,service=service,request=request,outcome=outcome,domain=domain)


def record(case):return case.service.record(reference='server-test',equipment_id=4,company_id=2,request=case.request)


def test_author_display_is_current_scoped_metadata_not_a_snapshot_write(case,monkeypatch):
    from app.services import r102_history
    labels=Mock(return_value={17:'author@example.test'})
    monkeypatch.setattr(r102_history,'member_labels',labels)
    result=record(case)
    assert result.record.author_label=='author@example.test'
    assert not hasattr(case.state.stored,'author_label')
    snapshot=deepcopy(case.state.stored.snapshot)
    labels.reset_mock()
    page=case.service.read(reference='server-test',equipment_id=4,company_id=2)
    assert page['items'][0].author_label=='author@example.test'
    labels.assert_called_once_with(case.db,2,{17})
    assert case.state.stored.snapshot==snapshot


def test_record_snapshot_and_duplicate_keep_first_author_and_date(case):
    first=record(case); second=record(case)
    assert first.created and not second.created and first.record==second.record
    assert first.record.synthetic and first.record.author_user_id==17
    assert first.record.snapshot.recommendation.priority is None
    assert first.record.snapshot.recommendation.provenance['code_revision'] is None
    assert len(first.record.snapshot.recommendation.actions)==3
    witness=first.record.snapshot.recommendation.evidence['p101_details']
    assert witness==case.domain.details and witness['target']['value']==65
    assert len(witness['reference']['observations'])==10
    assert any('r102_lock_sources' in s for s in case.state.statements)
    assert case.db.commit.call_count==2


@pytest.mark.parametrize('fault',['no_alert','unavailable','stale'])
def test_ineligible_or_stale_never_insert(case,fault):
    if fault=='no_alert':case.state.outcome=case.outcome.model_copy(update={'recommendation':case.outcome.recommendation.model_copy(update={'status':'NO_ANOMALY'})})
    elif fault=='unavailable':case.state.outcome=AbstainedAnalysis(equipment_id=4,target_measurement_id=29,provenance_source='test',synthetic=True,reason='INSUFFICIENT_HISTORY',reference_count=2)
    else:case.request=case.request.model_copy(update={'expected_business_sha256':'f'*64})
    with pytest.raises(RecordConflict):record(case)
    case.db.commit.assert_not_called();assert case.state.stored is None


@pytest.mark.parametrize('fault',['value','quality','missing','phantom'])
def test_sources_modified_between_recalculation_and_record_are_rejected(case,fault):
    if fault=='value':case.state.target[0]['value']=66
    elif fault=='quality':case.state.refs[0]['quality']='bad'
    elif fault=='missing':case.state.refs.pop()
    else:case.state.refs.append(dict(case.state.refs[-1],id=99))
    with pytest.raises(RecordConflict):record(case)
    case.db.commit.assert_not_called();assert case.state.stored is None


@pytest.mark.parametrize('permission',WRITE)
def test_each_explicit_permission_is_required_before_analysis(case,permission):
    case.state.permissions=case.state.permissions-{permission}
    with pytest.raises(CallerForbidden):record(case)
    case.runtime.analysis.analyze_with_evidence.assert_not_called();case.db.execute.assert_not_called()


def test_foreign_company_and_equipment_are_refused(case):
    case.state.company=999
    with pytest.raises(CallerForbidden):record(case)
    case.runtime.analysis.analyze_with_evidence.assert_not_called()
    case.state.company=2
    with pytest.raises(CallerForbidden):case.service.read(reference='test',equipment_id=999,company_id=2)
    with pytest.raises(CallerForbidden):case.service.read(reference='test',equipment_id=4,company_id=999)


def test_pagination_detail_and_missing_record(case):
    record(case)
    page=case.service.read(reference='test',equipment_id=4,company_id=2,page=1,page_size=20)
    assert page['total']==1 and page['pages']==1 and page['items'][0].id==1
    assert case.service.read(reference='test',equipment_id=4,company_id=2,record_id=1)==page['items'][0]
    with pytest.raises(LookupError):case.service.read(reference='test',equipment_id=4,company_id=2,record_id=99)


def test_fingerprint_tracks_sources_but_not_observation_clock(case):
    original=case.outcome.recommendation.evidence['business_sha256']
    changed_clock=replace(case.domain,input_sha256='c'*64,details_sha256='d'*64)
    assert recommend(changed_clock,changed_clock.provenance).evidence['business_sha256']==original
    changed_row=replace(case.domain,references=(replace(case.domain.references[0],value=39),)+case.domain.references[1:])
    assert recommend(changed_row,changed_row.provenance).evidence['business_sha256']!=original


def test_unknown_request_fields_and_client_recommendation_are_rejected(case):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):RecordRequest.model_validate(case.request.model_dump()|{'recommendation':{}})


def test_uncertain_commit_never_returns_a_success_and_retry_is_idempotent(case):
    case.db.commit.side_effect=RuntimeError('connection lost during commit')
    with pytest.raises(RuntimeError):record(case)
    case.db.commit.side_effect=None
    assert record(case).created is False  # Simulate a first commit that reached PostgreSQL.


def test_migration_offline_contract():
    from r102_migrate import render
    sql=render()
    assert 'uq_r102_business UNIQUE' in sql and 'BEFORE UPDATE OR DELETE' in sql
    assert 'ON DELETE RESTRICT' in sql and 'r102_alembic_version' in sql
    assert 'GRANT SELECT, INSERT' in sql and 'SECURITY DEFINER SET search_path=pg_catalog' in sql
    assert 'ALTER TABLE public.measurements' not in sql and 'UPDATE public.alembic_version' not in sql
