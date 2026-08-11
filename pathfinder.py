from models import Graph, Zone, ZoneType
import heapq
from typing import List, Dict
import math


class PathFinder:

    def dijkstra(self, graph: Graph) -> list[Zone] | None:
        path: List = []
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
                return (PathFinder.build_path(
                    parents, graph.start_zone, graph.end_zone))

            valid_neighbors = [n for n in graph.get_neighbors(curr_zone)
                               if n not in visited]
            has_priority = any(n.zone_type == "priority"
                               for n in valid_neighbors)

            for neighbor in valid_neighbors:
                if has_priority and neighbor.zone_type != "priority":
                    continue

                new_cost = curr_cost + neighbors
                


            



        
        

    def path_cost(self, path: list[Zone]) -> int:
        return sum(zone.zone_type.mvt_cost() for zone in path)


