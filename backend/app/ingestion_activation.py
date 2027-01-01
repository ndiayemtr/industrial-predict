"""Explicit ING-01.2 storage qualification; never runs DDL or grants."""
from sqlalchemy import inspect, text
from app.models.ingestion import IngestionSource, IngestionBatch, IngestionLine

REVISION = 'ing_0001_admission'
TABLES = (IngestionSource.__table__, IngestionBatch.__table__, IngestionLine.__table__)


def qualify(connection):
    def require(value):
        if not value:
            raise ValueError('INGESTION_STORAGE_UNQUALIFIED')
    require(connection.dialect.name == 'postgresql')
    require(connection.exec_driver_sql('SELECT version_num FROM public.ingestion_alembic_version').scalar_one() in (REVISION,'ing_0002_management','ing_0003_csv_sources','ing_0004_refusals'))
    inspector = inspect(connection)
    for table in TABLES:
        columns = inspector.get_columns(table.name, schema='public')
        require([(x['name'], x['nullable']) for x in columns] == [(c.name, c.nullable) for c in table.columns])
        require([str(x['type'].compile(dialect=connection.dialect)) for x in columns] ==
            [str(c.type.compile(dialect=connection.dialect)) for c in table.columns])
        require(inspector.get_pk_constraint(table.name, schema='public')['constrained_columns'] == ['id'])
        require(len(inspector.get_foreign_keys(table.name, schema='public')) == len(table.foreign_key_constraints))
        from sqlalchemy import UniqueConstraint, CheckConstraint
        actual_unique = {tuple(x['column_names']) for x in inspector.get_unique_constraints(table.name, schema='public')}
        require(actual_unique == {tuple(c.name for c in x.columns) for x in table.constraints if isinstance(x, UniqueConstraint)})
        actual_checks = {x['name'] for x in inspector.get_check_constraints(table.name, schema='public')}
        require(actual_checks == {x.name for x in table.constraints if isinstance(x, CheckConstraint)})
        indexes = {x['name']: x for x in inspector.get_indexes(table.name, schema='public') if not x.get('duplicates_constraint')}
        require(set(indexes) == {x.name for x in table.indexes})
        for index in table.indexes:
            actual = indexes[index.name]
            require(actual['column_names'] == [c.name for c in index.columns] and bool(actual['unique']) is bool(index.unique))
            if index.unique:
                require(actual.get('dialect_options', {}).get('postgresql_where') in ('is_original', '(is_original)'))
        require(connection.execute(text('''SELECT bool_and(convalidated) FROM pg_catalog.pg_constraint
            WHERE conrelid=to_regclass(:name) AND contype IN ('c','f')'''), {'name': 'public.'+table.name}).scalar_one() is True)
        require(connection.execute(text('''SELECT tableowner='ui47_migrator' FROM pg_catalog.pg_tables
            WHERE schemaname='public' AND tablename=:table'''), {'table':table.name}).scalar_one() is True)
        for privilege in ('SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE', 'REFERENCES', 'TRIGGER'):
            wanted = privilege == 'SELECT' or privilege == 'INSERT' and table.name != 'ingestion_sources'
            require(connection.execute(text('SELECT has_table_privilege(\'ui47_app\',:name,:privilege)'),
                dict(name='public.'+table.name, privilege=privilege)).scalar_one() is wanted)
        # Only the source id may have the no-op UPDATE privilege required for row locks.
        for column in table.columns:
            wanted = table.name == 'ingestion_sources' and column.name == 'id'
            require(connection.execute(text("SELECT has_column_privilege('ui47_app',:name,:column,'UPDATE')"),
                dict(name='public.'+table.name,column=column.name)).scalar_one() is wanted)
        require(connection.execute(text('''SELECT NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class c,
            LATERAL aclexplode(COALESCE(c.relacl,acldefault('r',c.relowner))) x
            WHERE c.oid=to_regclass(:name) AND (x.grantee=0 OR x.grantee='ui47_app'::regrole AND x.is_grantable))'''),
            dict(name='public.'+table.name)).scalar_one() is True)
    for table, names in (
        ('ingestion_sources', ('ing012_source_update', 'ing012_source_truncate')),
        ('ingestion_batches', ('ing012_batch_immutable', 'ing012_batch_truncate')),
        ('ingestion_lines', ('ing012_line_immutable', 'ing012_line_truncate', 'ing012_line_scope')),
    ):
        actual = dict(connection.execute(text('''SELECT tgname,tgenabled FROM pg_catalog.pg_trigger
            WHERE tgrelid=to_regclass(:name) AND NOT tgisinternal'''), dict(name='public.'+table)).all())
        require(actual == {name:'O' for name in names})
    require(connection.execute(text("""SELECT tgenabled='O' AND tgfoid='public.ing012_measurement_guard()'::regprocedure
        FROM pg_catalog.pg_trigger WHERE tgrelid='public.measurements'::regclass AND tgname='ing012_measurement_guard'""")).scalar_one() is True)

    if connection.exec_driver_sql('SELECT version_num FROM public.ingestion_alembic_version').scalar_one() == 'ing_0004_refusals':
        qualify_refusals(connection)


def qualify_management(connection):
    from pathlib import Path
    def require(value):
        if not value:raise ValueError('INGESTION_MANAGEMENT_UNQUALIFIED')
    qualify(connection)
    require(connection.exec_driver_sql('SELECT version_num FROM public.ingestion_alembic_version').scalar_one() in ('ing_0003_csv_sources','ing_0004_refusals'))
    signature='public.ing012_manage_source_v1(text,integer,text,text,integer,jsonb,text)'
    row=connection.execute(text('''SELECT prosrc,prosecdef,proconfig,proowner::regrole::text
        FROM pg_catalog.pg_proc WHERE oid=to_regprocedure(:name)'''),dict(name=signature)).one()
    sql=(Path(__file__).resolve().parents[1]/'ingestion_migrations/management_writer_csv.sql').read_text(encoding='utf-8')
    require(row[0]==sql.split('$ingmanage$')[1] and row[1] is True and row[2]==['search_path=pg_catalog, pg_temp'] and row[3]=='ui47_migrator')
    require(connection.execute(text("SELECT has_function_privilege('ui47_app',:name,'EXECUTE')"),dict(name=signature)).scalar_one() is True)
    require(connection.execute(text('''SELECT NOT EXISTS(SELECT 1 FROM pg_catalog.pg_proc p,
        LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
        WHERE p.oid=to_regprocedure(:name) AND (x.grantee=0 OR x.grantee='ui47_app'::regrole AND x.is_grantable))'''),dict(name=signature)).scalar_one() is True)


def qualify_refusals(connection):
    from app.services.ingestion_refusals import retention_days
    retention_days()
    from app.models.ingestion import IngestionRefusal
    inspector=inspect(connection)
    actual=inspector.get_columns('ingestion_refusals',schema='public')
    expected=IngestionRefusal.__table__.columns
    if [(x['name'],x['nullable'],str(x['type'].compile(dialect=connection.dialect))) for x in actual] != [(c.name,c.nullable,str(c.type.compile(dialect=connection.dialect))) for c in expected]:
        raise ValueError('ING_REFUSAL_STORAGE_UNQUALIFIED')
    for privilege in ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'):
        if connection.execute(text("SELECT has_table_privilege('ui47_app','public.ingestion_refusals',:p)"),dict(p=privilege)).scalar_one() is not (privilege in ('SELECT','INSERT')):
            raise ValueError('ING_REFUSAL_ACL_UNQUALIFIED')
    triggers=dict(connection.exec_driver_sql("SELECT tgname,tgenabled FROM pg_trigger WHERE tgrelid='public.ingestion_refusals'::regclass AND NOT tgisinternal").all())
    if triggers!={'ing_refusal_immutable':'O','ing_refusal_truncate':'O'}:
        raise ValueError('ING_REFUSAL_IMMUTABILITY_UNQUALIFIED')

    table=IngestionRefusal.__table__
    if inspector.get_pk_constraint(table.name,schema='public')['constrained_columns'] != ['id']:
        raise ValueError('ING_REFUSAL_KEYS_UNQUALIFIED')
    actual_fks={(tuple(x['constrained_columns']),x['referred_table'],tuple(x['referred_columns']),x['options'].get('ondelete')) for x in inspector.get_foreign_keys(table.name,schema='public')}
    expected_fks={(tuple(c.parent.name for c in fk.elements),fk.elements[0].column.table.name,tuple(c.column.name for c in fk.elements),'RESTRICT') for fk in table.foreign_key_constraints}
    if actual_fks!=expected_fks: raise ValueError('ING_REFUSAL_SCOPE_UNQUALIFIED')
    from sqlalchemy import CheckConstraint
    if {x['name'] for x in inspector.get_check_constraints(table.name,schema='public')}!={x.name for x in table.constraints if isinstance(x,CheckConstraint)}:
        raise ValueError('ING_REFUSAL_CHECKS_UNQUALIFIED')
    if {x['name']:tuple(x['column_names']) for x in inspector.get_indexes(table.name,schema='public')}!={x.name:tuple(c.name for c in x.columns) for x in table.indexes}:
        raise ValueError('ING_REFUSAL_INDEXES_UNQUALIFIED')
    if connection.exec_driver_sql("SELECT tableowner='ui47_migrator' FROM pg_tables WHERE schemaname='public' AND tablename='ingestion_refusals'").scalar_one() is not True:
        raise ValueError('ING_REFUSAL_OWNER_UNQUALIFIED')
    if connection.exec_driver_sql("""SELECT NOT EXISTS(SELECT 1 FROM pg_class c,
        LATERAL aclexplode(COALESCE(c.relacl,acldefault('r',c.relowner))) x
        WHERE c.oid='public.ingestion_refusals'::regclass AND (x.grantee=0 OR x.grantee='ui47_app'::regrole AND x.is_grantable))""").scalar_one() is not True:
        raise ValueError('ING_REFUSAL_PUBLIC_ACL_UNQUALIFIED')
    if connection.exec_driver_sql("SELECT bool_and(convalidated) FROM pg_constraint WHERE conrelid='public.ingestion_refusals'::regclass AND contype IN ('c','f')").scalar_one() is not True:
        raise ValueError('ING_REFUSAL_CONSTRAINTS_UNQUALIFIED')
