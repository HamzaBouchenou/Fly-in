from typing import Dict, List, Optional

from models import Connection, Graph, Zone
from pathfinder import PathFinder
from reservation import Reservation


class SimulationError(Exception):
    """Raised when the fleet cannot be routed to the end zone."""


class Simulation:
    """Route every drone from the start zone to the end zone.

    Drones are planned one after the other. Each one is walked along every
    candidate path without booking anything and keeps the path that delivers
    it the earliest, ties going to the path carrying the fewest drones so the
    fleet spreads over every route the map offers. It then walks the winner a
    second time to book its zones and its connections in the reservation
    table. Because a drone only moves once the table has accepted it, two
    drones never share a slot.
    """

    MAX_WAIT = 1000

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.reservation = Reservation(graph)
        self.moves: Dict[int, List[str]] = {}
        self.turns = 0

    def run(self) -> None:
        """Plan and book an itinerary for every drone of the fleet."""
        finder = PathFinder()
        paths = finder.find_k_shortest_paths(
            self.graph, max(self.graph.nb_drones, 1))
        if not paths:
            raise SimulationError(
                "no path from the start zone to the end zone")
        load = [0] * len(paths)
        for drone_id in range(1, self.graph.nb_drones + 1):
            best = min(range(len(paths)),
                       key=lambda i: (self._plan(paths[i]), load[i]))
            load[best] += 1
            self.turns = max(self.turns, self._plan(paths[best], drone_id))

    def format_output(self) -> str:
        """Return one line per turn, listing the moves made during it."""
        return "\n".join(
            " ".join(self.moves[turn])
            for turn in range(1, self.turns + 1)
            if turn in self.moves
        )

    def _plan(self, path: List[Zone], drone_id: Optional[int] = None) -> int:
        """Walk a drone along a path, waiting whenever a slot is taken.

        Return the turn it lands on the end zone. Given a drone id, the trip
        is also booked in the reservation table and printed as moves;
        otherwise the walk is only a trial and changes nothing.
        """
        turn = 0
        for previous, zone in zip(path, path[1:]):
            link = self.graph.get_connection(previous, zone)
            if link is None:
                raise SimulationError(
                    f"no connection between '{previous.name}'"
                    f" and '{zone.name}'")
            cost = zone.zone_type.mvt_cost()
            departure = turn
            while not self._fits(previous, zone, link, turn, departure, cost):
                departure += 1
                if departure - turn > self.MAX_WAIT:
                    raise SimulationError(
                        f"a drone stays blocked before zone '{zone.name}'")
            if drone_id is not None:
                self._book(drone_id, previous, zone, link, turn,
                           departure, cost)
            turn = departure + cost
        return turn

    def _fits(self, previous: Zone, zone: Zone, link: Connection,
              turn: int, departure: int, cost: int) -> bool:
        """Return whether one move has room in the reservation table."""
        return (
            all(self.reservation.can_enter_zone(previous, waited)
                for waited in range(turn + 1, departure + 1))
            and all(self.reservation.can_use_connection(link, flying)
                    for flying in range(departure + 1, departure + cost + 1))
            and self.reservation.can_enter_zone(zone, departure + cost)
        )

    def _book(self, drone_id: int, previous: Zone, zone: Zone,
              link: Connection, turn: int, departure: int, cost: int) -> None:
        """Book one move: the wait, the flight, then the landing."""
        for waited in range(turn + 1, departure + 1):
            self.reservation.reserve_zone(previous, waited)
        for flying in range(departure + 1, departure + cost + 1):
            self.reservation.reserve_connection(link, flying)
        self.reservation.reserve_zone(zone, departure + cost)
        for flying in range(departure + 1, departure + cost):
            self.moves.setdefault(flying, []).append(
                f"D{drone_id}-{self.reservation.connection_name(link)}")
        self.moves.setdefault(departure + cost, []).append(
            f"D{drone_id}-{zone.name}")
