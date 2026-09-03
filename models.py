from enum import Enum
from typing import Optional, List, Dict
from pydantic import BaseModel, Field, model_validator


class ZoneType(Enum):
    """The four zone types allowed by the map format"""
    NORMAL = "normal"
    RESTRICTED = "restricted"
    PRIORITY = "priority"
    BLOCKED = "blocked"

    def mvt_cost(self) -> int:
        """Return the turn cost to move into a zone of this type."""
        if self is ZoneType.RESTRICTED:
            return 2
        return 1

    def is_accessible(self) -> bool:
        """Return whether a zone of this type is accessible to drones."""
        return self is not ZoneType.BLOCKED


class DroneState(Enum):
    WAITING = "waiting"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"


class Zone(BaseModel):
    """A single zone (node) in the drone network."""
    name: str = Field(...)
    x: int = Field(...)
    y: int = Field(...)
    zone_type: ZoneType = Field(default=ZoneType.NORMAL)
    color: Optional[str] = Field(default=None)
    max_drones: int = Field(default=1, ge=1)

    def __lt__(self, other: "Zone") -> bool:
        """Order zones for the pathfinding heap: on an equal cost, a
        priority zone comes before any other, then names decide."""
        mine = (self.zone_type is not ZoneType.PRIORITY, self.name)
        theirs = (other.zone_type is not ZoneType.PRIORITY, other.name)
        return mine < theirs


class Connection(BaseModel):
    zone_a: Zone = Field(...)
    zone_b: Zone = Field(...)
    max_link_capacity: int = Field(default=1, ge=1)

    def get_other(self, zone: Zone) -> "Zone":
        """Return the zone connected to the given zone by this connection."""
        if zone == self.zone_a:
            return self.zone_b
        return self.zone_a

    def touch(self, zone: Zone) -> bool:
        return zone == self.zone_a or zone == self.zone_b

    @model_validator(mode="after")
    def validate_connection(self) -> "Connection":
        if self.zone_a == self.zone_b:
            raise ValueError("Connection cannot connect a zone to itself.")
        return self


class Graph(BaseModel):
    nb_drones: int = Field(default=0, ge=0)
    start_zone: Zone = Field(...)
    end_zone: Zone = Field(...)
    zones: Dict[str, Zone] = Field(default_factory=dict)
    connections: List[Connection] = Field(default_factory=list)

    def get_zone(self, name: str) -> Optional[Zone]:
        """Return the zone with the given name, or None if not found."""
        return self.zones.get(name)

    def get_neighbors(self, zone: Zone) -> List[Zone]:
        "Return zones reachable from the given zone with connections"""
        neighbors: List[Zone] = []
        for conn in self.connections:
            if conn.touch(zone):
                other = conn.get_other(zone)
                if other.zone_type != ZoneType.BLOCKED:
                    neighbors.append(other)
        return neighbors

    def get_connection(
            self,
            zone_a: Zone,
            zone_b: Zone) -> Optional[Connection]:
        for conn in self.connections:
            if conn.touch(zone_a) and conn.touch(zone_b):
                return conn
        return None

    @model_validator(mode="after")
    def validate_start_end(self) -> "Graph":
        if self.start_zone.name == self.end_zone.name:
            raise ValueError(
                "start_zone and end_zone must be different zones.")
        if self.start_zone.name not in self.zones:
            raise ValueError(
                f"start_zone '{self.start_zone.name}' is not in zones.")
        if self.end_zone.name not in self.zones:
            raise ValueError(
                 f"end_zone '{self.end_zone.name}' is not in zones.")
        if not self.start_zone.zone_type.is_accessible():
            raise ValueError("start_zone cannot be a blocked zone.")
        if not self.end_zone.zone_type.is_accessible():
            raise ValueError("end_zone cannot be a blocked zone.")
        return self


class Drone(BaseModel):
    drone_id: int = Field(ge=1)
    position: Optional[Zone] = Field(default=None)
    path: List[Zone] = Field(default_factory=list)
    state: DroneState = Field(default=DroneState.WAITING)
    in_transit_connection: Optional[Connection] = Field(default=None)
    arrived: bool = Field(default=False)

    def is_in_transit(self) -> bool:
        return self.state is DroneState.IN_TRANSIT
