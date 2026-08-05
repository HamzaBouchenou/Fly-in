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


class HubRole(Enum):
    START = "start_hub"
    END = "end_hub"
    INTERMEDIATE = "hub"


class DroneState(Enum):
    WAITING = "waiting"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"


class Zone(BaseModel):
    """A single zone (node) in the drone network."""
    name: str = Field(...)
    role: HubRole = Field(...)
    x: int = Field(...)
    y: int = Field(...)
    zone_type: ZoneType = Field(default=ZoneType.NORMAL)
    color: Optional[str] = Field(default=None)
    max_drones: int = Field(default=1, ge=1)


class Connection(BaseModel):
    zone_a: Zone = Field(...)
    zone_b: Zone = Field(...)
    max_link_capacity: int = Field(default=1, ge=1)

    def get_connected_zone(self, zone: Zone) -> Optional[Zone]:
        """Return the zone connected to the given zone by this connection."""
        if zone == self.zone_a:
            return self.zone_b
        elif zone == self.zone_b:
            return self.zone_a
        return None

    @model_validator(mode="after")
    def validate_connection(self) -> "Connection":
        if self.zone_a == self.zone_b:
            raise ValueError("Connection cannot connect a zone to itself.")
        return self


class Graph(BaseModel):
    nb_drones: int = Field(default=0, ge=0)
    start_zone: Zone
    end_zone: Zone
    zones: Dict[str, Zone]
    connections: List[Connection]

    def get_zone(self, name: str) -> Optional[Zone]:
        """Return the zone with the given name, or None if not found."""
        return self.zones.get(name)


class Drone(BaseModel):
    drone_id: int = Field(ge=1)
    position: Optional[Zone] = Field(default=None)
    path: List[Zone] = Field(default_factory=list)
    state: DroneState = Field(default=DroneState.WAITING)
    in_transit_connection: Optional[Connection] = Field(default=None)
    arrival_turn: Optional[int] = Field(default=None)
