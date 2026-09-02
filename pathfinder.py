from models import Graph, Zone
import heapq
from typing import List, Dict, Optional
import math


class PathFinder:

    def dijkstra(
            self,
            graph: Graph,
            penalty: Optional[Dict[str, int]] = None
    ) -> Optional[List[Zone]]:
        heap: List[tuple[float, str, Zone]] = []
        parents: Dict[str, Zone] = {}
        visited: set[str] = set()
        costs: Dict[str, float] = {
            name: math.inf for name in graph.zones
        }
        penalty = penalty or {}
        costs[graph.start_zone.name] = 0
        heapq.heappush(heap, (0, graph.start_zone.name, graph.start_zone))

        while heap:
            curr_cost, _, curr_zone = heapq.heappop(heap)
            if curr_zone.name in visited:
                continue
            visited.add(curr_zone.name)

            if curr_zone == graph.end_zone:
                return (PathFinder._build_path(
                    parents, graph.start_zone, graph.end_zone))

            valid_neighbors = [n for n in graph.get_neighbors(curr_zone)
                               if n.name not in visited]

            for neighbor in valid_neighbors:
                extra = penalty.get(neighbor.name, 0)
                new_cost = curr_cost + neighbor.zone_type.mvt_cost() + extra
                if new_cost < costs[neighbor.name]:
                    costs[neighbor.name] = new_cost
                    parents[neighbor.name] = curr_zone
                    heapq.heappush(heap, (new_cost, neighbor.name, neighbor))

        return None

    def find_k_shortest_paths(self, graph: Graph, k: int) -> List[List[Zone]]:
        all_paths: List[List[Zone]] = []
        first_path = self.dijkstra(graph)
        if first_path is None:
            return []
        all_paths.append(first_path)

        penalty: Dict[str, int] = {}

        for _ in range(1, k):
            for zone in all_paths[-1][1:-1]:  # Exclude start and end zones
                penalty[zone.name] = penalty.get(zone.name, 0) + 3

            next_path = self.dijkstra(graph, penalty)
            if next_path is None or next_path in all_paths:
                break
            all_paths.append(next_path)

        return all_paths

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
