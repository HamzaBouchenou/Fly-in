from models import Zone, Connection, Graph, ZoneType
import re


class ParsingError(Exception):
    """Custom exception for parsing errors."""
    def __init__(self, line_num: int, message: str) -> None:
        super().__init__(f"Line {line_num}: {message}")
        self.line_num = line_num
        self.message = message


class MapParser:
    def _split_metadata(
            self,
            text: str,
            line_num: int) -> tuple[str, dict[str, str]]:
        """Split a line into its body and its trailing [metadata] block.

        Only a bracket block at the end of the line is metadata, so a zone
        name may itself contain brackets (e.g. '[start] 0 0 [color=green]').
        """
        metadata: dict[str, str] = {}
        bracket_match = re.search(r'(?:^|\s)\[([^\[\]]*)\]\s*$', text)
        if not bracket_match:
            return text.strip(), metadata
        for item in bracket_match.group(1).split():
            if '=' not in item:
                raise ParsingError(
                    line_num,
                    f"Invalid metadata '{item}' (Expected key=value)"
                )
            key, value = item.split('=', 1)
            if not key or not value:
                raise ParsingError(
                    line_num, f"Malformed metadata: '{item}'")
            metadata[key.strip()] = value.strip()
        return text[:bracket_match.start()].strip(), metadata

    def _parse_zone(self, prefix: str, rest: str, line_num: int) -> Zone:
        """Parse a line defining a zone."""

        body, bracket_metadata = self._split_metadata(rest, line_num)

        parts = body.split()
        if len(parts) != 3:
            raise ParsingError(
                line_num,
                f"Invalid zone definition:"
                f" (Expected {prefix} <name> <x> <y> [metadata])"
            )
        name = parts[0]
        if '-' in name:
            raise ParsingError(
                line_num,
                f"Zone name: '{name}' must not contain dashes or spaces."
            )
        try:
            x = int(parts[1])
            y = int(parts[2])
        except ValueError:
            raise ParsingError(
                line_num,
                f"Invalid coordinates for zone '{name}':"
                f" x and y must be integers."
            )
        color = bracket_metadata.get('color', None)
        if prefix in ('start_hub', 'end_hub'):
            if bracket_metadata.get('zone') == ZoneType.BLOCKED.value:
                raise ParsingError(
                    line_num,
                    f"{prefix} zone '{name}' must not be blocked."
                )
            return Zone(name=name, x=x, y=y, color=color)

        zone_type_str = bracket_metadata.get('zone', 'normal')
        try:
            zone_type = ZoneType(zone_type_str)
        except ValueError:
            raise ParsingError(
                line_num,
                f"Invalid zone type '{zone_type_str}'."
                f" Valid types are: {[z.value for z in ZoneType]}"
            )
        try:
            max_drones = int(bracket_metadata.get('max_drones', 1))
            if max_drones <= 0:
                raise ValueError()
        except ValueError:
            raise ParsingError(
                line_num,
                "max_drones must be a positive integer."
            )

        return Zone(
            name=name,
            x=x,
            y=y,
            zone_type=zone_type,
            color=color,
            max_drones=max_drones
        )

    def _register_zone(
            self,
            zones: dict[str, Zone],
            zone: Zone,
            line_num: int) -> None:
        """Store a parsed zone, rejecting duplicate names or coordinates."""
        if zone.name in zones:
            raise ParsingError(
                line_num,
                f"Duplicate zone name '{zone.name}'"
            )
        for other in zones.values():
            if (other.x, other.y) == (zone.x, zone.y):
                raise ParsingError(
                    line_num,
                    f"Duplicate coordinates ({zone.x} {zone.y}) for zone"
                    f" '{zone.name}': already used by '{other.name}'"
                )
        zones[zone.name] = zone

    def _parse_connection(
            self,
            rest: str,
            line_num: int,
            zones: dict[str, Zone]) -> Connection:
        """Parse a line defining a connection."""
        body, bracket_metadata = self._split_metadata(rest, line_num)

        match = re.fullmatch(r'([^\s-]+)-([^\s-]+)', body)
        if not match:
            raise ParsingError(
                line_num,
                "Connection must be defined as 'zone_a-zone_b [metadata]'"
                " (no spaces around the dash)."
            )
        name_1, name_2 = match.group(1), match.group(2)

        zone_a = zones.get(name_1)
        zone_b = zones.get(name_2)

        if not zone_a or not zone_b:
            raise ParsingError(
                line_num,
                "One or both zones in connection are undefined."
            )

        try:
            capacity = int(bracket_metadata.get('max_link_capacity', 1))
            if capacity <= 0:
                raise ValueError()
        except ValueError:
            raise ParsingError(
                line_num,
                "max_link_capacity must be a positive integer."
            )

        return Connection(
            zone_a=zone_a,
            zone_b=zone_b,
            max_link_capacity=capacity
        )

    def parse_map(self, filepath: str) -> Graph:
        """Parse a map file and return the whole graph"""

        nb_drones: int | None = None
        start_zone: Zone | None = None
        end_zone: Zone | None = None
        zones: dict[str, Zone] = {}
        connections: list[Connection] = []
        seen_connections: set[frozenset[str]] = set()
        number_line_read = 0

        with open(filepath, 'r') as f:
            lines = f.readlines()

        for line_num, line in enumerate(lines, start=1):
            line = line.split('#', 1)[0].strip()
            if not line:
                continue
            number_line_read += 1
            if line.startswith('nb_drones:'):
                if nb_drones is not None:
                    raise ParsingError(
                        line_num,
                        "Duplicate nb_drones definition"
                    )
                if number_line_read != 1:
                    raise ParsingError(
                        line_num,
                        "number of drones must be defined on the first line"
                    )
                value = line[len('nb_drones:'):].strip()
                try:
                    nb_drones = int(value)
                    if nb_drones <= 0:
                        raise ValueError()
                except ValueError:
                    raise ParsingError(
                        line_num,
                        "nb_drones must be a positive integer"
                    )

            elif line.startswith('start_hub:'):
                if start_zone is not None:
                    raise ParsingError(
                        line_num,
                        "Duplicate start_hub definition"
                    )
                rest = line[len('start_hub:'):].strip()
                start_zone = self._parse_zone('start_hub', rest, line_num)
                self._register_zone(zones, start_zone, line_num)

            elif line.startswith('end_hub:'):
                if end_zone is not None:
                    raise ParsingError(
                        line_num,
                        "Duplicate end_hub definition"
                    )
                rest = line[len('end_hub:'):].strip()
                end_zone = self._parse_zone('end_hub', rest, line_num)
                self._register_zone(zones, end_zone, line_num)

            elif line.startswith('hub:'):
                rest = line[len('hub:'):].strip()
                zone = self._parse_zone('hub', rest, line_num)
                self._register_zone(zones, zone, line_num)

            elif line.startswith('connection:'):
                rest = line[len('connection:'):].strip()
                conn = self._parse_connection(rest, line_num, zones)
                conn_key = frozenset([conn.zone_a.name, conn.zone_b.name])
                if conn_key in seen_connections:
                    raise ParsingError(
                        line_num,
                        "Duplicate connection "
                        f"'{conn.zone_a.name}-{conn.zone_b.name}'"
                    )
                seen_connections.add(conn_key)
                connections.append(conn)
            else:
                raise ParsingError(
                    line_num,
                    f"Unknown line format: '{line}'"
                )
        if nb_drones is None:
            raise ParsingError(
                0,
                "nb_drones must be defined"
            )
        if start_zone is None:
            raise ParsingError(
                0,
                "There must be one start_hub defined, found 0"
            )
        if end_zone is None:
            raise ParsingError(
                0,
                "There must be one end_hub defined, found 0"
            )
        return Graph(
            nb_drones=nb_drones,
            start_zone=start_zone,
            end_zone=end_zone,
            zones=zones,
            connections=connections
        )
