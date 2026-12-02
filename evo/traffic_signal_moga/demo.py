"""Quick live demonstration: one NSGA-II run that finishes in about 30 seconds.

Usage:
    python demo.py                    # default demo
    python demo.py --gens 40          # short run: see how a small budget hurts
    python demo.py --demand 0.8       # optimise for lighter traffic
    python demo.py --no-plot          # text only

The full experiment (11 runs x 300 generations) is main.py; this is a small version of it.
"""
import argparse
import time

import matplotlib.pyplot as plt
import numpy as np

import nsga2
import traffic

POISSON_SEEDS = 10


def table(rows, names):
    print(f"{'Plan':<18}" + "".join(f"{n:>18}" for n in traffic.OBJECTIVES))
    for name, values in zip(names, rows):
        print(f"{name:<18}" + "".join(f"{v:>18.3f}" for v in values))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pop", type=int, default=100, help="population size")
    parser.add_argument("--gens", type=int, default=150, help="number of generations")
    parser.add_argument("--seed", type=int, default=1, help="random seed for the GA")
    parser.add_argument("--demand", type=float, default=1.0, help="demand multiplier, 1.0 = normal traffic")
    parser.add_argument("--no-plot", action="store_true", help="skip the plot window")
    args = parser.parse_args()

    evaluate = lambda x: traffic.simulate(x, scale=args.demand)
    print(f"Network: {traffic.NODES} junctions, {traffic.LINKS} links, {len(traffic.LOW)} genes per plan")
    print(f"NSGA-II: population {args.pop}, {args.gens} generations, demand x{args.demand}\n")

    start = time.time()
    X, F, history = nsga2.nsga2(evaluate, traffic.LOW, traffic.HIGH, args.pop, args.gens, args.seed)
    for gen in range(0, args.gens + 1, max(1, args.gens // 6)):
        front = history[gen]
        print(f"gen {gen:>3}: front size {len(front):>3}, best waiting {front[:, 1].min():6.1f} s/veh, "
              f"best fuel {front[:, 2].min():6.1f} mL/veh")
    print(f"\nSearch took {time.time() - start:.1f} s and found {len(F)} Pareto-optimal plans.")

    # Pick the plan closest to the ideal point, as in main.py.
    scaled = (F - F.min(0)) / np.maximum(np.ptp(F, axis=0), 1e-12)
    pick = X[np.argmin(np.linalg.norm(scaled, axis=1))][None]

    names = ["Fixed-time", "Webster", "NSGA-II selected"]
    plans = np.vstack([traffic.fixed_plan(), traffic.webster_plan(), pick])
    fluid, trace = traffic.simulate(plans, scale=args.demand, return_trace=True)
    poisson = np.mean([traffic.simulate(plans, args.demand, seed=s) for s in range(POISSON_SEEDS)], axis=0)

    print("\nSmooth demand (what the search optimised):")
    table(fluid, names)
    print(f"\nRandom Poisson traffic, mean of {POISSON_SEEDS} unseen seeds:")
    table(poisson, names)
    change = 100 * (poisson[2] - poisson[1]) / poisson[1]
    print("\nChange vs Webster: " + ", ".join(f"{n.split()[0]} {c:+.1f} %" for n, c in zip(traffic.OBJECTIVES, change)))

    green_ns, green_ew, cycle, offset = traffic.decode(pick)
    print(f"\nSelected plan: common cycle {int(cycle[0, 0])} s")
    print("Junction  " + "".join(f"{f'J{i + 1}':>5}" for i in range(traffic.NODES)))
    for label, row in [("N-S green", green_ns), ("E-W green", green_ew), ("Offset", offset)]:
        print(f"{label:<10}" + "".join(f"{int(v):>5}" for v in row[0]))

    if args.no_plot:
        return
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2))
    left.scatter(F[:, 1], F[:, 2], s=18, color="#2a78d6", label="NSGA-II front")
    for values, name, color, marker in zip(fluid, names, ["#1baf7a", "#eb6834", "#2a78d6"], "sD*"):
        left.scatter(values[1], values[2], s=110, color=color, marker=marker, edgecolor="#2b2b29", label=name)
    left.set_xlabel(traffic.OBJECTIVES[1])
    left.set_ylabel(traffic.OBJECTIVES[2])
    left.set_title("Pareto front vs baselines")
    left.legend(frameon=False, fontsize=8)
    minutes = np.arange(len(trace)) / 60
    for k, (name, color) in enumerate(zip(names, ["#1baf7a", "#eb6834", "#2a78d6"])):
        right.plot(minutes, np.convolve(trace[:, k], np.ones(120) / 120, "same"), color=color, label=name)
    right.set_xlabel("Time (minutes)")
    right.set_ylabel("Vehicles queued in network")
    right.set_title("Queues over time")
    right.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
