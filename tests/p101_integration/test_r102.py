"""R102 through the existing authorized P101 route, with SQL doubles only."""
from dataclasses import replace

import pytest

from app.services import p101_analysis
from app.services.r102_recommendation import recommend
from p101_integration.test_analysis import case, db, no_live_database, no_writes
from p101_integration import test_analysis as suite


def test_alert_traceability_and_determinism(case, monkeypatch):
    captured = []
    def derive(result, provenance):
        first = recommend(result, provenance)
        assert first == recommend(result, provenance)
        captured.append((result, provenance))
        return first
    monkeypatch.setattr(p101_analysis, 'recommend', derive)
    response = suite.post(case)
    assert response.status_code == 200, response.text
    body = response.json()
    advice = body['recommendation']
    assert advice['status'] == 'RECOMMENDED'
    assert advice['rule_id'] == 'R102-THERMAL-P101' and advice['rule_version'] == '1.0.0'
    assert advice['priority'] is None and len(advice['actions']) == 3
    assert all(a['justification'] for a in advice['actions'])
    evidence = advice['evidence']
    assert evidence['target_measurement_id'] == body['target_measurement_id']
    assert evidence['reference_ids'] == body['reference_ids']
    assert evidence['statistics'] == body['statistics']
    assert evidence['equipment_id'] == 303 and evidence['sensor_id'] == 404
    result, provenance = captured[0]
    assert evidence['input_sha256'] == result.input_sha256
    assert evidence['details_sha256'] == result.details_sha256
    assert advice['provenance']['source_id'] == body['provenance_source']
    assert advice['limits'] and advice['provenance']['evidence']
    assert recommend(result, None).status == 'UNAVAILABLE'
    assert recommend(result, replace(provenance, evidence=())).status == 'UNAVAILABLE'
    assert recommend(replace(result, is_alert=False), provenance).status == 'UNAVAILABLE'
    no_writes(case)


def test_no_alert_does_not_recommend_actions(case):
    case.db.target[0]['value'] = 65
    response = suite.post(case)
    assert response.status_code == 200
    advice = response.json()['recommendation']
    assert advice['status'] == 'NO_ANOMALY' and advice['actions'] == []
    assert 'absence de panne' in advice['explanation']
    no_writes(case)


@pytest.mark.parametrize('fault', ['history', 'invalid'])
def test_unusable_p101_never_produces_advice(case, fault):
    if fault == 'history':
        case.db.refs.pop()
    else:
        case.db.target[0]['value'] = True
    response = suite.post(case)
    assert response.status_code == 200
    advice = response.json()['recommendation']
    assert advice['status'] == 'UNAVAILABLE'
    assert advice['actions'] == [] and advice['evidence'] == {}
    no_writes(case)


@pytest.mark.parametrize('fault', ['membership', 'chain', 'provenance'])
def test_no_cross_company_or_unverified_recommendation(case, fault):
    if fault == 'membership':
        case.port.member = replace(case.port.member, company_id=999)
    elif fault == 'chain':
        case.db.chain[0]['site_company_id'] = 999
    else:
        case.verifier.return_value = None
    response = suite.post(case)
    assert response.status_code == (503 if fault == 'provenance' else 403)
    assert 'recommendation' not in response.json()
    no_writes(case)
