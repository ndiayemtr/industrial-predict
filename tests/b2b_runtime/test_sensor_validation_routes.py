"""B-SEN-02 preserves the DEV professional write guard; no legacy CRUD mount."""
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline
import pytest


@pytest.mark.parametrize("method,path", [("POST", "/api/v1/sensors"), ("PATCH", "/api/v1/sensors/1"), ("DELETE", "/api/v1/sensors/1")])
@pytest.mark.parametrize("authenticated", [True, False])
def test_sensor_writes_stay_closed(mounted, method, path, authenticated):
    response = mounted.request(method, path, authenticated=authenticated, json={"name": None})
    assert response.status_code == 403
    assert response.json() == {"detail": "READ_ONLY_WORKSPACE"}
    assert mounted.state.committed == 0 and not mounted.state.calls
