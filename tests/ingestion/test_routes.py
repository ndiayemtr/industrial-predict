from types import SimpleNamespace
from unittest.mock import Mock
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import OperationalError
from app.api.routes.ingestion import create_ingestion_router
from app.services.ingestion import credential, IngestionError
from ingestion.test_contracts import EVENT


@pytest.fixture
def channel():
    service = Mock()
    service.admit.return_value = ({'state':'COMPLETED'}, False)
    service.receipt.return_value = {'state':'COMPLETED'}
    app = FastAPI()
    app.state.ingestion_service = service
    app.include_router(create_ingestion_router(service=service, profile=SimpleNamespace(origin='https://localhost:4443')))
    with TestClient(app, base_url='https://localhost:4443') as client:
        client.headers['Authorization'] = 'Bearer ' + credential()[1]
        yield client, service


def body(): return dict(schema_version='ingestion-v1', batch_key='b1', events=[EVENT])


def test_admit_replay_and_receipt(channel):
    client, service = channel
    assert client.post('/api/v1/ingestion/batches', json=body()).status_code == 201
    service.admit.return_value = ({'state':'COMPLETED'}, True)
    assert client.post('/api/v1/ingestion/batches', json=body()).status_code == 200
    assert client.get('/api/v1/ingestion/batches/00000000-0000-0000-0000-000000000001').status_code == 200


@pytest.mark.parametrize('headers', [dict(Origin='https://foreign.invalid'), dict(Origin='https://localhost:4443'), {'X-Company-ID':'1'}, {'Sec-Fetch-Site':'same-origin'}, {'Cookie':'session=x'}])
def test_machine_channel_rejects_browser_identity(channel, headers):
    client, service = channel
    assert client.post('/api/v1/ingestion/batches', json=body(), headers=headers).status_code == 403
    service.admit.assert_not_called()


def test_body_bounds_json_and_errors_do_not_echo_values(channel):
    client, service = channel
    assert client.post('/api/v1/ingestion/batches', content=b'x'*1048577, headers={'Content-Type':'application/json'}).status_code == 413
    assert client.post('/api/v1/ingestion/batches', content=b'{}').status_code == 415
    assert client.post('/api/v1/ingestion/batches', content=b'{"x":1,"x":2}', headers={'Content-Type':'application/json'}).status_code == 422
    invalid = body(); invalid['events'] = [EVENT | dict(value='PRIVATE_INVALID_INPUT')]
    response = client.post('/api/v1/ingestion/batches', json=invalid)
    assert response.status_code == 422 and 'PRIVATE_INVALID_INPUT' not in response.text
    assert response.json()['detail']['errors'][0]['location'] == ['events',0,'value']
    service.admit.assert_not_called()


def test_auth_query_unknown_and_db_failure(channel):
    client, service = channel
    assert client.post('/api/v1/ingestion/batches?a=1', json=body()).status_code == 403
    client.headers.pop('Authorization')
    assert client.post('/api/v1/ingestion/batches', json=body()).status_code == 401
    client.headers['Authorization'] = 'Bearer test'
    service.admit.side_effect = OperationalError('PRIVATE_SQL', {'secret':'PRIVATE_PARAMETER'}, Exception('PRIVATE_DETAIL'))
    response = client.post('/api/v1/ingestion/batches', json=body())
    assert response.status_code == 503 and response.json()['detail']['admitted'] is None
    assert 'PRIVATE' not in response.text
    assert client.delete('/api/v1/ingestion/batches').status_code == 405
