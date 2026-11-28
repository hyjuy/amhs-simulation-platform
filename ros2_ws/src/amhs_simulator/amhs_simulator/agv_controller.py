"""Deterministic command handling for the first 2D AGV motion primitive."""

from dataclasses import dataclass
import math


class CommandRejected(ValueError):
    """Raised when a controller cannot safely execute a motion command."""


@dataclass(frozen=True)
class MotionCommand:
    """A quarter-turn command addressed to one simulated AGV."""

    command_id: str
    vehicle_id: str
    turn_degrees: int


@dataclass(frozen=True)
class MotionEvent:
    """Traceable event emitted while applying a motion command."""

    event_type: str
    vehicle_id: str
    command_id: str
    heading_rad: float


@dataclass(frozen=True)
class TurnResult:
    """The final pose and trace events from one completed turn."""

    command_id: str
    x_m: float
    y_m: float
    heading_rad: float
    events: tuple[MotionEvent, MotionEvent]


def _normalize_heading(heading_rad: float) -> float:
    """Keep a heading in the ROS-friendly range (-pi, pi]."""

    normalized = (heading_rad + math.pi) % (2 * math.pi) - math.pi
    return math.pi if math.isclose(normalized, -math.pi) else normalized


class AGVController:
    """Execute deterministic in-place quarter turns for one AGV."""

    def __init__(self, vehicle_id: str, x_m: float = 0.0, y_m: float = 0.0, heading_rad: float = 0.0):
        self._vehicle_id = vehicle_id
        self._x_m = x_m
        self._y_m = y_m
        self._heading_rad = _normalize_heading(heading_rad)

    def execute(self, command: MotionCommand) -> TurnResult:
        """Accept a +/-90-degree command and return the completed pose."""

        if command.vehicle_id != self._vehicle_id:
            raise CommandRejected("command is addressed to another AGV")
        if command.turn_degrees not in (-90, 90):
            raise CommandRejected("only quarter-turn commands are supported")

        received = MotionEvent(
            event_type="motion.command_received",
            vehicle_id=self._vehicle_id,
            command_id=command.command_id,
            heading_rad=self._heading_rad,
        )
        self._heading_rad = _normalize_heading(
            self._heading_rad + math.radians(command.turn_degrees)
        )
        completed = MotionEvent(
            event_type="vehicle.turn_completed",
            vehicle_id=self._vehicle_id,
            command_id=command.command_id,
            heading_rad=self._heading_rad,
        )
        return TurnResult(
            command_id=command.command_id,
            x_m=self._x_m,
            y_m=self._y_m,
            heading_rad=self._heading_rad,
            events=(received, completed),
        )
