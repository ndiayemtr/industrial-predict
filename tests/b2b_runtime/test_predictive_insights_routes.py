from unittest.mock import Mock

from app.services import predictive_insights as pi
from b2b_runtime.test_professional_predictions import mounted
from b2b_runtime.test_runtime import case, offline


def test_professional_routes_permissions_shell_and_read_only(mounted, monkeypatch):
    mounted.state.permissions.extend(['assets:read', 'measurements:read'])
    read = Mock(return_value=Mock(model_dump=Mock(return_value={'company_id': 101})))
    monkeypatch.setattr(pi, 'read', read)
    path = '/api/v1/predictive-insights'
    assert mounted.request('GET', path).status_code == 200
    assert mounted.request('GET', path + '/303').status_code == 200
    assert read.call_args.args[1:] == (101, {}, 303)
    assert mounted.request('GET', '/predictive-insights/303').status_code == 200
    read.reset_mock()
    for permission in ('assets:read', 'measurements:read', 'predictions:read'):
        mounted.state.permissions.remove(permission)
        assert mounted.request('GET', path + '/303').status_code == 403
        mounted.state.permissions.append(permission)
    assert mounted.request('GET', path, authenticated=False).status_code == 401
    assert mounted.request('GET', path, headers={'X-Company-ID': '999'}).status_code == 403
    assert mounted.request('GET', path + '?page=1&page=2').status_code == 403
    assert mounted.request('POST', path).status_code in (403, 404, 405)
    read.assert_not_called()
    assert mounted.state.committed == 0
