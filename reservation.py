from typing import Dict, Tuple

from models import Connection, Graph, Zone


class Reservation:
    """Turn-by-turn booking table for the fleet.

    It counts, for every turn, how many drones sit in each zone and how many
    fly over each connection, so the simulation can ask whether one more
    drone fits before it decides to move. The start and end zones are the
    only ones without a capacity limit, as stated by the subject.
    """

    def __init__(self, graph: Graph) -> None:
        self._unlimited = {graph.start_zone.name, graph.end_zone.name}
        self._zone_counts: Dict[Tuple[str, int], int] = {}
        self._connection_counts: Dict[Tuple[str, int], int] = {}

    @staticmethod
    def connection_name(connection: Connection) -> str:
        """Return the name of a connection, as written in the map file."""
        return f"{connection.zone_a.name}-{connection.zone_b.name}"

    def can_enter_zone(self, zone: Zone, turn: int) -> bool:
        """Return whether one more drone fits in a zone at a given turn."""
        if zone.name in self._unlimited:
            return True
        return self._zone_counts.get((zone.name, turn), 0) < zone.max_drones

    def can_use_connection(self, connection: Connection, turn: int) -> bool:
        """Return whether one more drone fits on a connection at a turn."""
        key = (self.connection_name(connection), turn)
        return (self._connection_counts.get(key, 0)
                < connection.max_link_capacity)

    def reserve_zone(self, zone: Zone, turn: int) -> None:
        """Take one place in a zone for a given turn."""
        key = (zone.name, turn)
        self._zone_counts[key] = self._zone_counts.get(key, 0) + 1

    def reserve_connection(self, connection: Connection, turn: int) -> None:
        """Take one place on a connection for a given turn."""
        key = (self.connection_name(connection), turn)
        self._connection_counts[key] = self._connection_counts.get(key, 0) + 1
