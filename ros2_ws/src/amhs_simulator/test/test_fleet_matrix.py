"""Repeatable topology/fleet/seed matrix using the production controller and harness."""
import json
from pathlib import Path
import random
import unittest

from amhs_simulator.fleet_validation import run_scenario


def generated(topology, size, seed):
    rng = random.Random(seed)
    if topology == "hub":
        nodes = ["hub"]+[p+str(i) for i in range(size) for p in ("s", "p", "d")]
        pairs = [e for n in nodes[1:] for e in ((n, "hub"), ("hub", n))]
        starts = ["s"+str(i) for i in range(size)]
        pickups, drops = ["p"+str(i) for i in range(size)], ["d"+str(i) for i in range(size)]
    else:
        nodes = [str(i) for i in range(size*3)]
        if topology == "ring":
            pairs = [(str(i), str((i+1) % len(nodes))) for i in range(len(nodes))]
        else:
            pairs = [(str(i), str(i+1)) for i in range(len(nodes)) if i % 3 != 2]
            pairs += [(str(i), str(i+3)) for i in range(len(nodes)-3)]
            pairs += [(b, a) for a, b in list(pairs)]
        starts = [str(i*3) for i in range(size)]
        pickups, drops = [str(i*3+1) for i in range(size)], [str(i*3+2) for i in range(size)]
    labels = ["node:-> "+str(i) for i in range(len(nodes))]
    rng.shuffle(labels)
    names = dict(zip(nodes, labels))
    graph = dict(layout_id=topology+"-"+str(size),
                 nodes=[dict(id=names[n]) for n in nodes],
                 segments=[dict(id="edge "+str(i), **{"from": names[a], "to": names[b]})
                           for i, (a, b) in enumerate(pairs)])
    return dict(scenario_id=topology+"-"+str(size)+"-"+str(seed), layout=graph,
                fleet={"v"+str(i): names[n] for i, n in enumerate(starts)},
                jobs=[dict(id="j"+str(i), pickup=names[pickups[i]], dropoff=names[drops[i]],
                           at_s=rng.randrange(3)) for i in range(size)],
                seed=seed, measurement_end_s=200, drain_end_s=240, ack_timeout_s=120)


def cases():
    for topology in ("ring", "grid", "hub"):
        for size in (2, 4, 8, 16):
            for seed in (0, 7, 42):
                yield generated(topology, size, seed)


class FleetMatrixTests(unittest.TestCase):
    def test_topology_fleet_seed_matrix_replays_exactly(self):
        for scenario in cases():
            with self.subTest(scenario=scenario["scenario_id"]):
                result = run_scenario(scenario)
                self.assertEqual(result["status"], "PASS",
                                 (scenario["scenario_id"], result["metrics"]))
                self.assertEqual(result, run_scenario(scenario))

    def test_shared_station_queue_is_served_without_starvation(self):
        raw = generated("ring", 2, 7)
        names = [n["id"] for n in raw["layout"]["nodes"]]
        raw["jobs"] = [dict(id=str(i), pickup=names[1], dropoff=names[4], at_s=i*2)
                       for i in range(6)]
        result = run_scenario(raw)
        self.assertEqual(result["status"], "PASS", result["metrics"])
        self.assertEqual(result["metrics"]["completed"], 6)

    def test_legacy_layout_reuses_the_same_controller(self):
        root = Path(__file__).resolve().parents[4]
        raw = json.loads((root/"config/layouts/legacy-warehouse-ros1-v1.json").read_text())
        for size in (2, 4, 8, 12):
            fleet = {v["id"]: v["start_node"] for v in raw["fleet"][:size]}
            jobs = [dict(id=v, pickup=start,
                         dropoff=next(e["to"] for e in raw["segments"] if e["from"] == start))
                    for v, start in fleet.items()]
            scenario = dict(layout=raw, fleet=fleet, jobs=jobs, seed=7,
                            measurement_end_s=100, drain_end_s=120, ack_timeout_s=60)
            with self.subTest(size=size):
                result = run_scenario(scenario)
                self.assertEqual(result["status"], "PASS", result["metrics"])
                self.assertEqual(result, run_scenario(scenario))


if __name__ == "__main__":
    unittest.main()
