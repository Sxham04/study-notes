# Model and Algorithm Details

## 1. Road network

The city area is a 3 x 3 grid with 9 signalised junctions, J1 to J9, numbered row by row.
Each junction has 4 incoming approaches, so the network has 36 links.

| Item | Value | Note |
|---|---|---|
| Block length, rows | 0.29 km, 0.41 km | Unequal on purpose |
| Block length, columns | 0.34 km, 0.47 km | Unequal on purpose |
| Free-flow speed | 54 km/h | Urban arterial |
| Saturation flow | 0.5 veh/s (1800 veh/h) per approach | One effective lane |
| Lost time | 4 s after each phase | Amber plus all-red |
| Turning | 80 % straight, 10 % left, 10 % right | No U-turns |
| Simulation | 1800 s of demand plus 300 s clearance | 1 s time step |

External demand enters at the boundary. Base rates are 0.13, 0.11, 0.21 and 0.17 veh/s for
south-, north-, east- and west-bound traffic. Each entry link gets a fixed random factor
between 0.85 and 1.15. The east-west arterial is therefore the busiest direction.

## 2. Traffic dynamics

For link `a` at second `t`:

```text
queue[a] = queue[a] + arrivals[a]
served[a] = min(queue[a], saturation * green[a])
queue[a] = queue[a] - served[a]
```

Vehicles leaving link `a` split across downstream links using the routing matrix `R`:

```text
leaving[b] = sum over a of served[a] * R[a, b]
```

The platoon then disperses on its way to the next junction, using Robertson's model:

```text
delay[b] = 0.8 * free_flow_time[b]
F[b] = 1 / (1 + 0.35 * 0.8 * free_flow_time[b])
platoon[b] = platoon[b] + F[b] * (delayed_leaving[b] - platoon[b])
```

A vehicle counts as one stop when it arrives on red or joins an existing queue.

## 3. Chromosome

Each plan is a real-valued vector of 19 genes:

```text
[ cycle, split_1, offset_1, split_2, offset_2, ..., split_9, offset_9 ]
```

| Gene | Range | Decoding |
|---|---|---|
| cycle | 40 to 120 s | Rounded to whole seconds, shared by all junctions |
| split | 0 to 1 | N-S green = split x (cycle - 8), clipped so both greens are at least 10 s |
| offset | 0 to 1 | Offset = offset x cycle, rounded to whole seconds |

A shared cycle is essential. An earlier version gave every junction its own cycle. The relative
offsets then drifted over time and green-wave coordination could not form.

The decoding makes every chromosome feasible, so no penalty function is needed.

## 4. Objectives

All four objectives are minimised.

| Objective | Formula | Unit |
|---|---|---|
| Congestion | Mean over links of the peak queue on that link | vehicles |
| Waiting time | Total queued vehicle-seconds / vehicles entered | s/veh |
| Fuel | (0.00028 x wait + 0.012 x stops + 0.07 x km) x 1000 / vehicles entered | mL/veh |
| Pollution (NOx) | (0.0008 x wait + 0.06 x stops + 0.4 x km) / vehicles entered | g/veh |

Pollution uses NOx rather than CO2. CO2 is almost exactly proportional to fuel, so it would
repeat the fuel objective. `main.py` still reports CO2 as `2.31 kg/L x fuel`.

The fuel and NOx rates are order-of-magnitude assumptions chosen for this study. They are not
calibrated to a real fleet. Absolute values are therefore illustrative. Relative comparisons
between plans are the meaningful output. Calibrate the constants in `traffic.py` before any
real use.

## 5. NSGA-II

| Step | Method |
|---|---|
| Initialisation | Uniform random genes within bounds |
| Ranking | Fast non-dominated sorting |
| Diversity | Crowding distance |
| Selection | Binary tournament on rank, then crowding distance |
| Crossover | SBX, pair rate 0.9, gene rate 0.5, eta 15 |
| Mutation | Polynomial, gene rate 1/19, eta 20 |
| Survival | Elitist: best 100 of parents plus children |

Population is 100 for 300 generations, which is 30,100 evaluations per run.

## 6. Experiment design

- **Repetition:** 11 independent seeds for each method.
- **Control:** random search with the same number of evaluations.
- **Quality measure:** hypervolume, estimated from 100,000 Monte Carlo points in a box normalised
  across the final fronts of both methods. The reference point is 1.1 in each normalised objective.
- **Reporting run:** the run with the median final hypervolume, so the result is not the luckiest run.
- **Selected plan:** the Pareto solution closest to the ideal point after min-max normalisation.
- **Baselines:** a 60 s equal-split fixed plan, and Webster's method using the critical junction's
  cycle with zero offsets.
- **Overfitting check:** the search uses fluid demand. Final plans are re-tested on 30 Poisson
  arrival seeds that the optimiser never saw. All plans share the same arrivals for each seed.
- **Demand sensitivity:** plans are re-tested at 80 %, 100 % and 120 % demand.

## 7. Limitations

- Point queues have no spillback, so gridlock cannot occur.
- Demand is constant in time and turning shares are fixed.
- There are no pedestrian phases, buses or dedicated turn phases.
- The optimised plan is fixed-time. It does not react to live detector data.
- The network and demand are synthetic, so results need validation with real counts or a
  microscopic simulator such as SUMO.
