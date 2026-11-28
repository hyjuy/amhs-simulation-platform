"""Evaluate one measured 30 kg handover; this does not certify a real gripper."""
import math

CHECKPOINTS = ("baseline", "loaded_lift", "loaded_on_agv", "transported",
               "unloaded_lift", "unloaded_on_table", "complete")

def evaluate(samples, targets):
    failures = []
    def require(condition, message):
        if not condition:
            failures.append(message)
    def near(a, b, tolerance=.05):
        return math.dist(a, b) <= tolerance
    try:
        require(bool(samples), "No measured samples")
        previous = -math.inf
        checkpoints = {}
        for index, row in enumerate(samples):
            t = row["time_s"]
            require(isinstance(t, (int, float)) and not isinstance(t, bool)
                    and math.isfinite(t) and t > previous, "Nonmonotonic or invalid sample time")
            previous = t
            for field in ("parcel_position", "agv_position"):
                values = row[field]
                require(len(values)==3 and all(math.isfinite(v) for v in values),
                        "Invalid measured position: "+field)
            require(set(row["attached"])=={"loading_arm","unloading_arm"}
                    and all(type(v) is bool for v in row["attached"].values()), "Missing attachment status")
            if row["name"] in CHECKPOINTS:
                require(row["name"] not in checkpoints, "Duplicate checkpoint: "+row["name"])
                checkpoints[row["name"]] = (index, row)
        require(all(name in checkpoints for name in CHECKPOINTS), "Missing physical handover phase")
        if failures:
            return {"status": "FAIL", "failures": failures}
        require([checkpoints[n][0] for n in CHECKPOINTS] ==
                sorted(checkpoints[n][0] for n in CHECKPOINTS), "Wrong checkpoint order")
        base, lift, loaded, arrived, unload, placed, final = [checkpoints[n][1] for n in CHECKPOINTS]
        require(near(base["parcel_position"],targets["pickup"]), "Box not on pickup table")
        for row, holder in ((lift,"loading_arm"), (unload,"unloading_arm")):
            require(row["parcel_position"][2] >= 1.0, "Box was not lifted clear")
            require(row["attached"][holder] and not row["attached"][
                "unloading_arm" if holder=="loading_arm" else "loading_arm"], "Wrong lift ownership")
        traveling = [r for r in samples if r["name"]=="transporting"]
        require(len(traveling)>=10, "Insufficient loaded transport measurements")
        for row in [loaded, arrived]+traveling:
            agv = row["agv_position"]
            require(near(row["parcel_position"], [agv[0],agv[1],agv[2]+.75], .06),
                    "Cargo not retained on AGV: "+row["name"])
            require(not any(row["attached"].values()), "Attached cargo during AGV transport")
            require(row["arm_clear"] is True, "AGV departure before arm clearance")
        require(math.dist(loaded["agv_position"][:2],arrived["agv_position"][:2])>=5.9,
                "AGV did not complete the six metre transport")
        for row in (placed,final):
            require(near(row["parcel_position"],targets["dropoff"]), "Box not on dropoff table")
            require(not any(row["attached"].values()), "Box not released")
        require(final["arm_clear"] is True, "Final arm clearance missing")
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        failures.append("Invalid measurement schema: "+str(error))
    return {"status": "FAIL" if failures else "PASS", "failures": sorted(set(failures))}
