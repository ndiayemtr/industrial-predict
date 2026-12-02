"""Synthetic SQL doubles only; never imports data or connects to DEV."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from app.services.p101_recipe_provenance import ThermalRecipeVerifier, RecipeUnavailable
from app.services.p101_analysis import P101AnalysisService, AnalysisUnavailable
from p101_recipe_plan import recipe, render, import_sql, permissions_sql
from p101_dev_sql.test_loader import no_live_database


@pytest.fixture
def source(tmp_path):
    render(tmp_path)
    path = tmp_path/'recipe-manifest.json'
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = recipe()
    rows = [{**{k:v for k,v in r.items() if k!='sha256'}, 'id': i+1}
            for i,r in enumerate(manifest['rows'])]
    session = Mock()
    session.connection.return_value.dialect.name = 'postgresql'
    session.connection.return_value.execute.return_value.one.return_value = ('on','repeatable read')
    chain = dict(company_id=2,site_id=3,equipment_id=4,sensor_type='temperature',unit='°C')
    def execute(sql, args):
        result = Mock()
        result.mappings.return_value.one.return_value = chain
        result.mappings.return_value.all.return_value = deepcopy(rows)
        return result
    session.execute.side_effect = execute
    request = SimpleNamespace(company_id=2,site_id=3,sensor_id=5,target_measurement_id=11,
                              cutoff_utc=datetime(2026,11,11,8,tzinfo=timezone.utc))
    return SimpleNamespace(path=path,digest=digest,rows=rows,chain=chain,session=session,request=request,
                           now=datetime(2026,12,2,tzinfo=timezone.utc))


def verify(source):
    return ThermalRecipeVerifier(source.path,source.digest)(session=source.session,
        equipment_id=4, request=source.request, now=source.now)


def test_pinned_manifest_verifies_every_original_row_and_preserves_synthetic(source):
    result = verify(source)
    assert result.synthetic is True and result.evidence[0].sha256 == source.digest
    assert result.source_id == recipe()['source_id']
    source.session.commit.assert_not_called()
    source.session.add.assert_not_called()


@pytest.mark.parametrize('fault', ['missing','digest','tamper','duplicate_json','synthetic_false','bad_row_hash','cadence'])
def test_absent_invalid_or_indeterminate_manifest_is_refused(source,fault):
    if fault=='missing':source.path=source.path.with_name('absent.json')
    elif fault=='digest':source.digest='0'*64
    elif fault=='tamper':source.path.write_bytes(source.path.read_bytes()+b' ')
    else:
        value=recipe()
        if fault=='synthetic_false':value['synthetic']=False
        elif fault=='bad_row_hash':value['rows'][0]['value']=999
        elif fault=='cadence':value['rows'].reverse()
        data=json.dumps(value)
        if fault=='duplicate_json':data=data.replace('"synthetic": true','"synthetic": true, "synthetic": true')
        source.path.write_text(data,encoding='utf-8')
        source.digest=hashlib.sha256(source.path.read_bytes()).hexdigest()
    with pytest.raises(RecipeUnavailable):verify(source)
    source.session.execute.assert_not_called()


@pytest.mark.parametrize('fault', ['value','quality','sensor','timestamp','missing','extra','duplicate','target',
                                 'company','equipment_chain','unit','future','cutoff','transaction','driver','unavailable'])
def test_scope_content_window_and_connection_faults_are_closed(source,fault):
    if fault in ('value','quality','sensor','timestamp'):
        key={'sensor':'sensor_id'}.get(fault,fault)
        source.rows[0][key]={'value':100,'quality':'bad','sensor':9,'timestamp':'2026-11-01T08:00:01Z'}[fault]
    elif fault=='missing':source.rows.pop(0)
    elif fault=='extra':source.rows.append(dict(source.rows[0],id=12))
    elif fault=='duplicate':source.rows[0]['id']=source.rows[1]['id']
    elif fault=='target':source.request.target_measurement_id=3
    elif fault=='company':source.request.company_id=9
    elif fault=='equipment_chain':source.chain['equipment_id']=9
    elif fault=='unit':source.chain['unit']='F'
    elif fault=='future':source.now=datetime(2026,11,1,tzinfo=timezone.utc)
    elif fault=='cutoff':source.request.cutoff_utc=datetime(2026,11,10,tzinfo=timezone.utc)
    elif fault=='transaction':source.session.connection.return_value.execute.return_value.one.return_value=('off','read committed')
    elif fault=='driver':source.session.connection.return_value.dialect.name='sqlite'
    elif fault=='unavailable':source.session.execute.side_effect=RuntimeError('PRIVATE_DATABASE_ERROR')
    with pytest.raises(RecipeUnavailable) as error:verify(source)
    assert str(error.value)=='P101_RECIPE_PROVENANCE_UNAVAILABLE'
    source.session.commit.assert_not_called()


def test_manifest_is_rechecked_after_startup(source):
    verifier=ThermalRecipeVerifier(source.path,source.digest)
    source.path.write_bytes(b'{}')
    with pytest.raises(RecipeUnavailable):
        verifier(session=source.session,equipment_id=4,request=source.request,now=source.now)


def test_synthetic_opt_in_cannot_be_given_to_arbitrary_callable():
    with pytest.raises(AnalysisUnavailable):
        P101AnalysisService(caller_provider=Mock(),connection_context=Mock(),provenance_verifier=Mock(),allow_synthetic=True)


def test_offline_plan_is_deterministic_bounded_and_defaults_to_rollback(tmp_path):
    first=render(tmp_path); assert first==render(tmp_path)
    combined=(tmp_path/'activation-review.sql').read_text()
    assert combined.count('BEGIN;')==1 and combined.count('ROLLBACK;')==1
    assert combined.rstrip().endswith('ROLLBACK;')
    assert len(recipe()['rows'])==11 and all(r['quality']=='good' for r in recipe()['rows'])
    for sql in (import_sql(),permissions_sql()):
        assert sql.rstrip().endswith('ROLLBACK;') and 'COMMIT;' not in sql
        assert '7697614558579179559' in sql and 'rbac_042_permissions' in sql
        assert 'DELETE FROM' not in sql and 'ALTER TABLE' not in sql and 'GRANT ' not in sql
    assert 'P101_EXISTING_ROW_CONFLICT' in import_sql() and 'UPDATE public.measurements' not in import_sql()
    assert "ARRAY['predictions:read','predictions:analyze']" in permissions_sql()
