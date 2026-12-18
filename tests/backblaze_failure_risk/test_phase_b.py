"""New phase-B contracts only; previous 20 tests remain historical."""
import unittest
import json

import numpy as np

from experiments.backblaze_failure_risk_train import (
    EXPECTED, alarm_summary, check_approved_protocol, clustered_intervals, configuration, reliability_detail,
)
from experiments.backblaze_temporal_protocol_review import owner, PROTOCOLS
import pandas as pd


class PhaseBTests(unittest.TestCase):
    def test_approved_boundaries_survive_json_serialization(self):
        check_approved_protocol(json.loads(json.dumps({"protocols": {"B": PROTOCOLS["B"]}})))

    def test_changed_boundary_rejected(self):
        review = json.loads(json.dumps({"protocols": {"B": PROTOCOLS["B"]}}))
        review["protocols"]["B"]["train"][1] = "2014-05-31"
        with self.assertRaisesRegex(ValueError, "Approved boundaries differ"):
            check_approved_protocol(review)

    def test_frozen_approved_protocol(self):
        config = configuration()
        self.assertEqual([v[1] for v in EXPECTED.values()], [291, 344, 398, 134])
        self.assertEqual(len(config["features"]), 30)
        self.assertEqual(config["minimum_events"], [100, 50, 50, 50])
        for day in ["2014-05-31", "2014-07-31", "2014-09-30", "2014-12-31"]:
            self.assertFalse(owner(pd.Timestamp(day), PROTOCOLS["B"])[1])
        self.assertEqual(owner(pd.Timestamp("2014-06-30"), PROTOCOLS["B"]), ("validation", True))

    def test_ongoing_alert_detects_event_without_repeated_alarms(self):
        r, false, _ = alarm_summary([0, 0, 1], [2, 2, 2], [1, 2, 3], [1, 1, 1])
        self.assertEqual((r["alert_episodes"], r["detected"], len(false)), (1, 1, 0))
        self.assertEqual(r["last_active_alert_lead_readings"], 1)

    def test_gap_resets_alert_segment(self):
        r, _, _ = alarm_summary([0, 0, 1], [2, 2, 2], [1, 3, 4], [1, 1, 1])
        self.assertEqual((r["alert_episodes"], r["false_alert_episodes"], r["detected"]), (2, 1, 1))
        self.assertAlmostEqual(r["false_alerts_per_1000_drive_days"], 1000/3)

    def test_negative_decision_breaks_episode(self):
        r, _, _ = alarm_summary([0, 0, 1], [1, 1, 1], [1, 2, 3], [1, 0, 1])
        self.assertEqual((r["alert_episodes"], r["false_alert_episodes"]), (2, 1))

    def test_drive_isolation_and_unsorted_rows(self):
        r, _, _ = alarm_summary([1, 0, 0, 1], [1, 2, 1, 2], [2, 1, 1, 2], [1, 1, 0, 0])
        self.assertEqual((r["detected"], r["missed"], r["false_alert_episodes"]), (1, 1, 1))

    def test_no_alerts_preserve_event_denominator(self):
        r, _, _ = alarm_summary([0, 1], [1, 1], [1, 2], [0, 0])
        self.assertEqual((r["fully_evaluable_events"], r["missed"], r["alert_episodes"]), (1, 1, 0))

    def test_shared_or_repeated_event_rejected(self):
        with self.assertRaisesRegex(ValueError, "One eligible"):
            alarm_summary([1, 1], [1, 1], [1, 2], [1, 1])

    def test_duplicate_drive_day_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            alarm_summary([0, 1], [1, 1], [1, 1], [1, 1])

    def test_constant_score_reliability_does_not_split_ties(self):
        r = reliability_detail(np.array([0, 0, 1]), np.array([.1, .1, .1]))
        self.assertEqual(len(r["score_quantiles"]), 1)
        self.assertEqual(r["score_quantiles"][0]["count"], 3)

    def test_cluster_bootstrap_reproducible(self):
        y=np.array([0,1,0,1]);p=np.array([.01,.8,.2,.1]);a=p>=.5
        ids=np.array([1,1,2,2]);days=np.array([1,2,9,10])
        x=clustered_intervals(y,p,a,ids,days,np.array([],dtype=int),repetitions=30)
        self.assertEqual(x,clustered_intervals(y,p,a,ids,days,np.array([],dtype=int),repetitions=30))
        self.assertEqual(x["drive"]["units"],2)


if __name__ == "__main__":
    unittest.main()
