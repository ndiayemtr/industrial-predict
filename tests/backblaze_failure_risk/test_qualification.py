"""Small, local fixtures for the new Backblaze adapter only."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd
import numpy as np

from experiments.backblaze_failure_risk import causal_features, daily_labels, partition, read_day


class QualificationTests(unittest.TestCase):
    def read(self, rows, columns=None):
        columns = columns or ["date", "serial_number", "model", "capacity_bytes", "failure", "smart_5_raw"]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "2014-01-01.csv"
            pd.DataFrame(rows, columns=columns).to_csv(path, index=False)
            return read_day(path)

    def test_missing_smart_remains_missing(self):
        d = self.read([["2014-01-01", "001", "A", 100, 0, None]])
        self.assertTrue(pd.isna(d.smart_5_raw.iloc[0]))
        self.assertEqual(d.serial_number.iloc[0], "001")

    def test_header_only_file_preserves_zero_observations(self):
        self.assertEqual(len(self.read([])), 0)

    def test_duplicate_serial_day_rejected(self):
        row = ["2014-01-01", "a", "A", 100, 0, 0]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.read([row, row])

    def test_date_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError, "Date differs"):
            self.read([["2014-01-02", "a", "A", 100, 0, 0]])

    def test_unknown_target_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid failure"):
            self.read([["2014-01-01", "a", "A", 100, 2, 0]])

    def test_missing_identity_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing identity"):
            self.read([["2014-01-01", None, "A", 100, 0, 0]])

    def test_cross_boundary_purged(self):
        for day in ["2014-06-30", "2014-08-31", "2014-10-31", "2014-12-31"]:
            self.assertIsNone(partition(day))

    def test_chronological_ownership(self):
        for day, name in [("2014-06-29", "train"), ("2014-07-01", "validation"),
                          ("2014-09-01", "calibration"), ("2014-11-01", "test")]:
            self.assertEqual(partition(day), name)

    def pair(self):
        columns = ["date", "serial_number", "model", "capacity_bytes", "failure"]
        j = pd.DataFrame([["2014-01-01", "a", "A", 100, 0],
                          ["2014-01-01", "b", "A", 100, 0]], columns=columns).set_index("serial_number")
        tomorrow = j.copy()
        tomorrow["date"] = "2014-01-02"
        tomorrow.loc["a", "failure"] = 1
        return j, tomorrow

    def test_j1_positive_and_confirmed_negative(self):
        j, future = self.pair()
        d = daily_labels(j, future)
        self.assertEqual(d.label.tolist(), [1, 0])
        self.assertEqual(d.state.tolist(), ["positive", "negative"])

    def test_missing_future_censored(self):
        j, future = self.pair()
        d = daily_labels(j, future.iloc[:1])
        self.assertEqual(d.loc["b", "state"], "censored")
        self.assertTrue(pd.isna(d.loc["b", "label"]))

    def test_empty_next_day_censors_entire_day(self):
        j, future = self.pair()
        self.assertTrue(daily_labels(j, future.iloc[:0]).state.eq("censored").all())

    def test_empty_current_day_has_no_label(self):
        j, future = self.pair()
        # Pandas infers object columns in the real header-only CSV.
        empty = pd.DataFrame(columns=j.columns)
        self.assertEqual(len(daily_labels(empty, future)), 0)

    def test_calendar_gap_not_next_observation_label(self):
        j, future = self.pair()
        future["date"] = "2014-01-03"
        self.assertTrue(daily_labels(j, future).state.eq("censored").all())

    def test_identity_change_censored(self):
        j, future = self.pair()
        future.loc["a", "capacity_bytes"] = 200
        self.assertEqual(daily_labels(j, future).loc["a", "state"], "censored")

    def test_past_and_present_failure_excluded(self):
        j, future = self.pair()
        j.loc["a", "failure"] = 1
        self.assertTrue(daily_labels(j, future, failed_before=["b"]).state.eq("excluded").all())

    def test_quality_exclusion_never_negative(self):
        j, future = self.pair()
        d = daily_labels(j, future, excluded=["b"])
        self.assertEqual(d.loc["b", "state"], "excluded")

    def test_serials_do_not_cross_join(self):
        j, future = self.pair()
        d = daily_labels(j, future.iloc[::-1])
        self.assertEqual(d.loc["a", "label"], 1)
        self.assertEqual(d.loc["b", "label"], 0)

    def test_causal_daily_window(self):
        history = [np.full((2, 6), n, dtype=np.float32) for n in range(7)]
        x = causal_features(history, np.full((2, 6), 10, dtype=np.float32))
        np.testing.assert_allclose(x[0, :6], 10)
        np.testing.assert_allclose(x[0, 6:12], 6)
        np.testing.assert_allclose(x[0, 12:18], 4)
        np.testing.assert_allclose(x[0, 18:24], 3)
        np.testing.assert_allclose(x[0, 24:], 2)

    def test_incomplete_window_not_compressed(self):
        current = np.zeros((2, 6), dtype=np.float32)
        self.assertTrue(np.isnan(causal_features([current]*6, current)).all())
        history = [current.copy() for _ in range(7)]
        history[3][0, :] = np.nan
        x = causal_features(history, current)
        self.assertFalse(np.isfinite(x[0]).all())
        self.assertTrue(np.isfinite(x[1]).all())

    def test_features_do_not_mix_drives(self):
        current = np.array([[1]*6, [100]*6], dtype=np.float32)
        x = causal_features([current]*7, current)
        np.testing.assert_allclose(x[:, 18:24], current)
        np.testing.assert_allclose(x[:, 24:], 0)


if __name__ == "__main__":
    unittest.main()
