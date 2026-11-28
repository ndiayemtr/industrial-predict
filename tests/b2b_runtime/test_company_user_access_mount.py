"""Additional exact GET surface in the offline AUTH-MVP mount harness."""
from unittest.mock import Mock
import pytest

from app.api.routes import company_user_access as module
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline

PATH = '/api/v1/professional/users/17/access'


def test_mount_admits_only_exact_read(mounted, monkeypatch):
    mounted.state.permissions.append('memberships:manage')
    reader = Mock(return_value={'userId': 17, 'companyId': 101})
    monkeypatch.setattr(module, 'read_collaborator_access', reader)
    assert mounted.request('GET', PATH).status_code == 200
    reader.assert_called_once()
    assert mounted.state.committed == 0
    reader.reset_mock()
    assert mounted.request('GET', PATH, authenticated=False).status_code == 401
    reader.assert_not_called()


@pytest.mark.parametrize('method,path', [('POST', PATH), ('PATCH', PATH), ('DELETE', PATH),
    ('GET', PATH + '/extra'), ('GET', '/api/v1/professional/users/17/permissions')])
def test_no_mutation_or_arbitrary_professional_surface(mounted, method, path):
    assert mounted.request(method, path).status_code == 404
    assert not mounted.state.calls
