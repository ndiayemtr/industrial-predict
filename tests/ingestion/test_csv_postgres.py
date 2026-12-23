import base64
from datetime import datetime,timezone
from uuid import uuid4
import pytest
from sqlalchemy import text,event
from fastapi.testclient import TestClient
from app.services.ingestion import IngestionError
from app.services.ingestion_csv import CsvCommand,CsvIngestionService
from app.core.caller_session import CallerForbidden
from ingestion.test_management_postgres import management,config
from ingestion.test_postgres import isolated

def setup(m,minute):
    source=m.service.write(m.reference,1,'create',command=config())['source']
    content=f'sensor_ref,observed_at,value,unit,quality\ntemp,2026-12-22T09:{minute:02d}:00Z,42.125,°C,suspect\n'
    cmd=CsvCommand(source_id=source['id'],profile='csv-v1-comma-dot',filename='synthetic.csv',content_base64=base64.b64encode(content.encode()).decode())
    service=CsvIngestionService(m.service,engine=m.x.service)
    return service,cmd

def confirmed(service,m,cmd):
    p=service.execute(m.reference,1,cmd)
    assert p['can_confirm'],p
    return cmd.model_copy(update={'confirmed':True,'confirmation':p['confirmation']})

def test_preview_no_writes_admit_replay_and_original_provenance(management):
    m=management;s,c=setup(m,1);statements=[]
    def record(*args):statements.append(args[2].lstrip().upper())
    event.listen(m.x.app_engine,'before_cursor_execute',record)
    try:approved=confirmed(s,m,c)
    finally:event.remove(m.x.app_engine,'before_cursor_execute',record)
    assert not any(x.startswith(('INSERT','UPDATE','DELETE')) for x in statements)
    result=s.execute(m.reference,1,approved,confirm=True);r=result['receipt']
    assert r['counts']==dict(total=1,inserted=1,repeated=0,rejected=0)
    assert r['provenance']['channel']=='CSV' and r['provenance']['actor']['user_id']==1
    repeated=s.execute(m.reference,1,approved,confirm=True)
    assert repeated['replay'] and repeated['receipt']['batch_id']==r['batch_id']
    mid=r['lines'][0]['measurement_id']
    from app.api.routes.professional_business import read_business
    with m.x.operator() as db:
        item=read_business(db,'measurements',1,{},mid)
        assert item['id']==mid and item['value']==42.125 and item['quality']=='suspect'
        with pytest.raises(Exception):read_business(db,'measurements',2,{},mid)
    assert m.service.read(m.reference,1,'measurement-provenance',{},sid=mid)['provenance']['channel']=='CSV'
    m.service.write(m.reference,1,'revoke',sid=c.source_id,expected=1)
    assert m.service.read(m.reference,1,'batches',{},sid=r['batch_id'])['receipt']['provenance']['channel']=='CSV'

def test_ticket_binds_file_profile_source_company_session_and_version(management):
    m=management;s,c=setup(m,2);approved=confirmed(s,m,c)
    for changed in [approved.model_copy(update={'filename':'changed.csv'}),approved.model_copy(update={'profile':'csv-v1-semicolon-comma'}),approved.model_copy(update={'batch_key':'changed'})]:
        with pytest.raises(IngestionError) as e:s.execute(m.reference,1,changed,confirm=True)
        assert e.value.status==409
    with pytest.raises(IngestionError):s.execute(m.other,2,approved,confirm=True)
    with pytest.raises(IngestionError):s.execute(m.other,1,approved,confirm=True)
    m.service.write(m.reference,1,'rotate',sid=c.source_id,expected=1)
    with pytest.raises(IngestionError):s.execute(m.reference,1,approved,confirm=True)

def test_historical_collision_conflicting_duplicate_and_atomic_rollback(management):
    m=management;s,c=setup(m,3)
    historical=base64.b64decode(c.content_base64).decode().replace('2026-12-22T09:03:00Z','2026-12-21T12:00:00Z')
    h=c.model_copy(update={'content_base64':base64.b64encode(historical.encode()).decode()})
    assert not s.execute(m.reference,1,h)['can_confirm']
    a=confirmed(s,m,c);s.execute(m.reference,1,a,confirm=True)
    changed=c.model_copy(update={'content_base64':base64.b64encode(base64.b64decode(c.content_base64).replace(b'42.125',b'43.125')).decode()})
    assert not s.execute(m.reference,1,changed)['can_confirm']
    with m.x.operator() as db:before=db.execute(text('SELECT count(*) FROM measurements')).scalar_one()
    # A previously clear preview becomes conflicting before confirmation.
    s2,c2=setup(m,4);ticket=confirmed(s2,m,c2)
    other=s2.execute(m.reference,1,ticket,confirm=True)
    with pytest.raises(IngestionError):s2.execute(m.reference,1,ticket.model_copy(update={'batch_key':'different-key'}),confirm=True)
    with m.x.operator() as db:assert db.execute(text('SELECT count(*) FROM measurements')).scalar_one()==before+1

def test_permission_recheck_rolls_back_and_http_auth_bounds(management,monkeypatch):
    m=management;s,c=setup(m,5);a=confirmed(s,m,c);original=m.runtime._caller;calls=[]
    with m.x.operator() as db:before=db.execute(text('SELECT count(*) FROM measurements')).scalar_one()
    def recheck(db,reference,now):
        calls.append(1)
        if len(calls)>1:raise CallerForbidden()
        return original(db,reference,now)
    with monkeypatch.context() as patch:
        patch.setattr(m.runtime,'_caller',recheck)
        with pytest.raises(CallerForbidden):s.execute(m.reference,1,a,confirm=True)
    with m.x.operator() as db:assert db.execute(text('SELECT count(*) FROM measurements')).scalar_one()==before
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        headers={'Origin':'https://localhost:4443','X-Company-ID':'1'}
        assert client.post('/api/v1/ingestion-management/csv/preview',headers=headers,json=c.model_dump()).status_code==401
        headers['Authorization']='Bearer '+m.secret
        assert client.post('/api/v1/ingestion-management/csv/preview',headers={**headers,'Origin':'https://foreign.invalid'},json=c.model_dump()).status_code==403
        result=client.post('/api/v1/ingestion-management/csv/preview',headers=headers,json=c.model_dump())
        assert result.status_code==200 and result.json()['can_confirm']
        assert result.headers['cache-control'].find('no-store')>=0
        command=c.model_copy(update={'confirmed':True,'confirmation':result.json()['confirmation']})
        admitted=client.post('/api/v1/ingestion-management/csv/confirm',headers=headers,json=command.model_dump())
        assert admitted.status_code==200 and admitted.json()['receipt']['provenance']['channel']=='CSV'
        replay=client.post('/api/v1/ingestion-management/csv/confirm',headers=headers,json=command.model_dump())
        assert replay.json()['replay'] is True and replay.json()['receipt']['batch_id']==admitted.json()['receipt']['batch_id']
        assert client.post('/api/v1/ingestion-management/csv/preview',headers=headers,content=b'{}').status_code==415

def test_csv_concurrent_human_replays_one_measure_and_expired_preview(management):
    from concurrent.futures import ThreadPoolExecutor
    m=management;s,c=setup(m,6);first=confirmed(s,m,c)
    p=s.execute(m.other,1,c);second=c.model_copy(update={'confirmed':True,'confirmation':p['confirmation']})
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(s.execute,ref,1,cmd,confirm=True) for ref,cmd in [(m.reference,first),(m.other,second)]]
        result=[f.result(timeout=15) for f in futures]
    assert {r['replay'] for r in result}=={False,True}
    assert len({r['receipt']['batch_id'] for r in result})==1
    s.clock=lambda:float(first.confirmation.split('.')[0])+1
    with pytest.raises(IngestionError):s.execute(m.reference,1,first,confirm=True)

def test_collision_after_preview_rolls_back_earlier_row_without_relabeling(management):
    m=management;s,c=setup(m,7)
    raw=base64.b64decode(c.content_base64).decode()
    second=raw.splitlines()[1].replace('09:07:00','09:08:00')
    both=c.model_copy(update={'content_base64':base64.b64encode((raw+second+'\n').encode()).decode()})
    a=confirmed(s,m,both)
    other=setup(m,8);other_s,other_c=other
    other_s.execute(m.reference,1,confirmed(other_s,m,other_c),confirm=True)
    with m.x.operator() as db:before=db.execute(text('SELECT count(*) FROM measurements')).scalar_one()
    with pytest.raises(IngestionError) as exc:s.execute(m.reference,1,a,confirm=True)
    assert exc.value.status==409
    with m.x.operator() as db:assert db.execute(text('SELECT count(*) FROM measurements')).scalar_one()==before
