import sys
from typing import Optional

from models import Graph, Zone, ZoneType


class Display:
    """Paint the simulation output with the colors declared in the map.

    The text itself never changes: every move keeps the ``D<id>-<place>``
    form the subject asks for, and the whole move, drone id included, is
    wrapped in the ANSI color of the zone it is heading to. Colors are
    dropped when the output is redirected, so a piped or saved run stays
    plain text.
    """

    COLORS = {
        "black": 30, "red": 31, "green": 32, "yellow": 33, "orange": 33,
        "brown": 33, "blue": 34, "magenta": 35, "purple": 35, "pink": 95,
        "cyan": 36, "white": 37, "gray": 90, "grey": 90, "lime": 92,
        "gold": 93,
    }

    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def colorize(self, output: str) -> str:
        """Return the simulation output with every zone in its own color."""
        if not sys.stdout.isatty():
            return output
        return "\n".join(
            " ".join(self._paint(move) for move in line.split())
            for line in output.splitlines()
        )

    def _paint(self, move: str) -> str:
        """Color one whole move, such as ``D1-goal``, drone id included."""
        drone, _, place = move.partition("-")
        zone = self.graph.zones.get(place) or self._leads_to(place)
        code = self.COLORS.get((zone.color or "").lower()) if zone else None
        if code is None:
            return move
        return f"\033[1;{code}m{drone}-{place}\033[0m"

    def _leads_to(self, connection: str) -> Optional[Zone]:
        """Return the restricted zone a connection flies toward, if any."""
        for conn in self.graph.connections:
            if f"{conn.zone_a.name}-{conn.zone_b.name}" == connection:
                for zone in (conn.zone_a, conn.zone_b):
                    if zone.zone_type is ZoneType.RESTRICTED:
                        return zone
        return None
