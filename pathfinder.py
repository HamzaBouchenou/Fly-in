from models import Graph, Zone, ZoneType
import heapq
from typing import List, Dict
import math


class PathFinder:

    def dijkstra(self, graph: Graph) -> list[Zone] | None:
        heap: List[tuple[float, Zone]] = []
        parents: Dict[Zone, Zone] = {}
        visited: set[Zone] = set()
        costs: dict = {
            zone: math.inf for zone in graph.zones.values
        }

        costs[graph.start_zone] = 0
        heapq.heappush(heap, (0, graph.start_zone))

        while heap:
            curr_cost, curr_zone = heapq.heappop(heap)
            if curr_zone in visited:
                continue
            visited.add(curr_zone)

            if curr_zone == graph.end_zone:
                return (PathFinder._build_path(
                    parents, graph.start_zone, graph.end_zone))

            valid_neighbors = [n for n in graph.get_neighbors(curr_zone)
                               if n not in visited]
            has_priority = any(n.zone_type == ZoneType.PRIORITY
                               for n in valid_neighbors)

            for neighbor in valid_neighbors:
                if has_priority and neighbor.zone_type != ZoneType.PRIORITY:
                    continue

                new_cost = curr_cost + neighbor.zone_type.mvt_cost()
                if new_cost < costs[neighbor]:
                    costs[neighbor] = new_cost
                    parents[neighbor] = curr_zone
                    heapq.heappush(heap, (new_cost, neighbor))

        raise ValueError("No path found from start to end ")

    def _build_path(
            parents: Dict[Zone, Zone],
            start: Zone,
            end: Zone
    ) -> List[Zone]:
        path: List[Zone] = []

        curr = end

        while curr != start:
            path.append(curr)
            curr = parents[curr]

        path.append(start)
        path.reverse()

        return path

    def path_cost(self, path: list[Zone]) -> int:
        return sum(zone.zone_type.mvt_cost() for zone in path)
