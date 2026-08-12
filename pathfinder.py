from models import Graph, Zone
import heapq
from typing import List, Dict
import math


class PathFinder:

    def dijkstra(self, graph: Graph) -> list[Zone] | None:
        heap: List[tuple[float, Zone]] = []
        parents: Dict[str, Zone] = {}
        visited: set[str] = set()
        costs: Dict[str, float] = {
            name: math.inf for name in graph.zones
        }

        costs[graph.start_zone.name] = 0
        heapq.heappush(heap, (0, graph.start_zone))

        while heap:
            curr_cost, curr_zone = heapq.heappop(heap)
            if curr_zone.name in visited:
                continue
            visited.add(curr_zone.name)

            if curr_zone == graph.end_zone:
                return (PathFinder._build_path(
                    parents, graph.start_zone, graph.end_zone))

            valid_neighbors = [n for n in graph.get_neighbors(curr_zone)
                               if n.name not in visited]

            for neighbor in valid_neighbors:
                new_cost = curr_cost + neighbor.zone_type.mvt_cost()
                if new_cost < costs[neighbor.name]:
                    costs[neighbor.name] = new_cost
                    parents[neighbor.name] = curr_zone
                    heapq.heappush(heap, (new_cost, neighbor))

        raise ValueError("No path found from start to end ")

    @staticmethod
    def _build_path(
            parents: Dict[str, Zone],
            start: Zone,
            end: Zone
    ) -> List[Zone]:
        path: List[Zone] = []
        curr = end

        while curr != start:
            path.append(curr)
            curr = parents[curr.name]

        path.append(start)
        path.reverse()

        return path

    def path_cost(self, path: list[Zone]) -> int:
        return sum(zone.zone_type.mvt_cost() for zone in path)
