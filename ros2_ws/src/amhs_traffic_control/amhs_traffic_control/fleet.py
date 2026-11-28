"""FIFO job dispatch and acknowledgement-gated execution on an arbitrary Graph."""
from copy import deepcopy

from .graph import identifier, number
from .planner import plan
from .robot_state import RobotStateMachine


class Fleet:
    def __init__(self, graph, starts, *, ack_timeout_s=30, max_steps=128, max_search=100000):
        plan(graph, starts, starts, max_steps=max_steps, max_search=max_search)
        self.graph = graph
        self._positions = dict(starts)
        self._cargo = dict.fromkeys(starts)
        self._jobs, self._active, self._pending, self._waits = {}, {}, {}, {}
        self._events, self._routes = [], None
        self._time = self._last_progress = 0
        self._sequence = 0
        self._closed = False
        self.status = "IDLE"
        self.ack_timeout_s = number(ack_timeout_s, "ack_timeout_s", positive=True)
        self.max_steps, self.max_search = max_steps, max_search
        self._blocked = frozenset()
        self._failed_plan = None
        self._robots = {v: RobotStateMachine(v) for v in sorted(starts)}
        self._transitions, self._barrier = [], {}
        self._planner = dict(status="NOT_RUN", reason="No plan requested", goals={}, goal_conflicts=[])
        self._fault = None

    @property
    def positions(self):
        return dict(self._positions)

    @property
    def jobs(self):
        return deepcopy(self._jobs)

    @property
    def cargo(self):
        return dict(self._cargo)

    @property
    def pending(self):
        return deepcopy(self._pending)

    @property
    def events(self):
        return tuple(deepcopy(self._events))

    @property
    def transitions(self):
        return deepcopy(self._transitions)

    def _transition(self, vehicle, event, *, reason=None, command_id=None):
        machine = self._robots[vehicle]
        before = machine.snapshot()["sequence"]
        machine.apply(event, time_s=self._time, reason=reason,
                      job_id=self._active.get(vehicle), command_id=command_id)
        if machine.snapshot()["sequence"] != before:
            record = machine.history[-1]
            record["transition_id"] = len(self._transitions)+1
            self._transitions.append(record)

    def diagnostics(self):
        held = {v: set(self.graph.move_resources(n, None)) for v, n in self._positions.items()}
        barrier = []
        for c in self._barrier.values():
            resources = self.graph.move_resources(c["source"], c["segment_id"])
            held[c["vehicle_id"]].update(resources)
            barrier.append(dict(command=dict(c), resources=[list(r) for r in sorted(resources)]))
        robots = {}
        for v, machine in self._robots.items():
            job_id = self._active.get(v)
            job = self._jobs.get(job_id, {})
            state = machine.snapshot()
            state.update(position=self._positions[v], cargo=self._cargo[v], job_id=job_id,
                         job_phase=job.get("phase"), held_resources=[list(r) for r in sorted(held[v])],
                         waiting_for_command_ids=sorted(self._pending) if state["state"] == "WAITING_BARRIER" else [])
            # These are local occupancy observations, not proof that a complete route exists.
            if state["state"] == "WAITING_ROUTE":
                state["outgoing"] = [
                    dict(segment_id=e, target=self.graph.edges[e].target, closed=e in self._blocked,
                         blockers=[dict(vehicle_id=other, resources=[list(r) for r in sorted(shared)])
                                   for other in sorted(held) if other != v
                                   if (shared := self.graph.move_resources(self._positions[v], e) & held[other])])
                    for e in self.graph.outgoing[self._positions[v]]]
            robots[v] = state
        return deepcopy(dict(version=1, time_s=self._time, status=self.status, closed=self._closed,
                             robots=robots, planner=self._planner, fault=self._fault,
                             barrier=barrier, pending_command_ids=sorted(self._pending),
                             last_progress_s=self._last_progress, timeout_s=self.ack_timeout_s))

    def _record_plan(self, result, goals, locked):
        conflicts = []
        vehicles = sorted(goals)
        for i, left in enumerate(vehicles):
            for right in vehicles[i+1:]:
                shared = (self.graph.move_resources(goals[left], None) &
                          self.graph.move_resources(goals[right], None))
                if shared:
                    conflicts.append(dict(vehicles=[left, right],
                                          resources=[list(r) for r in sorted(shared)]))
        self._planner = dict(status=result.status, reason=result.reason, expanded=result.expanded,
                             time_s=self._time, goals=dict(goals), locked=sorted(locked),
                             blocked_edges=sorted(self._blocked), goal_conflicts=conflicts,
                             max_steps=self.max_steps, max_search=self.max_search)
        for v, machine in self._robots.items():
            if machine.snapshot()["state"] == "WAITING_ROUTE":
                self._transition(v, "wait", reason="ROUTE_READY" if result.status == "PASS" else result.status)

    def _at(self, time_s):
        number(time_s, "time_s")
        if self._closed or time_s < self._time:
            raise ValueError("run closed or time regressed")
        self._time = time_s

    def _emit(self, kind, job=None, resource=None):
        self._events.append(dict(event_id=str(len(self._events)+1), time_s=self._time,
                                 kind=kind, job_id=job, resource_id=resource))

    def _wait(self, job_id, resource, start):
        key = job_id, resource
        if start and key not in self._waits:
            self._waits[key] = self._time
            self._emit("wait_started", job_id, resource)
        elif not start and key in self._waits:
            del self._waits[key]
            self._emit("wait_ended", job_id, resource)

    def incident(self, kind, *, time_s, reason=None):
        self._at(time_s)
        if kind not in ("collision", "carrier_loss", "deadlock"):
            raise ValueError("unknown safety incident")
        if self._fault is None:
            before = self.diagnostics()
            self._fault = dict(time_s=time_s, incident=kind, reason=reason or kind.upper(),
                               pending_command_ids=sorted(self._pending), planner=before["planner"],
                               robots=before["robots"])
        self._emit(kind)
        self.status = "FAULTED"
        for vehicle in self._robots:
            self._transition(vehicle, "fault", reason=self._fault["reason"])
        # Keep in-flight reservations and cargo ownership for investigation.

    def submit(self, job_id, pickup, dropoff, *, time_s):
        self._at(time_s)
        identifier(job_id)
        if (job_id in self._jobs or pickup not in self.graph.nodes or dropoff not in self.graph.nodes):
            raise ValueError("duplicate job or unknown station")
        job = dict(pickup=pickup, dropoff=dropoff, vehicle=None, phase="queued",
                   requested_s=time_s, terminal_s=None)
        self._jobs[job_id] = job
        self._emit("requested", job_id)
        if (self.status == "FAULTED" or self.graph.distance(pickup, dropoff, self._blocked) is None or
                all(self.graph.distance(n, pickup, self._blocked) is None for n in self._positions.values())):
            job.update(phase="rejected", terminal_s=time_s)
            self._emit("rejected", job_id)
        else:
            self._wait(job_id, "dispatch", True)
        self._routes = None

    def block_edges(self, edge_ids, *, time_s):
        self._at(time_s)
        blocked = frozenset(edge_ids)
        if not blocked <= self.graph.edges.keys():
            raise ValueError("unknown blocked edge")
        if self._pending:
            raise ValueError("cannot change map while movement is in flight")
        self._blocked, self._routes = blocked, None

    def _dispatch(self):
        occupied_targets = {j["pickup"] if j["phase"] == "to_pickup" else j["dropoff"]
                            for j in self._jobs.values() if j["phase"] in ("to_pickup", "to_dropoff")}
        for job_id, job in self._jobs.items():
            if job["phase"] != "queued" or job["pickup"] in occupied_targets:
                continue
            choices = [(self.graph.distance(n, job["pickup"], self._blocked), v)
                       for v, n in self._positions.items() if v not in self._active]
            choices = [(distance, v) for distance, v in choices if distance is not None]
            if not choices:
                continue
            _, vehicle = min(choices)
            job.update(vehicle=vehicle, phase="to_pickup")
            self._active[vehicle] = job_id
            self._transition(vehicle, "assign")
            self._wait(job_id, "dispatch", False)
            occupied_targets.add(job["pickup"])
            self._routes = None
            self._last_progress = self._time
        self._arrived()

    def _arrived(self):
        for vehicle, job_id in self._active.items():
            job = self._jobs[job_id]
            target = job["pickup"] if job["phase"] == "to_pickup" else job["dropoff"]
            if (job["phase"] in ("to_pickup", "to_dropoff") and self._positions[vehicle] == target
                    and not any(c["vehicle_id"] == vehicle for c in self._pending.values())
                    and (self._routes is None or not any(e is not None for e in self._routes[vehicle]))):
                job["phase"] = "loading" if job["phase"] == "to_pickup" else "unloading"
                self._transition(vehicle, "load" if job["phase"] == "loading" else "unload",
                                 reason="AWAITING_CARGO_AND_ARM_CLEAR")
                self._wait(job_id, "station:"+target, True)
                self._last_progress = self._time

    def _goals(self):
        locked = {v for v, j in self._active.items() if self._jobs[j]["phase"] in ("loading", "unloading")}
        goals = {v: self._positions[v] for v in sorted(locked)}
        for job in self._jobs.values():
            if job["phase"] not in ("to_pickup", "to_dropoff"):
                continue
            v = job["vehicle"]
            target = job["pickup"] if job["phase"] == "to_pickup" else job["dropoff"]
            goals[v] = target if target not in goals.values() else self._positions[v]
        # Idle vehicles yield when their parking node is another vehicle's destination.
        for vehicle in sorted(set(self._positions)-set(goals)):
            start = self._positions[vehicle]
            candidates = [(self.graph.distance(start, n, self._blocked), n)
                          for n in sorted(self.graph.nodes-set(goals.values()))]
            candidates = [(d, n) for d, n in candidates if d is not None]
            if not candidates:
                return None, locked
            goals[vehicle] = min(candidates)[1]
        return goals, locked

    def next_batch(self, *, time_s):
        self._at(time_s)
        if self.status == "FAULTED":
            return []
        live = any(j["terminal_s"] is None for j in self._jobs.values())
        expired = any(time_s-c["issued_s"] > self.ack_timeout_s for c in self._pending.values())
        if expired or (live and time_s-self._last_progress > self.ack_timeout_s):
            phases = [self._jobs[j]["phase"] for j in self._active.values()]
            reason = ("ACK_TIMEOUT" if expired else "TRANSFER_TIMEOUT"
                      if phases and all(p in ("loading", "unloading") for p in phases)
                      else "PROGRESS_TIMEOUT")
            self.incident("deadlock", time_s=time_s, reason=reason)
            return []
        if self._pending:
            return []
        self._dispatch()
        if self._routes is None:
            goals, locked = self._goals()
            if goals is None:
                self.status = "INFEASIBLE"
                self._planner = dict(status="INFEASIBLE", reason="No reachable distinct parking goal",
                                     time_s=time_s, goals={}, goal_conflicts=[])
                for v in self._active:
                    if self._robots[v].snapshot()["state"] == "WAITING_ROUTE":
                        self._transition(v, "wait", reason="INFEASIBLE")
                return []
            signature = (tuple(sorted(self._positions.items())), tuple(sorted(goals.items())),
                         frozenset(locked), self._blocked)
            if signature == self._failed_plan:
                return []
            result = plan(self.graph, self._positions, goals, locked=locked,
                          blocked_edges=self._blocked, max_steps=self.max_steps, max_search=self.max_search)
            self._record_plan(result, goals, locked)
            self.status = result.status
            if result.status != "PASS":
                self._failed_plan = signature
                return []
            self._failed_plan = None
            self._routes = {v: list(route) for v, route in result.routes.items()}
        if not any(self._routes.values()):
            self.status = "WAITING" if self._active else "IDLE"
            self._arrived()
            return []
        batch = []
        for vehicle in sorted(self._positions):
            route = self._routes[vehicle]
            edge_id = route.pop(0) if route else None
            if edge_id is None:
                continue
            self._sequence += 1
            edge = self.graph.edges[edge_id]
            command = dict(command_id=str(self._sequence), vehicle_id=vehicle, segment_id=edge_id,
                           source=edge.source, target=edge.target, issued_s=time_s)
            self._transition(vehicle, "move", reason="AWAITING_ARRIVAL", command_id=command["command_id"])
            self._pending[command["command_id"]] = command
            self._barrier[command["command_id"]] = dict(command)
            batch.append(dict(command))
        self.status = "MOVING" if batch else "WAITING"
        return batch

    def acknowledge(self, command_id, vehicle_id, node_id, *, stopped, time_s):
        self._at(time_s)
        command = self._pending.get(command_id)
        if (self.status == "FAULTED" or command is None or command["vehicle_id"] != vehicle_id
                or command["target"] != node_id or stopped is not True):
            raise ValueError("arrival requires matching live command, vehicle, target and stopped=true")
        if time_s-command["issued_s"] > self.ack_timeout_s:
            self.incident("deadlock", time_s=time_s, reason="ACK_TIMEOUT")
            raise ValueError("arrival acknowledgement timed out; reservations retained")
        if any(v != vehicle_id and n == node_id for v, n in self._positions.items()):
            self.incident("collision", time_s=time_s)
            raise ValueError("arrival node is occupied")
        self._transition(vehicle_id, "arrive", reason="AWAITING_BATCH_ACKS", command_id=command_id)
        self._positions[vehicle_id] = node_id
        del self._pending[command_id]
        self._last_progress = time_s
        if not self._pending:
            for c in self._barrier.values():
                v = c["vehicle_id"]
                self._transition(v, "release", command_id=c["command_id"])
                if v not in self._active:
                    self._transition(v, "park")
            self._barrier.clear()
            self._arrived()

    def confirm_transfer(self, job_id, *, cargo_confirmed, arm_clear, time_s):
        self._at(time_s)
        job = self._jobs.get(job_id)
        if (self.status == "FAULTED" or job is None or job["phase"] not in ("loading", "unloading")
                or cargo_confirmed is not True or arm_clear is not True):
            raise ValueError("station transfer requires cargo confirmation and arm clearance")
        vehicle = job["vehicle"]
        if any(c["vehicle_id"] == vehicle for c in self._pending.values()):
            raise ValueError("vehicle is still moving")
        self._wait(job_id, "station:"+self._positions[vehicle], False)
        if job["phase"] == "loading":
            self._cargo[vehicle] = job_id
            self._transition(vehicle, "loaded")
            job["phase"] = "to_dropoff"
        else:
            self._cargo[vehicle] = None
            job.update(phase="completed", terminal_s=time_s)
            self._transition(vehicle, "unloaded")
            del self._active[vehicle]
            self._emit("completed", job_id)
        self._routes = None
        self._last_progress = time_s

    def close(self, *, time_s):
        self._at(time_s)
        self._emit("run_closed")
        self._closed = True
        for vehicle in self._robots:
            self._transition(vehicle, "close", reason="RUN_CLOSED")

    def snapshot(self):
        return dict(time_s=self._time,
                    jobs={j: dict(requested_s=job["requested_s"],
                                  state=job["phase"] if job["terminal_s"] is not None else "unfinished",
                                  terminal_s=job["terminal_s"]) for j, job in self._jobs.items()},
                    open_waits=[dict(job_id=j, resource_id=r, started_s=t)
                                for (j, r), t in sorted(self._waits.items())])
