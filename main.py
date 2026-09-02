import sys
from display import Display
from parser import MapParser, ParsingError
from simulation import Simulation, SimulationError


def main() -> int:
    """Parse a map, run the simulation and print the turn-by-turn output.

    Returns:
        The process exit code (0 on success, 1 on failure).
    """

    if len(sys.argv) != 2:
        print("Usage: python main.py <map_file>", file=sys.stderr)
        return 1

    map_file = sys.argv[1]

    try:
        graph = MapParser().parse_map(map_file)
    except ParsingError as e:
        print(f"parsing error: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"Error: Cannot read file (Not Found) '{map_file}'",
              file=sys.stderr)
        return 1
    try:
        simulation = Simulation(graph)
        simulation.run()
    except SimulationError as e:
        print(f"Simulation error: {e}", file=sys.stderr)
        return 1
    output = simulation.format_output()
    if output:
        print(Display(graph).colorize(output))

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("EXIT....")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
