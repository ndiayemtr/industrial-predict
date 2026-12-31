"""DEV-DATA-01 narrow guard/journal and same-server temporary PostgreSQL tests."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from uuid import uuid4
import pytest
from sqlalchemy import text, select, func
from sqlalchemy.orm import Session

sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'backend'),str(Path(__file__).resolve().parent)]
import dev_data_01 as command
from dev_data import populate, fingerprint, preserved, owned, VERSION, PROFILES, email, grants
from app.core.orm import Base
from app.core.authorization import Role, _role_permissions
from app.models import Company, Sensor, Measurement, Equipment
from app.models.professional_account import MembershipPermissionRecord


def test_existing_row_changes_and_unresolved_commit_are_never_adopted():
    before={'sensors':{'[1]':'before'}}
    with pytest.raises(ValueError):preserved(before,{'sensors':{'[1]':'changed'}})
    with pytest.raises(ValueError):command.reconcile(dict(phase='pending',baseline=before,owned={'sensors':{'[2]':'new'}}),before)


def test_role_profiles_reuse_existing_ceilings():
    assert len(PROFILES)==4 and len({role for role,_ in PROFILES.values()})==3
    for profile in PROFILES:
        role,permissions=grants(profile)
        assert set(permissions)<={p.value for p in _role_permissions(Role(role))}
    assert grants('sans-acces')==('reader',[])
    assert 'maintenance:write' in grants('technicien')[1]
    assert 'permissions:manage' in grants('admin')[1]


def test_apply_requires_dev_and_explicit_confirmation(monkeypatch):
    monkeypatch.setattr(command.manage,'verify_container',lambda c:None)
    monkeypatch.setattr(command.manage,'verify_volume',lambda c:None)
    monkeypatch.setattr(command.dev_runtime,'status',lambda c:{'ready':True})
    monkeypatch.setattr(command.dev_runtime,'published',lambda:command.APPROVED_BUNDLES[0].copy())
    with pytest.raises(ValueError,match='DEV_DATA_DEV_ONLY'):command.run({'mode':'production'},'apply',confirm=True)
    with pytest.raises(ValueError,match='DEV_DATA_EXPLICIT_CONFIRM_REQUIRED'):command.run({'mode':'local-development'},'apply')


def test_only_exact_approved_daily_bundles_are_accepted():
    for bundle in command.APPROVED_BUNDLES:
        assert command.approved_bundle(bundle.copy())
        for field in ('name', 'sha256', 'index_sha256'):
            assert not command.approved_bundle({**bundle, field: 'different'})
    assert not command.approved_bundle({'name':'main-SFCVEQZI.js'})


@pytest.fixture
def database():
    if os.environ.get('DEV_DATA_POSTGRES_QUALIFY')!='1':pytest.skip('Explicit same-DEV qualification required')
    import manage,auth_mvp
    config=manage.load_config('D:/integration/industrial-predict/development/config.json')
    engine=auth_mvp.engine(config,'admin');schema='devdata_test_'+uuid4().hex
    try:
        with engine.begin() as c:
            auth_mvp.identity(c,config,'admin',revision='rbac_042_permissions')
            c.exec_driver_sql(f'CREATE SCHEMA {schema} AUTHORIZATION ui47_migrator')
            c.exec_driver_sql('SET LOCAL ROLE ui47_migrator')
            Base.metadata.create_all(c.execution_options(schema_translate_map={None:schema}))
            # Same installed historical prediction contract as daily DEV.
            c.exec_driver_sql(f'ALTER TABLE {schema}.prediction_records DROP COLUMN p101_operation_id CASCADE')
            c.exec_driver_sql(f'ALTER TABLE {schema}.r102_maintenance_links ALTER COLUMN creation_payload TYPE jsonb USING creation_payload::jsonb')
            c.exec_driver_sql(f'CREATE TABLE {schema}.sensor_write_grants (membership_id integer PRIMARY KEY REFERENCES {schema}.company_memberships(id),can_create boolean NOT NULL,can_update boolean NOT NULL)')
            # Reproduce the installed permission ceiling, not the older ORM CHECK.
            check=c.exec_driver_sql("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid='public.membership_permissions'::regclass AND conname='ck_membership_permissions_role_cap'").scalar_one()
            assert 'permissions:manage' in check
            c.exec_driver_sql(f'ALTER TABLE {schema}.membership_permissions DROP CONSTRAINT ck_membership_permissions_role_cap')
            c.exec_driver_sql(f'ALTER TABLE {schema}.membership_permissions ADD CONSTRAINT ck_membership_permissions_role_cap {check}')
            for table in ('r102_recommendations','r102_recommendation_tracking','r102_recommendation_events','maintenance_execution','maintenance_execution_events'):
                for name,definition in c.execute(text("SELECT conname,pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid=CAST(:t AS regclass) AND contype='c'"),{'t':'public.'+table}).all():
                    assert name.replace('_','').isalnum()
                    c.exec_driver_sql(f'ALTER TABLE {schema}.{table} DROP CONSTRAINT IF EXISTS "{name}"')
                    c.exec_driver_sql(f'ALTER TABLE {schema}.{table} ADD CONSTRAINT "{name}" {definition}',execution_options={'no_parameters':True})
            sql=(Path(__file__).resolve().parents[2]/'backend/r102_migrations/r102_0004_intervention.sql').read_text(encoding='utf-8')
            function='CREATE FUNCTION public.r102_intervention_link_guard()'+sql.split('CREATE FUNCTION public.r102_intervention_link_guard()',1)[1].split('REVOKE ALL ON FUNCTION public.r102_intervention_link_guard()',1)[0]
            c.exec_driver_sql(function.replace('public.',schema+'.'),execution_options={'no_parameters':True})
            c.exec_driver_sql(f'CREATE TRIGGER link_guard BEFORE INSERT ON {schema}.r102_maintenance_links FOR EACH ROW EXECUTE FUNCTION {schema}.r102_intervention_link_guard()')
        test_engine=engine.execution_options(schema_translate_map={None:schema})
        with Session(test_engine) as db:
            db.add_all([Company(id=1,name='SYNTHETIC A',code='UI47-COMP-A'),Company(id=2,name='SYNTHETIC B',code='UI47-COMP-B')]);db.commit()
        yield test_engine,schema
    finally:
        with engine.begin() as c:c.exec_driver_sql(f'DROP SCHEMA IF EXISTS {schema} CASCADE')
        engine.dispose()


def test_real_population_preserves_baseline_and_reconciles_without_duplicates(database):
    engine,schema=database
    with Session(engine,autoflush=False) as db:
        baseline=fingerprint(db.connection(),schema)
        passwords={email(c,p):'Only-isolated-test-password-01!' for c in (1,2) for p in PROFILES}
        result=populate(db,anchor=datetime(2026,12,29,10,tzinfo=timezone.utc),passwords=passwords)
        db.flush();after=fingerprint(db.connection(),schema);preserved(baseline,after)
        assert result['created']['sensors']==8 and result['created']['measurements']==94
        assert result['created']['r102_recommendations']==4 and result['created']['prediction_records']==6
        assert len(result['accounts'])==8
        assert all(result['quantities'][str(c)]['maintenance']==4 for c in (1,2))
        state=dict(phase='pending',baseline=baseline,owned=owned(baseline,after));db.commit()
    with engine.connect() as c:current=fingerprint(c,schema)
    assert command.reconcile(state,current)['action']=='commit-independently-confirmed'
    assert state['phase']=='complete'
    assert command.reconcile(state,current)['action']=='unchanged'
    with Session(engine) as db:
        equipment=db.scalar(select(Equipment).where(Equipment.code=='DD01-C1-1-EQ'))
        equipment.name='SYNTHETIC manually edited';db.commit()
    with engine.connect() as c:changed=fingerprint(c,schema)
    assert command.reconcile(state,changed)['manually_changed_owned_rows']==1
    preserved(baseline,changed)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Sensor))==8
        assert db.scalar(select(func.count()).select_from(Measurement))==94
