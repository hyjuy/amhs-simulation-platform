"""Exclusive rail or lane-segment reservations for AGVs."""


class SegmentReservationBook:
    """Keep exactly one AGV as the owner of an occupied 2D segment."""

    def __init__(self):
        self._owners = {}

    def reserve(self, segment_id, agv_id):
        """Reserve a free segment; reject a conflicting AGV reservation."""
        owner = self._owners.get(segment_id)
        if owner is None:
            self._owners[segment_id] = agv_id
            return True
        return owner == agv_id

    def release(self, segment_id, agv_id):
        """Release only a segment owned by the requesting AGV."""
        if self._owners.get(segment_id) != agv_id:
            return False
        del self._owners[segment_id]
        return True
