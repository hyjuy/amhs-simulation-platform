"""Acceptance checks use measurements; synthetic fixtures here are unit tests only."""
import copy
import unittest
from amhs_simulator.handover_validation import evaluate

TARGETS = {"pickup": [1.5, -1, .75], "dropoff": [7.5, -1, .75]}
def fixture():
    rows = []
    def row(name, parcel, agv, holder=None, clear=True):
        rows.append(dict(name=name, time_s=len(rows)+1., parcel_position=parcel,
                         agv_position=agv, attached={arm: arm == holder for arm in
                         ("loading_arm", "unloading_arm")}, arm_clear=clear))
    row("baseline", [1.5,-1,.75], [1.5,1,0])
    row("loaded_lift", [1.5,-1,1.2], [1.5,1,0], "loading_arm", False)
    row("loaded_on_agv", [1.5,1,.75], [1.5,1,0])
    for i in range(1,13):
        x=1.5+i*.5
        row("transporting", [x,1,.75], [x,1,0])
    row("transported", [7.5,1,.75], [7.5,1,0])
    row("unloaded_lift", [7.5,1,1.2], [7.5,1,0], "unloading_arm", False)
    row("unloaded_on_table", [7.5,-1,.75], [7.5,1,0])
    row("complete", [7.5,-1,.75], [7.5,1,0])
    return rows

class HandoverValidationTests(unittest.TestCase):
    def test_complete_measured_sequence(self):
        self.assertEqual(evaluate(fixture(), TARGETS)["status"], "PASS")
    def test_missing_physical_phase_and_stale_time_fail(self):
        for change in ("missing", "stale", "nan"):
            rows=fixture()
            if change=="missing": rows=[r for r in rows if r["name"]!="loaded_lift"]
            if change=="stale": rows[-1]["time_s"]=rows[-2]["time_s"]
            if change=="nan": rows[-1]["parcel_position"][0]=float("nan")
            self.assertEqual(evaluate(rows, TARGETS)["status"], "FAIL", change)
    def test_lost_cargo_attached_departure_and_uncleared_arm_fail(self):
        for change in ("drop", "attached", "arm"):
            rows=fixture()
            r=next(r for r in rows if r["name"]=="transporting")
            if change=="drop": r["parcel_position"][2]=.15
            if change=="attached": r["attached"]["loading_arm"]=True
            if change=="arm": r["arm_clear"]=False
            self.assertEqual(evaluate(rows, TARGETS)["status"], "FAIL", change)
    def test_no_travel_or_failed_release_cannot_pass(self):
        rows=fixture()
        for row in rows:
            row["agv_position"]=[1.5,1,0]
        self.assertEqual(evaluate(rows,TARGETS)["status"],"FAIL")
        rows=fixture()
        rows[-1]["attached"]["unloading_arm"]=True
        self.assertEqual(evaluate(rows,TARGETS)["status"],"FAIL")

if __name__ == "__main__":
    unittest.main()
