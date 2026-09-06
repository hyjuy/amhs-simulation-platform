"""Fleet-size gates for repeatable 2D AGV validation."""


class InvalidFleetSize(ValueError):
    """Raised when a validation plan does not start at two AGVs."""


class FleetValidationPlan:
    """Advance a functional-validation fleet only after a successful gate."""

    def __init__(self, initial_fleet_size=2, stages=(2, 4, 8, 16)):
        stages = tuple(stages)
        if initial_fleet_size < 2 or not stages or stages[0] != initial_fleet_size:
            raise InvalidFleetSize("functional validation must begin with two AGVs")
        if any(size < 2 for size in stages) or any(
            following <= current for current, following in zip(stages, stages[1:])
        ):
            raise InvalidFleetSize("fleet stages must be strictly increasing and at least two")

        self._stages = stages
        self._stage_index = 0

    @property
    def current_fleet_size(self):
        """Return the AGV count of the active validation stage."""
        return self._stages[self._stage_index]

    def advance_after_pass(self):
        """Move to the next stage after its acceptance gate passes, if any."""
        if self._stage_index + 1 == len(self._stages):
            return None
        self._stage_index += 1
        return self.current_fleet_size

    def advance_after_replay(self, artifact_path):
        """Advance on a current-fleet harness PASS, not full scale acceptance.

        Recalculate the artifact's contract and events rather than trusting its
        cached verdict. Rejected or unreadable evidence never changes the stage.
        """
        from .validation_harness import replay

        result = replay(artifact_path)
        if result['contract']['fleet_size'] != self.current_fleet_size:
            raise ValueError('artifact fleet_size must match the current validation stage')
        if result['status'] != 'PASS':
            raise ValueError('replayed harness must PASS before fleet promotion: ' + result['status'])
        return self.advance_after_pass()
