"""B-MES-04 bounded transaction failures; no public writes."""
from contextlib import nullcontext
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, Mock
import pytest
from sqlalchemy.exc import IntegrityError, OperationalError, DataError
from app.models import Measurement
from app.schemas.measurement import MeasurementCreate
from app.services.measurement_service import MeasurementService
from app.services.measurement_errors import MeasurementWriteError, integrity_failure
from test_measurement_temporal_reads import records

BASE=dict(sensor_id=1,timestamp='2026-12-29T12:00:00.123456Z',value=0)


def sql_error(state,kind=IntegrityError):
    original=Exception('PRIVATE SQL SECRET VALUE')
    original.sqlstate=state;original.diag=NS(table_name='measurements',constraint_name='PRIVATE')
    return kind('PRIVATE SQL',{'value':'PRIVATE'},original)


def context():
    db=MagicMock();db.no_autoflush=nullcontext();db.expire_on_commit=True
    service=MeasurementService(db);repo=Mock();service.repository=repo
    def create(row):row.id=1;return row
    repo.create.side_effect=create
    return service,db,repo


@pytest.mark.parametrize('state,kind,code,status',[
    ('23503',IntegrityError,'MEASUREMENT_SENSOR_UNAVAILABLE',409),
    ('23505',IntegrityError,'MEASUREMENT_UNIQUENESS_CONFLICT',409),
    ('23502',IntegrityError,'MEASUREMENT_CONSTRAINT_CONFLICT',409),
    ('23514',IntegrityError,'MEASUREMENT_CONSTRAINT_CONFLICT',409),
    ('22001',DataError,'MEASUREMENT_CONSTRAINT_CONFLICT',409),
    ('22003',DataError,'MEASUREMENT_CONSTRAINT_CONFLICT',409),
    ('40001',OperationalError,'MEASUREMENT_CONCURRENT_WRITE',409),
    ('40P01',OperationalError,'MEASUREMENT_CONCURRENT_WRITE',409),
    ('55P03',OperationalError,'MEASUREMENT_CONCURRENT_WRITE',409),
    ('08006',OperationalError,'MEASUREMENT_STORAGE_UNAVAILABLE',503),
])
def test_failure_rolls_back_once_and_never_echoes_sql(state,kind,code,status):
    service,db,repo=context();repo.create.side_effect=sql_error(state,kind)
    with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
    assert caught.value.code==code and caught.value.status==status
    assert 'PRIVATE' not in str(caught.value.detail())
    db.rollback.assert_called_once();db.commit.assert_not_called()


def test_success_has_one_commit_loaded_response_and_restored_session_setting():
    service,db,repo=context();row=service.create(MeasurementCreate(**BASE))
    assert row.id==1 and row.value==0
    db.commit.assert_called_once();db.refresh.assert_not_called();db.rollback.assert_not_called()
    assert db.expire_on_commit is True


@pytest.mark.parametrize('error',[sql_error('08006',OperationalError),RuntimeError('PRIVATE')])
def test_uncertain_commit_never_retries_or_reports_success(error):
    service,db,repo=context();db.commit.side_effect=error
    with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
    assert caught.value.code=='MEASUREMENT_WRITE_UNCONFIRMED' and caught.value.status==503
    db.commit.assert_called_once();db.rollback.assert_called_once();assert db.expire_on_commit is True


def test_rollback_failure_invalidates_and_suppresses_original_and_cleanup_errors():
    service,db,repo=context();repo.create.side_effect=sql_error('23503')
    db.rollback.side_effect=RuntimeError('PRIVATE cleanup');db.invalidate.side_effect=RuntimeError('PRIVATE invalidate')
    with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
    assert caught.value.code=='MEASUREMENT_WRITE_UNCONFIRMED'
    assert 'PRIVATE' not in str(caught.value.detail());db.invalidate.assert_called_once()


def test_missing_chain_is_explicit_and_never_flushes():
    service,db,repo=context();repo.lock_sensor_chain.return_value=None
    with pytest.raises(MeasurementWriteError) as caught:service.create(MeasurementCreate(**BASE))
    assert caught.value.code=='MEASUREMENT_SENSOR_UNAVAILABLE';repo.create.assert_not_called()
    db.rollback.assert_called_once()


def test_http_uses_safe_structured_business_error(records,monkeypatch):
    _,client=records
    def fail(*args):raise integrity_failure(sql_error('23503'))
    monkeypatch.setattr(MeasurementService,'create',fail)
    response=client.post('/api/v1/measurements',json=BASE)
    assert response.status_code==409 and response.json()['detail']['code']=='MEASUREMENT_SENSOR_UNAVAILABLE'
    assert 'PRIVATE' not in response.text
