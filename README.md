*This project has been created as part of the 42 curriculum by hbouchen.*

# Fly-in

## Description

Fly-in is a drone routing system. Given a map describing a network of
connected zones, a start zone, an end zone and a fleet of drones, the program
computes how to move every drone from the start to the end in as few
simulation turns as possible, then prints the movement of the fleet turn by
turn.

The difficulty is not finding *a* route — it is moving many drones at once
without ever breaking the rules of the map:

- a zone holds at most `max_drones` drones on the same turn (default 1), and
  a connection carries at most `max_link_capacity` drones at once (default 1);
- the start and end zones are the only ones with no capacity limit;
- entering a `restricted` zone takes 2 turns instead of 1, and a drone in
  transit toward one occupies the connection and **must** land on the next
  turn — it cannot wait in mid-air for the zone to free up;
- a `blocked` zone can never be entered or crossed;
- drones move simultaneously, so the whole fleet has to be scheduled
  together rather than one drone at a time.

The score of a solution is the total number of turns needed to deliver every
drone. No graph library is used: the parser, the search and the scheduler are
all written from scratch, the code is fully object-oriented and fully typed.

## Instructions

The project targets **Python 3.10+** and uses [uv](https://docs.astral.sh/uv/)
for dependency management. Everything goes through the `Makefile`:

```sh
make install                              # create the venv and install deps
make run                                  # run the default map
make run MAP=maps/hard/02_capacity_hell.txt   # run any other map
make debug MAP=maps/easy/02_simple_fork.txt   # run under pdb
make lint                                 # flake8 + mypy
make lint-strict                          # flake8 + mypy --strict
make clean                                # remove caches
```

Or directly, once the dependencies are installed:

```sh
python main.py <map_file>
```

The only runtime dependency is `pydantic`, used by the data models for
validation. `flake8` and `mypy` are development dependencies.

## Usage example

Input — `maps/easy/02_simple_fork.txt`:

```
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

Expected output:

```
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

One line per turn, one `D<id>-<destination>` token per drone that moved.
`junction` accepts 2 drones and the `start-junction` link carries 2, so the
fleet leaves in pairs; the two branches are then used in parallel, one drone
each, and the whole fleet is delivered in 4 turns.

A drone flying toward a `restricted` zone prints the **connection** it is
crossing instead of a zone, for the turn it spends in transit:

```
D1-fast_junction D2-start-slow_path1     <- D2 is in flight on start-slow_path1
D1-fast_path D2-slow_path1 ...           <- D2 lands one turn later
```

## Algorithm choices and implementation strategy

The program is split into four steps, one class each.

### 1. Parsing — `parser.py`, `models.py`

`MapParser` reads the file line by line and builds a `Graph` of `Zone` and
`Connection` objects. Every rule of the format is checked while parsing
(unknown zone type, duplicate name, duplicate connection, non-positive
capacity, connection to an undefined zone, missing `nb_drones`, missing start
or end) and any violation raises a `ParsingError` carrying the line number
and the cause. The models are `pydantic` classes, so the invariants that are
not syntactic — a connection joining a zone to itself, a start zone equal to
the end zone, a blocked start or end — are validated by the models themselves
rather than scattered through the parser.

### 2. Searching — `pathfinder.py`

`PathFinder.dijkstra` runs a Dijkstra search where the weight of an edge is
the movement cost of the zone it leads into (1 for `normal` and `priority`,
2 for `restricted`), and where `blocked` zones are simply never returned as
neighbours. Dijkstra rather than BFS, because the map has weighted moves and
BFS would happily choose a `restricted` shortcut that actually costs twice as
much.

`find_k_shortest_paths` then produces a set of *candidate* routes rather than
a single one, because one route can never keep a whole fleet busy. It calls
Dijkstra repeatedly, each time adding a penalty to the zones used by the path
it just found, so the next search is pushed toward a different part of the
graph. The candidates may overlap — on most maps they have to, since every
route goes through the same few bottlenecks — and that is fine: overlap is
handled by the scheduler, not by the search.

### 3. Booking — `reservation.py`

`Reservation` is a turn-indexed booking table. It counts, for every turn, how
many drones sit in each zone (`_zone_counts`) and how many fly over each
connection (`_connection_counts`), and answers four questions:
`can_enter_zone`, `can_use_connection`, `reserve_zone`, `reserve_connection`.
The start and end zones return `True` immediately since the subject exempts
them from any limit.

This is the piece that makes the whole thing work. Capacity is not a property
of a zone, it is a property of *a zone at a given turn* — `bottleneck2` being
full at turn 7 says nothing about turn 8 — so the table is keyed by
`(name, turn)`.

### 4. Scheduling — `simulation.py`

`Simulation` plans the drones one after the other. For each drone:

1. it walks the drone along **every** candidate path without booking
   anything, and records the turn it would land on;
2. it keeps the path that delivers it the earliest, breaking ties toward the
   path currently carrying the fewest drones;
3. it walks the winning path a second time, this time booking every zone and
   connection the drone will use.

A single walk (`_plan`) is a loop over the pairs of consecutive zones of the
path. For each move it asks the reservation table whether the whole move
fits — the turns spent waiting in the current zone, the turns spent on the
connection, and the landing turn in the destination zone. If it does not fit,
the departure is delayed by one turn and the question is asked again. The
drone therefore *waits in a zone* rather than on a connection, which is
exactly the constraint the subject puts on multi-turn moves.

Two consequences are worth stating, because they are what removes most of the
usual difficulty of this project:

- **Collisions are impossible by construction.** A drone only commits to a
  move that the table has already accepted, so no capacity can ever be
  exceeded and no conflict resolution code is needed.
- **Deadlocks are impossible by construction.** Each drone is given a
  complete, timed itinerary before the next one is planned, so drones never
  negotiate at runtime and can never block each other in a cycle. A drone
  that cannot be scheduled at all raises a `SimulationError` instead of
  looping forever.

The tie-breaking rule in step 2 is what spreads the fleet. Without it, when
several paths share the same final bottleneck they all return the same
arrival turn, and the fleet funnels down whichever path happens to be first
in the list. Since load only decides between paths that deliver the drone on
the *same* turn, using it never makes a drone arrive later — it just leaves
more free slots for the drones planned after it.

**Complexity.** The search is `O(k · E log V)` for `k` candidates. The
scheduling is `O(D · k · L · W)` for `D` drones, paths of length `L` and at
most `W` turns of waiting per move; every capacity question is a dictionary
lookup, so the constant is small. Memory is `O(T)` bookings for a run of `T`
total turns — the table only stores slots that were actually taken, never a
full turn × zone matrix.

## Visual representation

`display.py` colors the simulation output. Every destination printed on a
turn line is wrapped in the ANSI color declared for that zone in the map file
(`[color=blue]`, `[color=red]`, …); a drone in transit toward a `restricted`
zone prints a connection name, which is colored with the color of the
restricted zone it is flying to. Color names that are not recognised are
printed plainly, since the subject allows any single word as a color.

How it helps reading a run: on a map like `hard/03_ultimate_challenge.txt`,
15 drones spread over 4 routes produce dense lines of nearly identical zone
names. Colors turn that into something readable at a glance — the drones on
the `overflow` branch are orange, the ones in the priority corridor are cyan,
the ones landing are gold — so you can see the fleet split, queue at a
bottleneck and merge again without decoding the names one by one.

The text itself is never modified: the same tokens, in the same order, with
only escape codes added around the destination names. Colors are emitted only
when the output is a terminal, so redirecting to a file or piping to another
program yields the exact plain output the subject specifies.

## Performance

Turn counts on the provided maps, against the reference targets of the
subject:

| Map | Drones | Target | Result |
| --- | --- | --- | --- |
| `easy/01_linear_path` | 2 | ≤ 6 | **4** |
| `easy/02_simple_fork` | 4 | ≤ 8 | **4** |
| `easy/03_basic_capacity` | 4 | ≤ 6 | **4** |
| `medium/01_dead_end_trap` | 5 | ≤ 12 | **8** |
| `medium/02_circular_loop` | 6 | ≤ 15 | **15** |
| `medium/03_priority_puzzle` | 5 | ≤ 12 | **7** |
| `hard/01_maze_nightmare` | 8 | ≤ 30 | **13** |
| `hard/02_capacity_hell` | 12 | ≤ 35 | **16** |
| `hard/03_ultimate_challenge` | 15 | ≤ 45 | **26** |
| `challenger/01_the_impossible_dream` | 25 | record 45 | **44** |

Every target is met, and the challenger map is solved one turn under the
reference record.

## Project structure

```
main.py           entry point: parse, simulate, print
models.py         Zone, Connection, Graph, Drone, zone types (pydantic)
parser.py         map file parsing and error reporting
pathfinder.py     Dijkstra and the generation of candidate paths
reservation.py    turn-indexed booking table for zones and connections
simulation.py     path assignment and turn-by-turn scheduling
display.py        coloring of the output using the map colors
maps/             provided maps, by difficulty
docs/             the subject
```

## Resources

Documentation and references used:

- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
  and the [`heapq`](https://docs.python.org/3/library/heapq.html) module, for
  the weighted search over zone movement costs.
- [Cooperative Pathfinding, David Silver
  (AIIDE 2005)](https://cdn.aaai.org/AIIDE/2005/AIIDE05-020.pdf) — the paper
  that introduces the *reservation table* used here to schedule many agents
  over a shared graph without collisions.
- [Yen's k-shortest paths
  algorithm](https://en.wikipedia.org/wiki/Yen%27s_algorithm), as background
  for generating alternative routes; the implementation here uses a simpler
  penalty-based variant.
- [pydantic documentation](https://docs.pydantic.dev/) for the models and
  their validators.
- [mypy](https://mypy.readthedocs.io/) and
  [flake8](https://flake8.pycqa.org/) documentation for the typing and style
  requirements.
- [PEP 257](https://peps.python.org/pep-0257/) for the docstring conventions.

### Use of AI

An AI assistant (Claude) was used on this project. To be
precise about which parts:

- **Written by hand, without AI:** the map format parsing (`parser.py`), the
  data models (`models.py`), and the Dijkstra search and candidate path
  generation (`pathfinder.py`).
- **Written with AI assistance:** the reservation table (`reservation.py`),
  the scheduler (`simulation.py`), the output coloring (`display.py`), and
  the project tooling (`pyproject.toml`, `Makefile`). The design was
  discussed and revised several times before being accepted
- **Used for review:** the AI was asked to review the existing code
- Every part of the result was read, understood and tested before being kept,
  and the correctness of the output was verified against the rules of the
  subject on all ten provided maps.
