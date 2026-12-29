"""B-MES-03 real NOT NULL/default and omission, disposable same-server schema."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from test_sensor_write_postgres import engines, scope
from test_measurement_temporal_postgres import readings
from app.models import Measurement
from app.schemas.measurement import MeasurementCreate, MeasurementUpdate
from app.services.measurement_service import MeasurementService
from ingestion.test_management_postgres import management, config
from ingestion.test_postgres import isolated
from app.services.ingestion_csv import CsvCommand, CsvIngestionService
import base64


def test_sql_contract_and_service_omission_zero_default(readings):
    x=readings
    with x.owner.begin() as c:
        columns=dict(c.execute(text('SELECT column_name,is_nullable FROM information_schema.columns WHERE table_schema=:schema AND table_name=\'measurements\''),{'schema':x.schema}).all())
        assert all(columns[f]=='NO' for f in ('sensor_id','timestamp','value','quality'))
        c.exec_driver_sql(f"SELECT setval(pg_get_serial_sequence('{x.schema}.measurements','id'),250)")
    with Session(x.owner_test) as db:
        service=MeasurementService(db)
        row=service.create(MeasurementCreate(sensor_id=1,timestamp='2026-12-29T12:00:00.123456Z',value=0))
        assert row.value==0 and row.quality=='good' and row.timestamp.microsecond==123456
        mid=row.id;before=(row.timestamp,row.value,row.quality)
        service.update(row,MeasurementUpdate())
        assert (row.timestamp,row.value,row.quality)==before
        service.update(row,MeasurementUpdate(quality='missing'))
        assert row.value==0 and row.quality=='missing' and row.timestamp==before[0]
        for field in ('sensor_id','timestamp','value','quality'):
            with pytest.raises(IntegrityError):
                with db.begin_nested():
                    db.execute(text(f'UPDATE {x.schema}.measurements SET {field}=NULL WHERE id=:id'),{'id':mid})
        db.rollback()
    response=x.request('GET',f'/api/v1/measurements/{mid}')
    assert response.status_code==200 and response.json()['value']==0 and response.json()['quality']=='missing'
    assert response.json()['timestamp']=='2026-12-29T12:00:00.123456Z'
    for method,path in [('POST','/api/v1/measurements'),('PATCH',f'/api/v1/measurements/{mid}')]:
        response=x.request(method,path,json={'value':None})
        assert response.status_code==403 and response.json()=={'detail':'READ_ONLY_WORKSPACE'}


def test_csv_empty_refused_then_real_zero_missing_quality_persisted(management):
    m=management
    source=m.service.write(m.reference,1,'create',command=config())['source']
    service=CsvIngestionService(m.service,engine=m.x.service)
    def command(value):
        raw=f'sensor_ref,observed_at,value,unit,quality,event_id\ntemp,2026-12-22T09:39:00.123456Z,{value},°C,missing,BMES03-ZERO\n'
        return CsvCommand(source_id=source['id'],profile='csv-v1-comma-dot',filename='BMES03.csv',content_base64=base64.b64encode(raw.encode()).decode())
    with m.x.operator() as db:before=db.execute(text('SELECT count(*) FROM measurements')).scalar_one()
    for value in ('','null'):
        refused=service.execute(m.reference,1,command(value))
        assert not refused['can_confirm'] and refused['confirmation'] is None
        assert refused['errors'][0]['field']=='value'
    with m.x.operator() as db:assert db.execute(text('SELECT count(*) FROM measurements')).scalar_one()==before
    cmd=command('0');preview=service.execute(m.reference,1,cmd)
    assert preview['can_confirm'] and preview['preview'][0]['value']==0
    accepted=service.execute(m.reference,1,cmd.model_copy(update={'confirmation':preview['confirmation'],'confirmed':True}),confirm=True)
    assert accepted['receipt']['counts']['inserted']==1
    mid=accepted['receipt']['lines'][0]['measurement_id']
    from app.api.routes.professional_business import read_business
    with m.x.operator() as db:
        read=read_business(db,'measurements',1,{},mid)
        assert read['value']==0 and read['quality']=='missing'
        assert read['timestamp']=='2026-12-22T09:39:00.123456Z'
