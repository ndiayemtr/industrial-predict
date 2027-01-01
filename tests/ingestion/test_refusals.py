"""Safe projection and additive retention contract, no network required."""
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4
import pytest
from app.services.ingestion_refusals import projection, persist


def test_projection_never_echoes_input_secrets_headers_or_unknown_fields():
    result=projection(dict(token='SECRET',payload={'value':'SECRET'},filename='SECRET',
        missing_columns=['value','SECRET'],field='SECRET',position=2,total_errors=50,
        errors=[dict(code='CSV_NUMBER_FORMAT',field='value',row=3,value='SECRET'),
            dict(code='SECRET',field='value',row=2),
            dict(code='extra_forbidden',location=['events',4,'SECRET'],input='SECRET')]))
    assert 'SECRET' not in str(result)
    assert result['missing_columns']==['value']
    assert result['errors']==[dict(code='CSV_NUMBER_FORMAT',field='value',row=3),dict(code='INGESTION_CONTRACT_INVALID',position=5,field='events')]
    assert result['total_errors']==50
    assert len(projection({'errors':[{'code':'CSV_EMPTY'}]*100})['errors'])==20


def test_retention_configurable_without_delete(monkeypatch):
    rows=[]
    db=SimpleNamespace(add=rows.append,commit=lambda:None)
    monkeypatch.setenv('ING_REFUSAL_RETENTION_DAYS','120')
    persist(db,1,None,'CSV_PREVIEW',422,dict(code='CSV_EMPTY'))
    row=rows[0]
    assert row.retain_until-row.received_at==timedelta(days=120)
    assert row.company_id==1 and row.source_id is None
    monkeypatch.setenv('ING_REFUSAL_RETENTION_DAYS','0')
    with pytest.raises(ValueError):persist(db,1,None,'CSV_PREVIEW',422,dict(code='CSV_EMPTY'))


def test_refusal_migration_is_additive_and_immutable():
    from ingestion_migrate import render
    sql=render('ing_0003_csv_sources:ing_0004_refusals')
    assert 'CREATE TABLE public.ingestion_refusals' in sql
    assert 'BEFORE UPDATE OR DELETE' in sql and 'BEFORE TRUNCATE' in sql
    assert 'ON DELETE RESTRICT' in sql
    assert 'DELETE FROM' not in sql and 'membership_permissions' not in sql


def test_storage_failure_has_fixed_secret_free_warning(caplog):
    from contextlib import contextmanager
    from app.services.ingestion import credential
    from app.services.ingestion_refusals import record_api
    @contextmanager
    def unavailable():
        raise RuntimeError('PRIVATE_SQL_AND_CREDENTIAL')
        yield
    _,token,_=credential()
    assert record_api(SimpleNamespace(transaction=unavailable),token,422,{'code':'CSV_EMPTY'}) is None
    assert 'ING_REFUSAL_RECORD_UNAVAILABLE' in caplog.text
    assert 'PRIVATE' not in caplog.text and token not in caplog.text
