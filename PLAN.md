# EROS implementation plan

This is the agreed approach for the CSC8202 EROS project: one simple algorithm for each requirement in the brief, with a baseline only where the experiment (M4) needs one. The brief marks coverage and justification, so a simple method that is well explained scores better than a complex one that is half finished.

Brief: `../brief/CSC8202 Algorithms, Complexity and Data   Structures - exam.pdf`. Plan written 2026-12-14.

## The brief at a glance

| Milestone | Marks | What it asks for |
|---|---|---|
| M1 Problem analysis and architecture | 20 | Analysis of the problem (10) and a modular design (10) |
| M2 Implementation | 30 | Six components, i to vi (20), plus complexity annotations, code quality and run instructions (10) |
| M3 Complexity analysis | 20 | Cases, space, comparisons, recurrences, O/Ω/Θ, exact vs heuristic, scalability |
| M4 Experimental evaluation | 20 | At least one component measured against a baseline, at several input sizes |
| M5 Critical reflection | 10 | Strengths and weaknesses, practical challenges, ethics, recommendations, uses in Uganda |

Part A of the brief also asks the system to use these paradigms where appropriate: divide-and-conquer, greedy, dynamic programming and backtracking, plus randomised and parallel techniques. The design below uses each of them once.

## Design

| Brief item | Simple choice | Complexity |
|---|---|---|
| M2(i) graph | A plain dict of dicts built from `kb.json`: `adj[u][v] = {"time", "distance", "open"}`. The NetworkX graph stays only for drawing the map | Θ(V+E) space; an adjacency matrix would need Θ(V²) |
| M2(ii) routing | Dijkstra with `heapq`, skipping closed roads | O((V+E) log V) time, O(V+E) space |
| M2(iii) route updates | When a road closes, set `open = False` and re-run Dijkstra for the active routes. BFS lists the locations that are now cut off | BFS Θ(V+E) |
| M2(iv) prioritisation | Score = severity + people affected + waiting time. Rank open incidents with our own merge sort (divide-and-conquer) | T(n) = 2T(n/2) + Θ(n), so Θ(n log n) in every case; Θ(n) extra space |
| M2(iv) allocation | Greedy: highest priority first, send the nearest available unit of the right type by road. One Dijkstra run from the incident gives every unit's travel time | O(I·(V+E) log V) for I incidents |
| M2(v) hard planning | Supply delivery from a depot to k incidents. Exact: backtracking over visiting orders, abandoning any partial route already worse than the best found. Heuristic: nearest neighbour | Backtracking T(k) = k·T(k−1) + O(k), so O(k!) worst case. Nearest neighbour O(k²). Distance matrix from k Dijkstra runs |
| Part A dynamic programming (optional) | 0/1 knapsack to load a truck with supplies | Θ(n·W) time, pseudo-polynomial |
| Part A.5 uncertainty | Monte Carlo: multiply each road's time by a random factor, re-run Dijkstra N times, report mean and 90th-percentile arrival time. An incomplete report gets the default severity for its incident type and is marked "estimated" | O(N·(V+E) log V); sampling error falls as 1/√N |
| M2(vi) parallel | `multiprocessing.Pool.map` over a batch of route requests or Monte Carlo runs, timed with 1, 2 and 4 processes | Speedup limited by Amdahl's law and process start-up cost |
| M4 experiment | Dijkstra vs Floyd–Warshall on generated graphs of increasing size, with and without a road closure | Θ((V+E) log V) per query vs Θ(V³) time and Θ(V²) space |

Approximation algorithms (M3 vi) are covered in writing only: the report explains that a 2-approximation exists for this kind of routing and why we chose a heuristic.

## Left out, as future work for M5

A*, k-d tree, Hungarian algorithm, Held–Karp, branch-and-bound, 2-opt, MST approximation, a route cache indexed by road, an event-driven simulation, versioned heaps and merging duplicate reports.

## Data

`data/kb.json` is semi-synthetic: real town names, approximate coordinates, invented facilities, and estimated distances and travel times. The report must label it as synthetic and explain how it was made. It currently holds 39 locations, 47 road segments (3 closed) and 23 resource records.

Still to add or fix:

- An `incident` list with 5 to 10 entries: type, severity, people affected, location, report time. `incident_resource_requirement` already refers to incidents I01 to I05, which do not exist yet.
- The `incident_type` records use `if_name`; rename it to `it_name` to match the other tables.
- Response units need no data change: expand the resource counts into individual units in code ("3 ambulances at L02" becomes three units).
- For the knapsack, if included: a small table of item weights and values, and a truck capacity.
- For M4: a graph generator with a fixed seed (n random points, each joined to its 3 nearest neighbours), documented as the generation procedure.

## Code layout

All algorithm code lives in `src/`. The notebook only calls it and shows results. `multiprocessing` needs its worker functions in a module, pytest can only test functions in modules, and the brief asks for modular code.

| Module | Contents |
|---|---|
| `src/knowledge_base.py` | Loads `kb.json` (exists) |
| `src/network_map.py` | Draws the map (exists) |
| `src/graph.py` | Builds the adjacency dict |
| `src/routing.py` | Dijkstra, closures, BFS |
| `src/prioritisation.py` | Score and merge sort |
| `src/allocation.py` | Units from counts, greedy dispatch |
| `src/planning.py` | Backtracking, nearest neighbour, optional knapsack |
| `src/uncertainty.py` | Monte Carlo travel times, defaults for incomplete reports |
| `src/parallel.py` | Process pool runs and timings |
| `src/generator.py` | Synthetic graphs for M4 |
| `tests/` | pytest checks; NetworkX can act as the reference answer (our Dijkstra should match `nx.dijkstra_path_length`) |

## Notebook structure

Use `#` for the title and `##` for each section. VS Code builds a clickable table of contents from these in the Outline panel.

| # | Section | Module | What the cells show | Brief |
|---|---|---|---|---|
| 0 | Setup | | `autoreload`, installs, imports | |
| 1 | Data | `knowledge_base.py` | Locations and incidents tables; a note on how the synthetic data was made | Part A, M4(i) |
| 2 | Road network | `graph.py` | Adjacency dict and the map | M2(i) |
| 3 | Routing | `routing.py` | Dijkstra from a station to an incident: path and travel time | M2(ii) |
| 4 | Road closures | `routing.py` | Close a road, re-route, list cut-off areas | M2(iii) |
| 5 | Incident prioritisation | `prioritisation.py` | Ranked incident table | M2(iv) |
| 6 | Resource allocation | `allocation.py` | Incident, assigned unit and travel time | M2(iv) |
| 7 | Supply delivery | `planning.py` | Backtracking vs nearest neighbour: route, cost, run time | M2(v) |
| 8 | Uncertainty | `uncertainty.py` | Histogram of arrival times with mean and 90th percentile | Part A.5 |
| 9 | Parallel processing | `parallel.py` | Run time and speedup with 1, 2 and 4 processes | M2(vi) |
| 10 | Experiments | `generator.py` | Dijkstra vs Floyd–Warshall table and log-log plot | M4 |
| 11 | Complexity summary | | Time and space of every component in one table | M2, M3 |

The existing Data, Road network and Map cells move into sections 1 and 2.

Each section follows the same three cells:

1. Markdown: what the component does, why this algorithm, its complexity, in two or three sentences.
2. Code: import from `src/` and call it on the `kb.json` data, for example `route, time = dijkstra(adj, "L04", "L09")`.
3. Output: a table, a printed route or a plot.

The outputs double as the sample inputs and outputs that M2 asks for, and the markdown cells become first drafts of report paragraphs. After Setup and Data, no section should depend on cells further down; check with Restart, then Run All, before each milestone review. Each group member can own a few sections and their modules, which also shows individual contribution.

## Experiment plan (M4)

- Objective: show how Dijkstra and Floyd–Warshall scale, and what a road closure costs each of them.
- Data: generated graphs from 100 nodes up to about 20,000; Floyd–Warshall only up to a few hundred nodes, since it is Θ(V³) in pure Python.
- Scenarios: a single route query; recomputation after closing one road.
- Baseline: Floyd–Warshall, which precomputes every pair.
- Measures: run time (median of repeated runs) and peak memory (`tracemalloc`).
- Presentation: a table and a log-log plot; compare the fitted slopes with the exponents from M3.
- Threats to validity: synthetic graphs are not real roads, Python timings are noisy, and one machine's results may not generalise.

## Checklist for the written parts

M1, problem analysis:

- [ ] Inputs, outputs, constraints and stakeholders
- [ ] Main challenges: dynamic shortest paths, prioritisation, allocation, multi-stop routing
- [ ] Limits of Dijkstra, Floyd–Warshall, exhaustive search and classical optimisation methods
- [ ] Which components are NP-hard (multi-stop routing, constrained allocation) and why
- [ ] Why the system combines several paradigms

M1, architecture:

- [ ] Data model and structures for the road network, incidents, response units and resource inventory
- [ ] Graph modules, the prioritisation and allocation module with its decision criteria, the planning module
- [ ] How uncertain or incomplete information is handled; the parallel processing design
- [ ] Architecture diagram, plus flowcharts or pseudocode

M2, efficiency and documentation:

- [ ] Time and space complexity annotated on every major data structure and function
- [ ] Clear names, modular code, comments, error handling
- [ ] Trade-offs between the exact and heuristic methods
- [ ] Run instructions with sample inputs and outputs

M3, complexity analysis:

- [ ] Best, average and worst case for the main algorithms
- [ ] Space complexity, and the effect of the number of locations, roads, incidents and units
- [ ] Comparisons: Dijkstra vs A*, exhaustive search vs heuristic routing, adjacency list vs matrix
- [ ] Recurrences and their solutions (merge sort, backtracking)
- [ ] O, Ω and Θ with justification
- [ ] Exact vs approximation vs heuristic: solution quality against cost
- [ ] Scalability limits, and how parallelism and data structure choices affect performance

M5, reflection:

- [ ] Strengths and weaknesses of the design
- [ ] Practical challenges: incomplete or wrong data, communication delays, road disruptions, resource shortages, hardware limits
- [ ] Ethics: fair prioritisation, transparent allocation decisions, protection of location and incident data
- [ ] Recommendations on efficiency, scalability, reliability and fault tolerance
- [ ] Uses in Uganda, and extension to other emergency contexts

Submission:

- [ ] Report with all five milestones clearly marked: Trebuchet MS 12 pt, 1.5 spacing, justified, IEEE or Harvard references, on the UCU electronic answer booklet
- [ ] Source code or GitHub/Colab link, with run instructions
- [ ] Dataset, or the synthetic data generation procedure
- [ ] Experimental results with tables, graphs and interpretation
