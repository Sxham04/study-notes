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
from sklearn.model_selection import StratifiedShuffleSplit

import model
import nsga2

POP_SIZE = 80
GENERATIONS = 80
RUNS = 11
TEST_SHARE = 0.2
OUT = Path(__file__).parent / "results"

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
GRAY, INK = "#a9a8a2", "#2b2b29"
METHODS = ["All features", "NSGA-II", "Random search", "ANOVA top-k", "RFE top-k", "L1 logistic"]
METRICS = ["accuracy", "balanced_accuracy", "recall_malignant", "auc", "features"]


def outer_split(y, index):
    """Return train and test indices for one independent outer split."""
    splitter = StratifiedShuffleSplit(RUNS, test_size=TEST_SHARE, random_state=42)
    return list(splitter.split(np.zeros(len(y)), y))[index]


def hypervolume(F, reference):
    """Return the exact share of the reference box dominated by 2-D points."""
    area, previous = 0.0, reference[1]
    for error, count in np.unique(F, axis=0):
        if error < reference[0] and count < previous:
            area += (reference[0] - error) * (previous - count)
            previous = count
    return area / (reference[0] * reference[1])


def run_split(index):
    """Search on the training part of one split, then test every method."""
    X, y, _ = model.load_data()
    train, test = outer_split(y, index)
    X_train, y_train, X_test, y_test = X[train], y[train], X[test], y[test]
    genes = X.shape[1]
    evaluate = model.make_evaluator(X_train, y_train, index)

    ga_x, ga_f, ga_history = nsga2.nsga2(evaluate, genes, POP_SIZE, GENERATIONS, index)
    rs_x, rs_f, rs_history = nsga2.random_search(evaluate, genes, POP_SIZE, GENERATIONS, 1000 + index)
    n_train = len(y_train)
    ga_mask = ga_x[model.choose_subset(ga_f, n_train)]
    rs_mask = rs_x[model.choose_subset(rs_f, n_train)]
    k = int(ga_mask.sum())

    masks = {
        "All features": np.ones(genes, dtype=bool),
        "NSGA-II": ga_mask,
        "Random search": rs_mask,
        "ANOVA top-k": model.anova_mask(X_train, y_train, k),
        "RFE top-k": model.rfe_mask(X_train, y_train, k),
        "L1 logistic": model.lasso_mask(X_train, y_train, index),
    }
    scores = {name: model.assess(X_train, y_train, X_test, y_test, mask) for name, mask in masks.items()}
    # Test errors of the whole front are for analysis only and never guide selection.
    front_test = [1 - model.assess(X_train, y_train, X_test, y_test, mask)["accuracy"] for mask in ga_x]
    return {"index": index, "masks": masks, "scores": scores, "ga_x": ga_x, "ga_f": ga_f,
            "rs_f": rs_f, "ga_history": ga_history, "rs_history": rs_history,
            "front_test": np.array(front_test),
            "ga_cv_error": float(evaluate(ga_mask[None])[0, 0])}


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


def plot_convergence(ga_hv, rs_hv):
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    gens = np.arange(ga_hv.shape[1])
    for curve, color, label in [(ga_hv, BLUE, "NSGA-II"), (rs_hv, ORANGE, "Random search")]:
        q1, median, q3 = np.percentile(curve, [25, 50, 75], axis=0)
        ax.plot(gens, median, color=color, linewidth=2, label=f"{label} (median, IQR band)")
        ax.fill_between(gens, q1, q3, color=color, alpha=0.18, linewidth=0)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Hypervolume (share of box)")
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    style(ax)
    save(fig, "convergence.png")


def plot_front(F, test_error, rs_f, chosen):
    fig, ax = plt.subplots(figsize=(6.5, 3.7))
    order = np.argsort(F[:, 1])
    ax.scatter(rs_f[:, 1], 100 * rs_f[:, 0], s=30, color=GRAY, label="Random search (CV)")
    ax.scatter(F[:, 1], 100 * test_error, s=30, color=ORANGE, marker="s", label="NSGA-II (held-out test)")
    ax.plot(F[order, 1], 100 * F[order, 0], color=BLUE, marker="o", markersize=5,
            linewidth=2, label="NSGA-II (CV)")
    ax.scatter(F[chosen, 1], 100 * F[chosen, 0], s=170, color=BLUE, marker="*", edgecolor=INK,
               linewidth=0.8, zorder=5, label="Selected subset")
    ax.set_xlabel("Number of features")
    ax.set_ylabel("Classification error (%)")
    ax.legend(frameon=False, fontsize=9)
    style(ax)
    save(fig, "pareto_front.png")


def plot_comparison(mean, sd):
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.8, 3.4), sharey=True,
                                      gridspec_kw={"width_ratios": [1.3, 1]})
    y = np.arange(len(METHODS))[::-1]
    colors = [BLUE if name == "NSGA-II" else GRAY for name in METHODS]
    for ax, metric, factor, label in [(left, "accuracy", 100, "Test accuracy (%)"),
                                      (right, "features", 1, "Features used")]:
        for position, name, color in zip(y, METHODS, colors):
            ax.errorbar(factor * mean[name][metric], position, xerr=factor * sd[name][metric],
                        fmt="o", color=color, ecolor=color, markersize=7, capsize=3, linewidth=1.5)
        ax.set_xlabel(label)
        style(ax)
    left.set_yticks(y, METHODS, fontsize=9)
    right.set_xlim(left=0)
    save(fig, "comparison.png")


def plot_frequency(frequency, names):
    order = np.argsort(frequency)
    fig, ax = plt.subplots(figsize=(6.5, 5.6))
    ax.barh(np.arange(len(names)), 100 * frequency[order], color=BLUE, height=0.66)
    ax.set_yticks(np.arange(len(names)), [names[i] for i in order], fontsize=8)
    ax.set_xlabel(f"Selected in share of {RUNS} independent runs (%)")
    style(ax)
    ax.grid(False, axis="y")
    save(fig, "selection_frequency.png")


def plot_global(names, coefficients):
    order = np.argsort(np.abs(coefficients))
    fig, ax = plt.subplots(figsize=(6.5, max(2.6, 0.55 * len(names) + 1.2)))
    values = coefficients[order]
    y = np.arange(len(names))
    colors = [ORANGE if v > 0 else BLUE for v in values]
    bars = ax.barh(y, values, color=colors, height=0.6)
    ax.bar_label(bars, fmt="%+.2f", padding=3, fontsize=8.5, color=INK)
    ax.set_yticks(y, [names[i] for i in order], fontsize=9)
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.margins(x=0.14)
    ax.set_xlabel("Change in log-odds of malignancy per +1 SD")
    style(ax)
    ax.grid(False, axis="y")
    save(fig, "global_explanation.png")


def plot_local(names, cases):
    fig, axes = plt.subplots(1, len(cases), figsize=(6.8, max(2.8, 0.42 * len(names) + 1.5)), sharey=True)
    y = np.arange(len(names))[::-1]
    for ax, case in zip(axes, cases):
        values = np.array(case["contributions"])
        ax.barh(y, values, color=[ORANGE if v > 0 else BLUE for v in values], height=0.6)
        ax.axvline(0, color=INK, linewidth=0.8)
        ax.set_title(f"{case['title']}\nP(malignant) = {case['probability']:.3f}, true: {case['truth']}",
                     fontsize=9, color=INK)
        ax.set_xlabel("Contribution to log-odds", fontsize=9)
        style(ax)
        ax.grid(False, axis="y")
    axes[0].set_yticks(y, names, fontsize=8.5)
    save(fig, "local_explanation.png")


def markdown_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def write_markdown(r):
    head = ["Method", "Accuracy", "Balanced accuracy", "Malignant recall", "AUC", "Features", "Stability"]
    rows = []
    for name in METHODS:
        m, s = r["mean"][name], r["sd"][name]
        rows.append([name] + [f"{100 * m[x]:.2f} ± {100 * s[x]:.2f}" for x in METRICS[:3]]
                    + [f"{m['auc']:.4f}", f"{m['features']:.1f} ± {s['features']:.1f}",
                       f"{r['stability'][name]:.2f}"])
    final = r["final"]
    text = ["# Results", "", "Generated by `main.py`. Do not edit by hand.", "",
            f"- Outer splits: {RUNS} (80 % train, 20 % held-out test)",
            f"- Population: {POP_SIZE}, generations: {GENERATIONS}",
            f"- NSGA-II final hypervolume: {r['hv_ga_mean']:.4f} (sd {r['hv_ga_sd']:.4f})",
            f"- Random search final hypervolume: {r['hv_rs_mean']:.4f} (sd {r['hv_rs_sd']:.4f})",
            f"- NSGA-II optimism (test error minus CV error): {100 * r['optimism_mean']:+.2f} points", "",
            "## Held-out test results (mean ± sd, percent)", "", markdown_table(head, rows), "",
            "## Pooled NSGA-II confusion counts", "", markdown_table(
                ["", "Predicted benign", "Predicted malignant"],
                [["Actual benign", r["confusion"][0], r["confusion"][1]],
                 ["Actual malignant", r["confusion"][2], r["confusion"][3]]]), "",
            "## Final explainable model (median run)", "",
            f"Test accuracy: {100 * final['accuracy']:.2f} %. Intercept: {final['intercept']:+.3f}.", "",
            markdown_table(["Feature", "Coefficient per SD", "Odds ratio per SD"],
                           [[n, f"{c:+.3f}", f"{o:.2f}"] for n, c, o in
                            zip(final["names"], final["coefficients"], final["odds_ratios"])]), "",
            "## Most frequently selected features", "",
            markdown_table(["Feature", "Runs selected"],
                           [[n, f"{c} / {RUNS}"] for n, c in r["top_features"]]), ""]
    (OUT / "RESULTS.md").write_text("\n".join(text), encoding="utf-8")


def local_case(title, index, X, y, scaler, fitted, mask):
    z = scaler.transform(X[index, mask][None])
    return {"title": title, "probability": float(fitted.predict_proba(z)[0, 1]),
            "truth": "malignant" if y[index] else "benign",
            "contributions": (fitted.coef_[0] * z[0]).tolist(), "values": X[index, mask].tolist()}


def main():
    OUT.mkdir(exist_ok=True)
    start = time.time()
    with Pool(min(os.cpu_count(), 8)) as pool:
        runs = pool.map(run_split, range(RUNS))
    print(f"searches finished in {time.time() - start:.0f} s", flush=True)

    X, y, names = model.load_data()
    finals = np.vstack([run[key] for run in runs for key in ("ga_f", "rs_f")])
    reference = np.array([finals[:, 0].max() * 1.1, X.shape[1] + 1.0])
    curve = lambda run, key: [hypervolume(f, reference) for f in run[key]]
    ga_hv = np.array([curve(run, "ga_history") for run in runs])
    rs_hv = np.array([curve(run, "rs_history") for run in runs])

    mean, sd, stability = {}, {}, {}
    for name in METHODS:
        mean[name] = {m: float(np.mean([run["scores"][name][m] for run in runs])) for m in METRICS}
        sd[name] = {m: float(np.std([run["scores"][name][m] for run in runs])) for m in METRICS}
        stability[name] = model.jaccard_stability([run["masks"][name] for run in runs])
    confusion = np.sum([run["scores"]["NSGA-II"]["confusion"] for run in runs], axis=0)
    frequency = np.mean([run["masks"]["NSGA-II"] for run in runs], axis=0)
    optimism = [1 - run["scores"]["NSGA-II"]["accuracy"] - run["ga_cv_error"] for run in runs]

    # The median run is chosen with training data only, so test data stays unseen.
    median = runs[np.argsort(ga_hv[:, -1])[RUNS // 2]]
    train, test = outer_split(y, median["index"])
    mask = median["masks"]["NSGA-II"]
    scaler, fitted = model.fit_model(X[train], y[train], mask)
    chosen_names = [names[i] for i in np.flatnonzero(mask)]
    coefficients = fitted.coef_[0]
    chosen_row = int(np.flatnonzero((median["ga_x"] == mask).all(1))[0])
    z_test = scaler.transform(X[test][:, mask])
    probability = fitted.predict_proba(z_test)[:, 1]
    malignant = np.flatnonzero((y[test] == 1) & (probability > 0.5))
    typical = test[malignant[np.argsort(probability[malignant])[len(malignant) // 2]]]
    borderline = test[np.argmin(np.abs(probability - 0.5))]
    cases = [local_case("Typical malignant case", typical, X, y, scaler, fitted, mask),
             local_case("Most uncertain case", borderline, X, y, scaler, fitted, mask)]
    correlation = np.abs(np.corrcoef(X[train][:, mask].T))
    all_correlation = np.abs(np.corrcoef(X[train].T))
    upper = lambda c: c[np.triu_indices_from(c, k=1)]

    results = {
        "settings": {"pop": POP_SIZE, "generations": GENERATIONS, "runs": RUNS, "test_share": TEST_SHARE,
                     "samples": len(y), "train": len(train), "test": len(test), "genes": X.shape[1],
                     "malignant": int(y.sum()), "benign": int((1 - y).sum()),
                     "budget": POP_SIZE * (GENERATIONS + 1)},
        "hv_ga_mean": float(ga_hv[:, -1].mean()), "hv_ga_sd": float(ga_hv[:, -1].std()),
        "hv_rs_mean": float(rs_hv[:, -1].mean()), "hv_rs_sd": float(rs_hv[:, -1].std()),
        "hv_ga_runs": ga_hv[:, -1].tolist(),
        "mean": mean, "sd": sd, "stability": stability, "confusion": confusion.tolist(),
        "optimism_mean": float(np.mean(optimism)), "ga_cv_error_mean": float(np.mean([r["ga_cv_error"] for r in runs])),
        "ga_subset_sizes": [int(run["masks"]["NSGA-II"].sum()) for run in runs],
        "front_size": len(np.unique(median["ga_f"], axis=0)),
        "front": [[int(c), float(e), float(t)] for (e, c), t in
                  sorted(zip(median["ga_f"].tolist(), median["front_test"].tolist()), key=lambda p: p[0][1])],
        "top_features": sorted([[names[i], int(round(frequency[i] * RUNS))] for i in range(len(names))
                                if frequency[i] > 0], key=lambda p: -p[1]),
        "final": {"names": chosen_names, "coefficients": coefficients.tolist(),
                  "odds_ratios": np.exp(coefficients).tolist(), "intercept": float(fitted.intercept_[0]),
                  "accuracy": median["scores"]["NSGA-II"]["accuracy"],
                  "recall": median["scores"]["NSGA-II"]["recall_malignant"],
                  "auc": median["scores"]["NSGA-II"]["auc"],
                  "cv_error": median["ga_cv_error"], "split": int(median["index"]),
                  "max_correlation": float(upper(correlation).max()) if len(chosen_names) > 1 else 0.0,
                  "mean_correlation": float(upper(correlation).mean()) if len(chosen_names) > 1 else 0.0,
                  "mean_correlation_all": float(upper(all_correlation).mean())},
        "cases": cases,
    }
    (OUT / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_markdown(results)

    plot_convergence(ga_hv, rs_hv)
    plot_front(median["ga_f"], median["front_test"], median["rs_f"], chosen_row)
    plot_comparison(mean, sd)
    plot_frequency(frequency, names)
    plot_global(chosen_names, coefficients)
    plot_local(chosen_names, cases)
    print(f"done in {time.time() - start:.0f} s; see {OUT}")


if __name__ == "__main__":
    main()
