"""Real ORM on isolated SQLite with exactly the legacy public prediction columns."""
from datetime import datetime, timezone
import pytest
from sqlalchemy import Column, MetaData, Table, create_engine, event
from sqlalchemy.orm import Session
from app.models.company import Company
from app.models.site import Site
from app.models.equipment import Equipment
from app.models.prediction_record import PredictionRecord
from app.schemas.prediction_record import PredictionRecordRead
from app.schemas.pagination import Page
from app.services.prediction_service import PredictionService


@pytest.fixture(params=[False,True],ids=['legacy-public-schema','optional-p101-column'])
def legacy_engine(request):
    engine=create_engine('sqlite:///:memory:')
    meta=MetaData()
    for model in (Company,Site,Equipment):model.__table__.to_metadata(meta)
    public=Table('prediction_records',meta,*[
        Column(c.name,c.type,primary_key=c.primary_key,nullable=c.nullable)
        for c in PredictionRecord.__table__.columns if c.name in PredictionRecordRead.model_fields])
    if request.param:
        public.append_column(Column('p101_operation_id',PredictionRecord.__table__.c.p101_operation_id.type,nullable=True))
    meta.create_all(engine)
    stamp=datetime(2026,11,1,8,tzinfo=timezone.utc)
    with engine.begin() as c:
        c.execute(meta.tables['companies'].insert(),dict(id=2,name='Synthetic',code='SYN'))
        c.execute(meta.tables['sites'].insert(),dict(id=3,name='Synthetic',code='SYN',company_id=2))
        c.execute(meta.tables['equipments'].insert(),[
            dict(id=i,name='Synthetic',code=str(i),site_id=3,equipment_type='pump',status='operational',criticality='high') for i in (4,8)])
        c.execute(public.insert(),[dict(id=i,equipment_id=e,sensor_id=None,measurement_id=None,
            prediction_type='anomaly',score=1,level=None,is_alert=True,model_name='historical-test',model_version=None,
            horizon_hours=None,details={'test':True},predicted_at=stamp,created_at=stamp) for i,e in ((1,4),(2,4),(3,8))])
    yield engine
    engine.dispose()


@pytest.mark.parametrize('page,filters,expected,total',[
    (1,{},[2],2),(2,{},[1],2),(3,{},[],2),
    (1,{'prediction_type':'failure_risk'},[],0),
    (1,{'start_time':datetime(2026,11,2,tzinfo=timezone.utc)},[],0),
])
def test_legacy_history_reads_only_public_columns_and_detaches_safely(legacy_engine,page,filters,expected,total):
    queries=[]
    def record(conn,cursor,statement,*args):
        assert statement.lstrip().upper().startswith('SELECT')
        queries.append(statement)
    event.listen(legacy_engine,'before_cursor_execute',record)
    with Session(legacy_engine,autoflush=False) as db:
        event.listen(db,'before_commit',lambda _:pytest.fail('History must not commit'))
        result=PredictionService(db).get_paginated(equipment_id=4,page=page,page_size=1,is_alert=True,
            read_columns=tuple(PredictionRecordRead.model_fields),**filters)
        response=Page[PredictionRecordRead].model_validate(result,from_attributes=True)
    assert [item['id'] for item in response.model_dump(mode='json')['items']]==expected
    assert response.total==total and response.pages==total
    assert all('p101_operation_id' not in sql for sql in queries)
