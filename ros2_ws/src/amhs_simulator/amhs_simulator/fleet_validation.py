"""Run the real fleet controller against an independent discrete graph plant.

This is topology/resource simulation evidence, not Gazebo contact or sensor
evidence. Existing harness and replay semantics remain unchanged.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import random

from amhs_traffic_control.fleet import Fleet
from amhs_traffic_control.graph import Graph, identifier, number
from .validation_harness import Contract, Event, SAFETY, evaluate, write_artifact


class GraphPlant:
    """Observe simulated occupancy/cargo separately from controller and event ledger."""
    def __init__(self, graph, starts):
        self.graph = graph
        self.positions, self.cargo = dict(starts), dict.fromkeys(starts)
        self.incidents = set()

    def admit(self, commands):
        moving = {c["vehicle_id"] for c in commands}
        used = set()
        for vehicle, node in self.positions.items():
            if vehicle not in moving:
                used.update(self.graph.move_resources(node, None))
        for command in commands:
            v, edge = command["vehicle_id"], command["segment_id"]
            if self.positions[v] != command["source"]:
                self.incidents.add("collision")
            resources = self.graph.move_resources(self.positions[v], edge)
            if resources & used:
                self.incidents.add("collision")
            used.update(resources)

    def observe(self, fleet):
        if len(set(self.positions.values())) != len(self.positions):
            self.incidents.add("collision")
        if self.cargo != fleet.cargo:
            self.incidents.add("carrier_loss")
        return set(self.incidents)


def run_scenario(scenario):
    scenario = deepcopy(scenario)
    graph = Graph.from_dict(scenario["layout"])
    starts = scenario.get("fleet")
    if starts is None:
        entries = scenario["layout"].get("fleet", [])
        starts = {item["id"]: item["start_node"] for item in entries}
        if len(starts) != len(entries):
            raise ValueError("duplicate fleet identifier")
    end = scenario.get("measurement_end_s", 300)
    drain = scenario.get("drain_end_s", end+30)
    if any(type(t) is not int or t < 1 for t in (end, drain)) or drain < end or drain > 10000:
        raise ValueError("integer horizons require 0 < measurement_end_s <= drain_end_s <= 10000")
    seed = scenario.get("seed", 0)
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    jobs = scenario.get("jobs")
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("nonempty demand manifest required")
    ids = set()
    for job in jobs:
        identifier(job["id"])
        if job["id"] in ids or job["pickup"] not in graph.nodes or job["dropoff"] not in graph.nodes:
            raise ValueError("duplicate job or unknown station")
        at = job.get("at_s", 0)
        if type(at) is not int or not 0 <= at < end:
            raise ValueError("job at_s must be an integer in the measurement window")
        ids.add(job["id"])
    service_s = scenario.get("service_s", 1)
    if type(service_s) is not int or service_s < 1:
        raise ValueError("service_s must be a positive integer")
    timeout = number(scenario.get("ack_timeout_s", 30), "ack_timeout_s", positive=True)
    fleet = Fleet(graph, starts, ack_timeout_s=timeout,
                  max_steps=scenario.get("max_steps", 128), max_search=scenario.get("max_search", 100000))
    plant, rng = GraphPlant(graph, starts), random.Random(seed)
    canonical = lambda obj: json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False)
    version = lambda obj: hashlib.sha256(canonical(obj).encode()).hexdigest()
    contract = Contract(
        scenario_id=scenario.get("scenario_id", graph.layout_id),
        layout_version=version(scenario["layout"]), demand_version=version(jobs),
        policy_version="graph-cbs-barrier-v1", seed=seed, fleet_size=len(starts),
        measurement_start_s=0, measurement_end_s=end, drain_end_s=drain,
        expected_job_ids=tuple(j["id"] for j in sorted(jobs, key=lambda j: (j.get("at_s", 0), j["id"]))),
        safety_monitors=SAFETY, completion_target=scenario.get("completion_target", 1),
        min_throughput_per_hour=scenario.get("min_throughput_per_hour", 0),
        max_job_p95_s=scenario.get("max_job_p95_s", drain),
        max_bottleneck_p95_s=scenario.get("max_bottleneck_p95_s", drain))
    scheduled = {}
    for job in jobs:
        scheduled.setdefault(job.get("at_s", 0), []).append(job)
    faults = scenario.get("faults", {})
    if (not isinstance(faults, dict) or not set(faults) <= {"drop_move_ack", "lose_cargo", "collision"}
            or any(type(value) is not bool for value in faults.values())):
        raise ValueError("unknown fault injection or non-boolean fault flag")
    batch, stations, frames, reported = [], {}, [], set()
    cargo_fault_used = False
    for tick in range(drain):
        for job in sorted(scheduled.get(tick, []), key=lambda j: j["id"]):
            fleet.submit(job["id"], job["pickup"], job["dropoff"], time_s=tick)
        if batch and not faults.get("drop_move_ack") and fleet.status != "FAULTED":
            rng.shuffle(batch)
            for command in batch:
                plant.positions[command["vehicle_id"]] = command["target"]
                fleet.acknowledge(command["command_id"], command["vehicle_id"],
                                  command["target"], stopped=True, time_s=tick)
            batch = []
        if fleet.status != "FAULTED":
            for job_id, job in fleet.jobs.items():
                if job["phase"] not in ("loading", "unloading"):
                    continue
                key = job_id, job["phase"]
                stations.setdefault(key, tick)
                if tick-stations[key] < service_s:
                    continue
                plant.cargo[job["vehicle"]] = job_id if job["phase"] == "loading" else None
                fleet.confirm_transfer(job_id, cargo_confirmed=True, arm_clear=True, time_s=tick)
        if faults.get("lose_cargo") and not cargo_fault_used and any(plant.cargo.values()):
            vehicle = next(v for v in sorted(plant.cargo) if plant.cargo[v] is not None)
            plant.cargo[vehicle] = None
            cargo_fault_used = True
        if faults.get("collision") and tick == 1 and len(plant.positions) > 1:
            a, b = sorted(plant.positions)[:2]
            plant.positions[b] = plant.positions[a]
        for kind in sorted(plant.observe(fleet)-reported):
            fleet.incident(kind, time_s=tick)
            reported.add(kind)
        commands = fleet.next_batch(time_s=tick)
        plant.admit(commands)
        for kind in sorted(plant.incidents-reported):
            fleet.incident(kind, time_s=tick)
            reported.add(kind)
        if commands:
            batch = list(commands)
        frames.append(dict(time_s=tick, positions=dict(plant.positions), cargo=dict(plant.cargo),
                           commands=commands, controller_status=fleet.status,
                           diagnostics=fleet.diagnostics()))
    fleet.close(time_s=drain)
    result = evaluate(contract, [Event(**e) for e in fleet.events], fleet.snapshot())
    result["execution"] = dict(scope="discrete_graph_simulation", frames=frames,
                               final_positions=dict(plant.positions), final_cargo=dict(plant.cargo),
                               scenario=scenario, state_machine_version=1,
                               transitions=fleet.transitions, final_diagnostics=fleet.diagnostics())
    return result



def replay_execution(path):
    """Re-run stored demand and compare controller trajectory, ledger and final state."""
    recorded = json.loads(Path(path).read_text(encoding="utf-8"))
    if recorded.get("execution", {}).get("scope") != "discrete_graph_simulation":
        raise ValueError("only discrete graph simulation has reproducible plant execution")
    recalculated = run_scenario(recorded["execution"]["scenario"])
    if "state_machine_version" not in recorded["execution"]:
        # Preserve replay of pre-state-machine evidence; new versioned evidence compares every field.
        for key in ("state_machine_version", "transitions", "final_diagnostics"):
            recalculated["execution"].pop(key)
        for frame in recalculated["execution"]["frames"]:
            frame.pop("diagnostics")
    if recalculated != recorded:
        raise ValueError("execution replay differs from recorded trajectory or harness evidence")
    return recalculated


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replay", action="store_true", help="re-run a complete execution artifact")
    args = parser.parse_args(argv)
    try:
        result = replay_execution(args.scenario) if args.replay else run_scenario(json.loads(args.scenario.read_text(encoding="utf-8-sig")))
        write_artifact(args.output, result)
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, str(error)+"\n")
    print(json.dumps(dict(status=result["status"], metrics=result["metrics"]), sort_keys=True))
    return {"PASS": 0, "FAIL": 1, "NOT_EVALUATED": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
