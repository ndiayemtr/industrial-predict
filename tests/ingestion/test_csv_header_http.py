"""Real CSV router/session/app-role on a disposable same-DEV schema only."""
import base64
from fastapi.testclient import TestClient
from sqlalchemy import text
from ingestion.test_management_postgres import management, config
from ingestion.test_postgres import isolated
from app.services.ingestion_csv import REQUIRED


def test_missing_columns_http_are_safe_authorized_and_never_admitted(management):
    m=management
    source=m.service.write(m.reference,1,'create',command=config())['source']
    path='/api/v1/ingestion-management/csv/preview'
    headers={'Origin':'https://localhost:4443','X-Company-ID':'1','Authorization':'Bearer '+m.secret}
    with m.x.operator() as db:before=db.execute(text('SELECT count(*) FROM measurements')).scalar_one()
    with TestClient(m.app,base_url='https://localhost:4443') as client:
        for column in REQUIRED:
            content=','.join(c for c in REQUIRED if c!=column)+'\n'
            cmd=dict(source_id=source['id'],profile='csv-v1-comma-dot',filename='BMES03.csv',content_base64=base64.b64encode(content.encode()).decode())
            response=client.post(path,headers=headers,json=cmd)
            assert response.status_code==422,response.text
            detail=response.json()['detail']
            assert detail['code']=='CSV_HEADERS_INVALID' and detail['missing_columns']==[column]
            assert set(detail)=={'code','correlation_id','admitted','missing_columns'} and detail['admitted']==0
        response=client.post(path,headers={k:v for k,v in headers.items() if k!='Authorization'},json=cmd)
        assert response.status_code==401 and 'missing_columns' not in response.text
        response=client.post(path,headers={**headers,'X-Company-ID':'2'},json=cmd)
        assert response.status_code==403 and 'missing_columns' not in response.text
    with m.x.operator() as db:assert db.execute(text('SELECT count(*) FROM measurements')).scalar_one()==before
