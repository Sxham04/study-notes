"""Run every experiment and write the figures and tables into results/."""
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import nsga2
import traffic

POP_SIZE = 100
GENERATIONS = 300
RUNS = 11
POISSON_SEEDS = 30
HV_SAMPLES = 100_000
HV_EVERY = 10
DEMAND_SCALES = [0.8, 1.0, 1.2]
OUT = Path(__file__).parent / "results"

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
GRAY, INK = "#a9a8a2", "#2b2b29"
SHORT_NAMES = ["Congestion", "Waiting", "Fuel", "NOx"]


def run_one(job):
    method, seed = job
    search = nsga2.nsga2 if method == "nsga2" else nsga2.random_search
    return search(traffic.simulate, traffic.LOW, traffic.HIGH, POP_SIZE, GENERATIONS, seed)


def hypervolume(F, ideal, nadir, samples):
    """Estimate the share of the normalised box dominated by the points in F."""
    points = (F - ideal) / (nadir - ideal)
    return float((points[None] <= samples[:, None]).all(2).any(1).mean())


def percent_change(value, reference):
    return 100 * (value - reference) / reference


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRAY)
    ax.tick_params(colors=INK, labelsize=9)
    ax.grid(True, color="#ecebe7", linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)


def plot_convergence(gens, nsga_hv, random_hv):
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    for curve, color, label in [(nsga_hv, BLUE, "NSGA-II"), (random_hv, ORANGE, "Random search")]:
        q1, median, q3 = np.percentile(curve, [25, 50, 75], axis=0)
        ax.plot(gens, median, color=color, linewidth=2, label=f"{label} (median, IQR band)")
        ax.fill_between(gens, q1, q3, color=color, alpha=0.18, linewidth=0)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Hypervolume (share of box)")
    ax.legend(frameon=False, fontsize=9, loc="center right")
    style(ax)
    save(fig, "convergence.png")


def plot_pareto(front, random_front, base, pick):
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 3.5))
    wait, fuel = 1, 2
    overview, zoom = axes
    overview.scatter(random_front[:, wait], random_front[:, fuel], s=26, color=GRAY, label="Random search")
    overview.scatter(*base["Fixed-time"][[wait, fuel]], s=64, color=AQUA, marker="s", label="Fixed-time")
    overview.scatter(*base["Webster"][[wait, fuel]], s=70, color=ORANGE, marker="D", label="Webster")
    for ax in axes:
        ax.scatter(front[:, wait], front[:, fuel], s=20, color=BLUE, edgecolor="white",
                   linewidth=0.4, label="NSGA-II front")
        ax.scatter(*pick[[wait, fuel]], s=130, color=BLUE, marker="*", edgecolor=INK,
                   linewidth=0.8, label="Selected plan")
        ax.set_xlabel(traffic.OBJECTIVES[wait], fontsize=9.5)
        ax.set_ylabel(traffic.OBJECTIVES[fuel], fontsize=9.5)
        style(ax)
    overview.set_title("All methods", fontsize=10, color=INK)
    zoom.set_title("NSGA-II front, zoomed", fontsize=10, color=INK)
    handles, labels = overview.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "pareto_front.png", dpi=200, facecolor="white")
    plt.close(fig)


def plot_parallel(front, base, pick):
    every = np.vstack([front, *base.values()])
    low, span = every.min(0), np.ptp(every, axis=0)
    scaled = lambda f: (f - low) / span
    x = np.arange(4)
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.plot(x, scaled(front).T, color=BLUE, alpha=0.16, linewidth=1)
    ax.plot(x, scaled(base["Fixed-time"]), color=AQUA, marker="s", linewidth=2, label="Fixed-time")
    ax.plot(x, scaled(base["Webster"]), color=ORANGE, marker="D", linewidth=2, label="Webster")
    ax.plot(x, scaled(pick), color=BLUE, marker="o", linewidth=2.4, label="Selected plan")
    ax.set_xticks(x, SHORT_NAMES)
    ax.set_ylabel("Normalised objective (lower is better)")
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.13))
    style(ax)
    save(fig, "parallel_coordinates.png")


def plot_improvement(mean):
    reference = mean["Fixed-time"]
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    x = np.arange(4)
    for k, (name, color) in enumerate([("Webster", ORANGE), ("NSGA-II selected", BLUE)]):
        cut = -percent_change(mean[name], reference)
        bars = ax.bar(x + (k - 0.5) * 0.36, cut, 0.33, color=color, label=name)
        ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8.5, color=INK)
    ax.set_xticks(x, SHORT_NAMES)
    ax.set_ylabel("Reduction vs fixed-time (%)")
    ax.legend(frameon=False, fontsize=9)
    style(ax)
    ax.grid(False, axis="x")
    save(fig, "improvement.png")


def plot_queue(trace):
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    window = np.ones(120) / 120
    time_axis = np.arange(len(trace)) / 60
    for k, (name, color) in enumerate([("Fixed-time", AQUA), ("Webster", ORANGE),
                                       ("NSGA-II selected", BLUE)]):
        ax.plot(time_axis, np.convolve(trace[:, k], window, "same"), color=color,
                linewidth=2, label=name)
    ax.axvline(traffic.DEMAND_TIME / 60, color=GRAY, linestyle="--", linewidth=1)
    ax.annotate("Demand ends", (traffic.DEMAND_TIME / 60, ax.get_ylim()[1] * 0.2),
                xytext=(-5, 0), textcoords="offset points", ha="right", fontsize=8.5, color=INK)
    ax.set_xlabel("Time (minutes)")
    ax.set_ylabel("Vehicles queued in network")
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.14))
    style(ax)
    save(fig, "queue_over_time.png")


def plot_timing(timing):
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    y = np.arange(traffic.NODES)[::-1]
    ns = np.array(timing["green_ns"])
    ew = np.array(timing["green_ew"])
    ax.barh(y, ns, color=BLUE, height=0.62, label="N-S green")
    ax.barh(y, traffic.LOST, left=ns, color=GRAY, height=0.62, label="Lost time")
    ax.barh(y, ew, left=ns + traffic.LOST, color=ORANGE, height=0.62, label="E-W green")
    ax.barh(y, traffic.LOST, left=ns + traffic.LOST + ew, color=GRAY, height=0.62)
    labels = [f"J{i + 1} (offset {o} s)" for i, o in enumerate(timing["offset"])]
    ax.set_yticks(y, labels, fontsize=8.5)
    ax.set_xlabel("Time within the signal cycle (s)")
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.45, 1.14))
    style(ax)
    ax.grid(False, axis="y")
    save(fig, "signal_timings.png")


def markdown_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def number(column, value):
    return f"{value:.3f}" if column == 3 else f"{value:.2f}"         # NOx values are small


def write_markdown(r):
    names = list(r["fluid"])
    head = ["Plan"] + traffic.OBJECTIVES
    text = ["# Results", "", "Generated by `main.py`. Do not edit by hand.", ""]
    text += [f"- Runs per method: {RUNS}",
             f"- Population: {POP_SIZE}, generations: {GENERATIONS}",
             f"- Evaluations per run: {POP_SIZE * (GENERATIONS + 1)}",
             f"- NSGA-II final hypervolume: {r['hv_nsga_mean']:.4f} (sd {r['hv_nsga_sd']:.4f})",
             f"- Random search final hypervolume: {r['hv_random_mean']:.4f} "
             f"(sd {r['hv_random_sd']:.4f})",
             f"- Pareto front size in median run: {r['front_size']}", ""]
    text += ["## Fluid demand", "", markdown_table(
        head, [[n] + [number(i, v) for i, v in enumerate(r["fluid"][n])] for n in names]), ""]
    text += [f"## Poisson demand ({POISSON_SEEDS} seeds, mean ± sd)", "", markdown_table(
        head, [[n] + [f"{number(i, m)} ± {number(i, s)}"
                      for i, (m, s) in enumerate(zip(r["poisson_mean"][n], r["poisson_sd"][n]))]
               for n in names]), ""]
    text += ["## Selected plan vs Webster (Poisson)", "", markdown_table(
        ["Objective", "Change (%)"],
        [[o, f"{c:+.1f}"] for o, c in zip(traffic.OBJECTIVES, r["change_vs_webster"])]), ""]
    text += ["## Waiting time under demand changes (s/veh, Poisson mean)", "", markdown_table(
        ["Demand"] + names,
        [[f"{s:.0%}"] + [f"{r['scale_wait'][str(s)][n]:.1f}" for n in names]
         for s in DEMAND_SCALES]), ""]
    t = r["timing"]
    text += ["## Selected signal plan", "", f"Common cycle: **{t['cycle']} s**", "", markdown_table(
        ["Junction", "N-S green (s)", "E-W green (s)", "Offset (s)"],
        [[f"J{i + 1}", t["green_ns"][i], t["green_ew"][i], t["offset"][i]]
         for i in range(traffic.NODES)]), ""]
    text += ["## Objective correlation on the Pareto front", "", markdown_table(
        [""] + SHORT_NAMES,
        [[SHORT_NAMES[i]] + [f"{v:+.2f}" for v in row] for i, row in enumerate(r["correlation"])]), ""]
    (OUT / "RESULTS.md").write_text("\n".join(text), encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    start = time.time()
    jobs = [("nsga2", s) for s in range(RUNS)] + [("random", 1000 + s) for s in range(RUNS)]
    with Pool(min(os.cpu_count(), 8)) as pool:
        outcomes = pool.map(run_one, jobs)
    nsga_runs, random_runs = outcomes[:RUNS], outcomes[RUNS:]
    print(f"searches finished in {time.time() - start:.0f} s", flush=True)

    # Hypervolume uses one normalisation for every run of both methods.
    finals = np.vstack([run[1] for run in outcomes])
    ideal, nadir = finals.min(0), finals.max(0)
    rng = np.random.default_rng(7)
    samples = rng.uniform(0, 1.1, (HV_SAMPLES, 4))
    curve = lambda run: [hypervolume(f, ideal, nadir, samples) for f in run[2][::HV_EVERY]]
    nsga_hv = np.array([curve(run) for run in nsga_runs])
    random_hv = np.array([curve(run) for run in random_runs])
    gens = np.arange(0, GENERATIONS + 1, HV_EVERY)

    # Report the median run, so that the result is not the luckiest one.
    median_run = nsga_runs[np.argsort(nsga_hv[:, -1])[RUNS // 2]]
    X, F = median_run[0], median_run[1]
    random_front = random_runs[np.argsort(random_hv[:, -1])[RUNS // 2]][1]

    # Selected plan: the front member closest to the ideal point.
    scaled = (F - F.min(0)) / np.ptp(F, axis=0)
    chosen = int(np.argmin(np.linalg.norm(scaled, axis=1)))
    pick = X[chosen][None]
    no_offsets = pick.copy()
    no_offsets[:, 2::2] = 0.0

    plan_names = ["Fixed-time", "Webster", "NSGA-II selected", "NSGA-II no offsets"]
    plans = np.vstack([traffic.fixed_plan(), traffic.webster_plan(), pick, no_offsets])
    fluid, trace = traffic.simulate(plans, return_trace=True)
    poisson = np.array([traffic.simulate(plans, seed=s) for s in range(POISSON_SEEDS)])
    poisson_mean = poisson.mean(0)

    scale_wait = {}
    for scale in DEMAND_SCALES:
        runs = np.array([traffic.simulate(plans, scale, seed=s) for s in range(POISSON_SEEDS)])
        scale_wait[str(scale)] = dict(zip(plan_names, runs[:, :, 1].mean(0).tolist()))

    green_ns, green_ew, cycle, offset = traffic.decode(pick)
    extremes = {SHORT_NAMES[i]: F[F[:, i].argmin()].tolist() for i in range(4)}
    timing = {"cycle": int(cycle[0, 0]), "green_ns": green_ns[0].astype(int).tolist(),
              "green_ew": green_ew[0].astype(int).tolist(),
              "offset": offset[0].astype(int).tolist()}
    final = nsga_hv[:, -1]
    median_curve = np.median(nsga_hv, axis=0)
    results = {
        "settings": {"pop": POP_SIZE, "generations": GENERATIONS, "runs": RUNS,
                     "poisson_seeds": POISSON_SEEDS, "genes": len(traffic.LOW),
                     "evaluations": POP_SIZE * (GENERATIONS + 1)},
        "hv_nsga_mean": float(final.mean()), "hv_nsga_sd": float(final.std()),
        "hv_random_mean": float(random_hv[:, -1].mean()),
        "hv_random_sd": float(random_hv[:, -1].std()),
        "hv_nsga_runs": final.tolist(),
        "best_cycle_per_run": [int(np.rint(run[0][np.argmin(run[1][:, 1]), 0])) for run in nsga_runs],
        "gens_to_95_percent_hv": int(gens[np.argmax(median_curve >= 0.95 * median_curve[-1])]),
        "front_size": len(F),
        "front_min": F.min(0).tolist(), "front_max": F.max(0).tolist(),
        "fluid": dict(zip(plan_names, fluid.tolist())),
        "poisson_mean": dict(zip(plan_names, poisson_mean.tolist())),
        "poisson_sd": dict(zip(plan_names, poisson.std(0).tolist())),
        "change_vs_webster": percent_change(poisson_mean[2], poisson_mean[1]).tolist(),
        "change_vs_fixed": percent_change(poisson_mean[2], poisson_mean[0]).tolist(),
        "co2_kg_per_veh": dict(zip(plan_names, (poisson_mean[:, 2] / 1000
                                                * traffic.CO2_PER_LITRE).tolist())),
        "scale_wait": scale_wait,
        "correlation": np.corrcoef(F.T).tolist(),
        "extremes": extremes,
        "timing": timing,
        "selected_genes": pick[0].tolist(),
    }
    (OUT / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_markdown(results)

    base = {"Fixed-time": fluid[0], "Webster": fluid[1]}
    mean = dict(zip(plan_names, poisson_mean))
    plot_convergence(gens, nsga_hv, random_hv)
    plot_pareto(F, random_front, base, fluid[2])
    plot_parallel(F, base, fluid[2])
    plot_improvement(mean)
    plot_queue(trace[:, :3])
    plot_timing(timing)
    print(f"done in {time.time() - start:.0f} s; see {OUT}")


if __name__ == "__main__":
    main()
