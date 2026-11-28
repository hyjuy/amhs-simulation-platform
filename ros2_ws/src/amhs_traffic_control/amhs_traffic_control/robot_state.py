"""Transport-independent, guarded robot execution lifecycle (simulation time only)."""
from copy import deepcopy

from .graph import identifier, number


class RobotStateMachine:
    # Business job phase stays in Fleet; this machine owns physical-command progress.
    _EVENTS = {
        "assign": ({"IDLE"}, "WAITING_ROUTE"),
        "move": ({"IDLE", "WAITING_ROUTE"}, "MOVING"),
        "arrive": ({"MOVING"}, "WAITING_BARRIER"),
        "release": ({"WAITING_BARRIER"}, "WAITING_ROUTE"),
        "wait": ({"WAITING_ROUTE"}, "WAITING_ROUTE"),
        "load": ({"WAITING_ROUTE"}, "LOADING"),
        "loaded": ({"LOADING"}, "WAITING_ROUTE"),
        "unload": ({"WAITING_ROUTE"}, "UNLOADING"),
        "unloaded": ({"UNLOADING"}, "IDLE"),
        "park": ({"IDLE", "WAITING_ROUTE"}, "IDLE"),
    }
    _STATES = {"IDLE", "WAITING_ROUTE", "MOVING", "WAITING_BARRIER",
               "LOADING", "UNLOADING", "FAULTED", "CLOSED"}

    def __init__(self, vehicle_id):
        self._value = dict(vehicle_id=identifier(vehicle_id), state="IDLE",
                           entered_s=0, updated_s=0, reason="INITIALIZED",
                           event=None, job_id=None, command_id=None, sequence=0)
        self._time = 0
        self._history = []

    def apply(self, event, *, time_s, reason=None, job_id=None, command_id=None):
        number(time_s, "time_s")
        if time_s < self._time:
            raise ValueError("state machine time regressed")
        source = self._value["state"]
        if event in ("fault", "close"):
            allowed, target = self._STATES-{"CLOSED"}, "FAULTED" if event == "fault" else "CLOSED"
        elif event in self._EVENTS:
            allowed, target = self._EVENTS[event]
        else:
            raise ValueError("unknown state machine event")
        if source not in allowed:
            raise ValueError(f"invalid robot transition: {source} / {event}")
        reason = identifier(reason if reason is not None else event.upper())
        for value in (job_id, command_id):
            if value is not None:
                identifier(value)
        changes = dict(state=target, event=event, reason=reason,
                       job_id=job_id, command_id=command_id)
        self._time = time_s
        if all(self._value[k] == v for k, v in changes.items()):
            return
        sequence = self._value["sequence"]+1
        self._history.append(dict(vehicle_id=self._value["vehicle_id"], sequence=sequence,
                                  time_s=time_s, event=event, reason=reason,
                                  **{"from": source, "to": target},
                                  job_id=job_id, command_id=command_id))
        if source != target:
            self._value["entered_s"] = time_s
        self._value.update(changes, updated_s=time_s, sequence=sequence)

    def snapshot(self):
        return deepcopy(self._value)

    @property
    def history(self):
        return deepcopy(self._history)
