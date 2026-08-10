from pydantic import BaseModel, Field, model_validator
from models import Zone, Connection, Graph, ZoneType
import re


class ParsingError(Exception):
    """Custom exception for parsing errors."""


class MapParser:
    def _parse_metadata(self, text: str) -> dict[str, str]:
        """Parse the metadata section of the map file."""
        metadata: dict[str, str] = {}
        bracket_match = re.search(r'\[(.*?)\]', text)
        if bracket_match:
            meta_str = bracket_match.group(1)
            for item in meta_str.split():
                if '=' not in item:
                    raise ParsingError(
                        f"Invalid metadata"
                        f"'{item}' (Expected key=value)"
                    )
                key, value = item.split('=', 1)
                if not key or not value:
                    raise ParsingError(f"Malformed metadata: '{item}'")
                metadata[key.strip()] = value.strip()
        return metadata

    def _parse_zone(self, prefix: str, rest: str) -> Zone:
        """Parse a line defining a zone."""

        bracket_metadata = self._parse_metadata(rest)
        rest_no_brackets = re.sub(r'\[.*?\]', '', rest).strip()

        parts = rest_no_brackets.split()
        if len(parts) != 3:
            raise ParsingError(
                f"Invalid zone definition:"
                f"(Expected {prefix} <name> <x> <y> [metadata])"
            )
        name = parts[0]
        if '-' in name or ' ' in name:
            raise ParsingError(
                f"Zone name: '{name}' must not contain dashes or spaces."
            )
        try:
            x = int(parts[1])
            y = int(parts[2])
        except ValueError:
            raise ParsingError(
                f"Invalid coordinates for zone '{name}':"
                f" x and y must be integers."
            )
        zone_type_str = bracket_metadata.get('zone', 'normal')
        try:
            zone_type = ZoneType(zone_type_str)
        except ValueError:
            raise ParsingError(
                f"Invalid zone type '{zone_type_str}'."
                f" Valid types are: {[z.value for z in ZoneType]}"
            )
        try:
            max_drones = int(bracket_metadata.get('max_drones', 1))
            if max_drones <= 0:
                raise ValueError()
        except ValueError:
            raise ParsingError("max_drones must be a positive integer.")

        color = bracket_metadata.get('color', None)
        return Zone(
            name=name,
            x=x,
            y=y,
            zone_type=zone_type,
            color=color,
            max_drones=max_drones
        )

    def _parse_connection(self, rest: str, graph: Graph) -> Connection:
        """Parse a line defining a connection."""
        bracket_metadata = self._parse_metadata(rest)
        rest_no_brackets = re.sub(r'\[.*?\]', '', rest).strip()

        parts = rest_no_brackets.split('-')
        if len(parts) != 2:
            raise ParsingError(
                "Connection must be defined as 'zone_a - zone_b [metadata]'."
            )
        name_1, name_2 = parts[0].strip(), parts[1].strip()

        zone_a = graph.get_zone(name_1)
        zone_b = graph.get_zone(name_2)

        if not zone_a or not zone_b:
            raise ParsingError(
                "One or both zones in connection are undefined."
            )

        try:
            capacity = int(bracket_metadata.get('max_link_capacity', 1))
            if capacity <= 0:
                raise ValueError()
        except ValueError:
            raise ParsingError("max_link_capacity must be a positive integer.")

        return Connection(
            zone_a=zone_a,
            zone_b=zone_b,
            max_link_capacity=capacity
        )

    def parse_map(self, filepath: str):
        """Parse a map file and return the whole graph"""

        graph = Graph()
        seen_connections: set[frozenset[str]] = set()
        number_line_read = 0

        try:
            with open(filepath, 'r') as f:
                lines = f.readlines()
        except FileNotFoundError:
            raise ParsingError(f"Error: file '{filepath}' not found")
        except PermissionError:
            raise ParsingError(f"Error: permission denied for '{filepath}'")

        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            if line.startswith("#") or not line:
                continue
            number_line_read += 1
            if line.startswith('nb_drones:'):
                if number_line_read != 1:
                    raise ParsingError(
                        "number of drones must be defined on the first line")
                value = line.split(":", 1)[1].strip()
                try:
                    nb = int(value)
                    if nb <= 0:
                        raise ValueError()
                except ValueError:
                    raise ParsingError(
                        f"Line {line_num}: "
                        "nb_drones must be a positive integer"
                    )
                graph.nb_drones = nb
            


            
            
            



