"""Targeted offline checks; no application fixture, SQL or network connection."""
import sys
import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal
from sklearn.linear_model import LogisticRegression

from experiments.azure_failure_risk import (
    CHANNELS, best_threshold, build_features, build_labels, event_metrics,
    logit, make_episodes, observation_metrics, partition_masks, reliability,
)
from app.data_pipeline.trend_features import TrendFeatureBuilder


def corpus(hours=145, machine_ids=(1, 2)):
    times = pd.date_range("2015-01-01", periods=hours, freq="h")
    telemetry = pd.concat([pd.DataFrame(dict(machineID=mid, datetime=times,
        **{c:np.arange(hours, dtype=float) + mid * 100 for c in CHANNELS}))
        for mid in machine_ids], ignore_index=True)
    return dict(telemetry=telemetry,
        failures=pd.DataFrame(columns=["machineID", "datetime", "failure"]),
        errors=pd.DataFrame(columns=["machineID", "datetime", "errorID"]),
        maint=pd.DataFrame(columns=["machineID", "datetime", "comp"]),
        machines=pd.DataFrame(dict(machineID=machine_ids, model="model1", age=5)))


def failure(frames, mid, timestamp, component="comp1", replacement=True):
    frames["failures"] = pd.concat([frames["failures"], pd.DataFrame([dict(
        machineID=mid, datetime=pd.Timestamp(timestamp), failure=component)])], ignore_index=True)
    if replacement:
        frames["maint"] = pd.concat([frames["maint"], pd.DataFrame([dict(
            machineID=mid, datetime=pd.Timestamp(timestamp), comp=component)])], ignore_index=True)


class LabelsTests(unittest.TestCase):
    def test_boundaries_censoring_and_isolation(self):
        f = corpus()
        failure(f, 1, "2015-01-03 02:00")
        m, _ = build_labels(f["telemetry"], f["failures"], f["maint"])
        def row(mid, stamp):
            return m[(m.machineID == mid) & m.datetime.eq(pd.Timestamp(stamp))].iloc[0]
        self.assertEqual(row(1,"2015-01-02 02:00").label, 1)  # exactly H
        self.assertEqual(row(1,"2015-01-02 01:00").label, 0)
        self.assertEqual(row(2,"2015-01-02 02:00").label, 0)
        self.assertEqual(row(1,"2015-01-03 02:00").state, "excluded")
        self.assertEqual(row(1,"2015-01-03 03:00").state, "excluded")
        self.assertEqual(row(1,"2015-01-03 04:00").state, "negative")
        self.assertEqual(row(1,"2015-01-06 00:00").label, 0)
        self.assertEqual(row(1,"2015-01-06 01:00").state, "censored")
        self.assertTrue(pd.isna(row(1,"2015-01-06 01:00").label))

    def test_unmatched_failure_not_restored_without_later_replacement(self):
        f = corpus()
        failure(f,1,"2015-01-03",replacement=False)
        f["maint"] = pd.DataFrame([dict(machineID=1,datetime=pd.Timestamp("2015-01-04"),comp="comp1")])
        m, _ = build_labels(f["telemetry"],f["failures"],f["maint"])
        z=m[m.machineID.eq(1)].set_index("datetime")
        self.assertEqual(z.loc["2015-01-03 12:00","state"],"excluded")
        self.assertEqual(z.loc["2015-01-04 01:00","state"],"excluded")
        self.assertEqual(z.loc["2015-01-04 02:00","state"],"negative")

    def test_no_replacement_means_no_assumed_recovery(self):
        f=corpus(); failure(f,1,"2015-01-03",replacement=False)
        m,_=build_labels(f["telemetry"],f["failures"],f["maint"])
        self.assertTrue(m.loc[m.machineID.eq(1)&m.datetime.ge("2015-01-03"),"state"].eq("excluded").all())

    def test_maintenance_alone_never_creates_failure(self):
        f=corpus(); f["maint"]=pd.DataFrame([dict(machineID=1,datetime=pd.Timestamp("2015-01-03"),comp="comp1")])
        m,e=build_labels(f["telemetry"],f["failures"],f["maint"])
        self.assertTrue(e.empty)
        self.assertFalse(m.label.eq(1).any())

    def test_simultaneous_and_close_failures_form_one_episode(self):
        f=corpus()
        for date,comp in [("2015-01-03","comp1"),("2015-01-03","comp2"),("2015-01-03 03:00","comp3")]:
            failure(f,1,date,comp)
        e=make_episodes(f["failures"])
        self.assertEqual(len(e),1)
        self.assertEqual(e.iloc[0].end,pd.Timestamp("2015-01-03 03:00"))

    def test_followup_gap_rejected(self):
        f=corpus(); f["telemetry"]=f["telemetry"].drop(index=10)
        with self.assertRaisesRegex(ValueError,"continuous"):
            build_labels(f["telemetry"],f["failures"],f["maint"])

    def test_purge_includes_exact_partition_boundary(self):
        f=corpus(); failure(f,1,"2015-01-04")
        m,_=build_labels(f["telemetry"],f["failures"],f["maint"])
        masks,_=partition_masks(m,np.ones(len(m),dtype=bool),
            dict(train=("2015-01-01","2015-01-04"),validation=("2015-01-04","2015-01-07")))
        self.assertFalse(masks["train"][m.index[(m.machineID==1)&m.datetime.eq("2015-01-03")][0]])
        self.assertTrue((m.loc[masks["train"],"datetime"]+pd.Timedelta(hours=24)<pd.Timestamp("2015-01-04")).all())


class FeaturesTests(unittest.TestCase):
    def test_past_only_future_invariance_and_machine_isolation(self):
        f=corpus(); x,ready=build_features(f)
        cut=pd.Timestamp("2015-01-03")
        changed={k:v.copy(deep=True) for k,v in f.items()}
        changed["telemetry"].loc[changed["telemetry"].datetime>=cut,list(CHANNELS)]=99999
        changed["errors"]=pd.DataFrame([dict(machineID=1,datetime=cut,errorID="error1")])
        changed["maint"]=pd.DataFrame([dict(machineID=1,datetime=cut,comp="comp1")])
        other,_=build_features(changed)
        earlier=f["telemetry"].datetime<=cut
        assert_frame_equal(x.loc[earlier],other.loc[earlier])
        self.assertEqual(x.iloc[24].volt_lag1,123)
        self.assertEqual(x.iloc[24].volt_lag24,100)
        self.assertEqual(x.iloc[145+24].volt_lag1,223)
        self.assertFalse(ready[23]); self.assertTrue(ready[24])

    def test_error_window_and_replacement_are_strictly_past(self):
        f=corpus(); start=pd.Timestamp("2015-01-02")
        f["errors"]=pd.DataFrame([dict(machineID=1,datetime=start,errorID="error1")])
        f["maint"]=pd.DataFrame([dict(machineID=1,datetime=start,comp="comp1")])
        x,_=build_features(f)
        self.assertEqual(x.iloc[24].error1_count24,0)
        self.assertEqual(x.iloc[25].error1_count24,1)
        self.assertEqual(x.iloc[48].error1_count24,1)
        self.assertEqual(x.iloc[49].error1_count24,0)
        self.assertTrue(np.isnan(x.iloc[24].comp1_hours_since_replacement))
        self.assertEqual(x.iloc[25].comp1_hours_since_replacement,1)

    def test_trend_matches_shared_builder_on_full_hourly_window(self):
        f=corpus(); x,_=build_features(f)
        z=f["telemetry"][f["telemetry"].machineID.eq(1)]
        source=pd.DataFrame(dict(sensor_id=1,timestamp=z.datetime,measurement_id=np.arange(len(z)),value=z.volt.shift(1)))
        shared=TrendFeatureBuilder().build(source,window_size=24)
        np.testing.assert_allclose(x.iloc[24:145].volt_trend24_per_hour,shared.iloc[24:].trend_slope)


class EvaluationTests(unittest.TestCase):
    def test_alarm_grouping_episode_matching_and_exposure(self):
        start=pd.Timestamp("2015-01-02")
        times=list(pd.date_range(start-pd.Timedelta(hours=24),periods=24,freq="h"))+list(pd.date_range(start+pd.Timedelta(hours=1),periods=24,freq="h"))
        meta=pd.DataFrame(dict(machineID=1,datetime=times,label=[1]*24+[0]*24,episode_id=["event"]*24+[""]*24))
        e=pd.DataFrame([dict(machineID=1,episode_id="event",start=start,end=start)])
        r=event_metrics(meta,e,np.ones(48),.5)
        self.assertEqual(r["detected"],1);self.assertEqual(r["missed"],0)
        self.assertEqual(r["alarm_count"],2);self.assertEqual(r["false_alarms"],1)
        self.assertEqual(r["lead_hours"],[24.0]);self.assertEqual(r["monitored_machine_hours"],48)
        self.assertAlmostEqual(r["false_alarms_per_1000_machine_hours"],1000/48)
        missed=event_metrics(meta,e,np.zeros(48),.5)
        self.assertEqual(missed["missed"],1)

    def test_partial_episode_is_not_counted_as_missed_or_false_alarm(self):
        meta=pd.DataFrame(dict(machineID=[1],datetime=[pd.Timestamp("2015-01-01")],label=[1],episode_id=["e"]))
        e=pd.DataFrame([dict(machineID=1,episode_id="e",start=pd.Timestamp("2015-01-02"),end=pd.Timestamp("2015-01-02"))])
        r=event_metrics(meta,e,np.ones(1),.5)
        self.assertEqual(r["partial_episodes"],1);self.assertEqual(r["monitored_machine_hours"],0)
        self.assertEqual(r["false_alarms"],0)

    def test_metrics_and_validation_threshold(self):
        y=np.array([0,0,1,1]);p=np.array([.1,.2,.8,.9])
        threshold=best_threshold(y,p)
        self.assertEqual(threshold,.8)
        r=observation_metrics(y,p,threshold)
        self.assertEqual(r["true_positive"],2);self.assertEqual(r["false_positive"],0)
        self.assertEqual(r["average_precision"],1)
        self.assertEqual(sum(z["count"] for z in reliability(y,p)),4)

    def test_fixed_sigmoid_calibration_is_deterministic_and_preserves_decisions(self):
        p=np.linspace(.01,.99,100);y=(p>.8).astype(int)
        a=LogisticRegression(C=1e6,random_state=42).fit(logit(p),y)
        b=LogisticRegression(C=1e6,random_state=42).fit(logit(p),y)
        np.testing.assert_array_equal(a.predict_proba(logit(p)),b.predict_proba(logit(p)))
        threshold=.7; mapped=a.predict_proba(logit([threshold]))[0,1]
        np.testing.assert_array_equal(p>=threshold,a.predict_proba(logit(p))[:,1]>=mapped)

    def test_experiment_import_does_not_load_application_or_database(self):
        for forbidden in ("sqlalchemy","sqlite3","psycopg","fastapi","app.main","app.core.config"):
            self.assertNotIn(forbidden,sys.modules)


if __name__ == "__main__":
    unittest.main()
