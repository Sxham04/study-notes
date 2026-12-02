# Smart City Traffic Signal Optimization Using Multi-Objective Genetic Algorithm

Semester project for Evolutionary Computing.

**Team:** Soham Sharma, Naitik Sah, Arpita Rana

**Objective:** Minimize traffic congestion, vehicle waiting time, fuel consumption and pollution by
optimizing traffic-signal timings.

## Method

NSGA-II, written from first principles with NumPy, optimizes the signal plan of a simulated
9-junction city grid. Each plan has one shared cycle length, plus a green split and an offset for
every junction. See [MODEL.md](MODEL.md) for the equations, parameters and assumptions.

## How to run

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the automatic checks (a few seconds):

```bash
python test_project.py
```

Run a quick live demo (one NSGA-II run, about 30 seconds, then a plot window):

```bash
python demo.py
```

Options: `--pop`, `--gens`, `--seed`, `--demand` (traffic multiplier) and `--no-plot`.
Run `python demo.py --help` for details.

Run all experiments. This took about 17 minutes using 8 worker processes:

```bash
python main.py
```

## Files

| File | Purpose |
|---|---|
| `traffic.py` | Road network, demand, signal decoding, simulator, baseline plans |
| `nsga2.py` | NSGA-II operators and the random search control |
| `main.py` | Runs experiments, then writes figures and tables |
| `demo.py` | Quick single-run demonstration for a live viva |
| `test_project.py` | 12 checks of the algorithm and simulator |
| `MODEL.md` | Model and algorithm details |
| `results/RESULTS.md` | All result tables |
| `results/results.json` | Raw result values |
| `results/*.png` | Figures used in the report |
| `Project_Report.docx` | Final report |

## Main results

Tested on 30 random (Poisson) traffic seeds that the optimizer did not see. Change is relative to
Webster's method.

| Objective | Webster | NSGA-II selected plan | Change |
|---|---|---|---|
| Congestion (veh) | 11.29 | 7.27 | -35.6 % |
| Waiting time (s/veh) | 64.02 | 44.33 | -30.8 % |
| Fuel (mL/veh) | 98.87 | 94.42 | -4.5 % |
| NOx (g/veh) | 0.494 | 0.484 | -2.1 % |

Hypervolume over 11 runs: NSGA-II 0.907 (sd 0.062), random search 0.032 (sd 0.033).

## Important caveats

- The network, demand, fuel rates and NOx rates are synthetic or assumed. Use percentage
  comparisons between plans, not absolute values.
- At 120 % demand the selected plan is worse than Webster's method (119.9 against 87.8 s/veh).
  Its short 43 s cycle has less capacity when the network is overloaded.
- See the limitations in [MODEL.md](MODEL.md).

## Change the experiment

Network and signal settings are constants at the top of `traffic.py`. Population, generations and
run count are constants at the top of `main.py`.
