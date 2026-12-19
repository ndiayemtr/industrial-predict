import pytest

from experiments import cmapss_fd001_run as run


def test_calibration_uses_exact_order_statistic_and_minimum_count():
    assert run.calibration_interval(range(1, 21)) == dict(n=20, rank=19, radius=19, nominal=0.90)
    assert run.calibration_interval(range(1, 19))["radius"] == 18
    assert run.calibration_interval(range(1, 18))["radius"] is None
    assert run.interval_decision(60, 60) == ([0, 120], None)
    assert run.interval_decision(60, 61) == (None, "INTERVAL_TOO_WIDE")
    assert run.interval_decision(10, 61) == ([0, 71], None)
    assert run.interval_decision(10, None) == (None, "INSUFFICIENT_CALIBRATION")


def test_comparison_excludes_abstention_from_pair_but_not_baseline_or_band():
    predictions = [
        dict(engine=1, baseline=30, candidate=22, interval=[17, 27], abstention=None),
        dict(engine=2, baseline=6, candidate=0, interval=None, abstention="INTERVAL_TOO_WIDE"),
        dict(engine=3, baseline=75, candidate=81, interval=[76, 86], abstention=None),
    ]
    result = run.evaluate(predictions, {1: 20, 2: 10, 3: 75})
    assert (result["planned"], result["served"]) == (3, 2)
    assert result["abstentions"] == {"INTERVAL_TOO_WIDE": 1}
    assert result["candidate"]["mae"] == 4
    assert result["baseline_paired"]["mae"] == 5
    assert result["baseline_all"]["n"] == 3
    assert result["gain"]["relative"] == pytest.approx(0.2)
    assert result["coverage"]["covered"] == 1
    assert result["bands"]["0-30"]["planned"] == 2
    assert result["bands"][">90"]["coverage"]["rate"] is None
    assert result["bands"][">90"]["gain"]["relative"] is None


def test_gate_boundaries_and_unverifiable_cases():
    near = dict(n=10, bias=5, over_by_more_than_15=2)
    official = dict(planned=100, served=90, coverage=dict(rate=.85),
                    gain=dict(relative=.1, mae_difference_ci95=[.01, 1]),
                    bands={"0-30": {"candidate": near}})
    internal = dict(planned=15, served=14, coverage=dict(rate=.85))
    assert all(run.criteria(internal, official).values())
    official["gain"] = dict(relative=.099, mae_difference_ci95=[0, 1])
    official["bands"]["0-30"]["candidate"] = dict(n=0, bias=None, over_by_more_than_15=0)
    checks = run.criteria(internal, official)
    assert not checks["mae_gain_at_least_10_percent"]
    assert not checks["paired_difference_ci_above_zero"]
    assert not checks["near_terminal_at_least_10"]
    assert not checks["near_terminal_bias_at_most_5"]


def test_final_join_rejects_wrong_ids_and_seal_cannot_overwrite(tmp_path):
    with pytest.raises(ValueError, match="one-to-one"):
        run.evaluate([{"engine": 2}], {1: 10})
    output = tmp_path / "prelabel.json"
    expected = run.seal(output, {"official_test": [{"engine": 1, "candidate": 15}]})
    with pytest.raises(FileExistsError):
        run.seal(output, {"official_test": [{"engine": 1, "actual": 10}]})
    assert run.digest(output) == expected
