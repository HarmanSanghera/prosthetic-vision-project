"""Fig 6: run v2 (60 photos) vs run v3 (120 photos), the key numbers side by side.

Run from the project root:   python -m src.figures_compare

Reads (never modifies) the committed CSVs of both runs:
    results/run_v2/SWEEP_rho_lambda_v2.csv, results/run_v2/SURVIVAL_summary_v2.csv
    results/run_v3/SWEEP_rho_lambda_v3.csv, results/run_v3/SURVIVAL_summary_v3.csv
Writes: results/runs_compared/fig6_runs_compared.png (by default). The published copy is
        results/run_v3/figures_v3/fig6_runs_compared.png, made before run v3 was frozen;
        results/run_v3/ is now refused (src/outputs.py).

Panels (same settings as the findings in docs/results/RESULTS_v2.md and RESULTS_v3.md):
  A  median log contrast vs rho: scoreboard model, 240 electrodes, gray + edges pooled
  B  median survival per group, gray input: axon map, 240 electrodes, 95% interval
  C  the same for edge input
Run v2 is drawn with hollow markers, run v3 with filled ones.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                 # file output only; set before pyplot is imported
import matplotlib.pyplot as plt      # noqa: E402
import numpy as np                   # noqa: E402
import pandas as pd                  # noqa: E402

from src.figures_v2 import COL, G, INK, INK2, LABEL, MARK, _style  # noqa: E402
from src.outputs import RESULTS, save_figure  # noqa: E402

RUNS = (("v2", RESULTS / "run_v2", "Run v2 (60 photos)"),
        ("v3", RESULTS / "run_v3", "Run v3 (120 photos)"))
PUBLISHED = RESULTS / "run_v3" / "figures_v3" / "fig6_runs_compared.png"   # frozen copy
OUT = RESULTS / "runs_compared" / "fig6_runs_compared.png"                 # remakes go here
RHOS = [150, 300, 450]


def rho_medians(sweep, model="scoreboard", implant="medium"):
    """Median log_contrast per rho (gray + edges pooled), as in the 'wider phosphenes' finding."""
    s = sweep[(sweep.model == model) & (sweep.implant == implant) &
              sweep.condition.isin(["gray", "edges"])]
    return s.groupby("rho_um").log_contrast.median().reindex(RHOS)


def group_survival(summary, condition, model="axonmap", implant="medium"):
    """Median survival [95% interval] of log_contrast per group, from SURVIVAL_summary."""
    s = summary[(summary.metric == "survival_log_contrast") & (summary.model == model) &
                (summary.implant == implant) & (summary.condition == condition)]
    return s.set_index("category").reindex(G)[["median", "ci_low", "ci_high", "n_photos"]]


def load(runs=RUNS):
    """{tag: (label, sweep, summary)} for each run."""
    return {tag: (label, pd.read_csv(Path(d) / f"SWEEP_rho_lambda_{tag}.csv"),
                  pd.read_csv(Path(d) / f"SURVIVAL_summary_{tag}.csv"))
            for tag, d, label in runs}


def figure(data, out=OUT):
    _style()
    tags = list(data)
    hollow = {tags[0]: True, tags[-1]: False} if len(tags) > 1 else {tags[0]: False}
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.9), gridspec_kw={"width_ratios": [1, 1.1, 1.1]})

    ax = axes[0]                                                       # A: rho
    for tag in tags:
        label, sweep, _ = data[tag]
        y = rho_medians(sweep)
        h = hollow[tag]
        ax.plot(RHOS, y.values, color=INK2 if h else INK, ls="--" if h else "-", lw=2,
                marker="o", ms=8, mfc="white" if h else INK, mec=INK2 if h else "white",
                mew=1.5, label=label)
        ax.annotate(f"{y.iloc[0]:.2f}", (RHOS[0], y.iloc[0]), xytext=(-8, 0),
                    textcoords="offset points", ha="right", va="center", fontsize=9, color=INK)
        ax.annotate(f"{y.iloc[-1]:.2f}", (RHOS[-1], y.iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", ha="left", va="center", fontsize=9, color=INK)
    ax.set_xticks(RHOS); ax.set_xlim(90, 510); ax.set_ylim(0, 0.35)
    ax.set_xlabel("rho (µm)"); ax.set_ylabel("median log contrast in the percept")
    ax.set_title("A. Wider phosphenes, less contrast")
    ax.legend(frameon=False, fontsize=9, loc="lower left")

    xmax = 1.2
    for tag in tags:
        for cond in ("gray", "edges"):
            xmax = max(xmax, float(np.ceil((group_survival(data[tag][2], cond).ci_high.max()
                                            + 0.1) * 5) / 5))
    for ax, cond, title in ((axes[1], "gray", "B. Share kept, gray input"),
                            (axes[2], "edges", "C. Share kept, edge input")):
        order = G[::-1]                                                 # first group on top
        for k, tag in enumerate(tags):
            label, _, summary = data[tag]
            t = group_survival(summary, cond)
            dy = 0.17 if hollow[tag] else -0.17
            for y, g in enumerate(order):
                m, lo, hi = t.loc[g, ["median", "ci_low", "ci_high"]]
                if not np.isfinite(m):
                    continue
                ax.plot([lo, hi], [y + dy, y + dy], color=COL[g], lw=2,
                        ls=(0, (2, 1.5)) if hollow[tag] else "-", solid_capstyle="round")
                ax.scatter([m], [y + dy], s=70, marker=MARK[g], zorder=3, linewidth=1.5,
                           color="white" if hollow[tag] else COL[g],
                           edgecolor=COL[g] if hollow[tag] else "white")
                ax.annotate(f"{m:.2f}", (hi, y + dy), xytext=(5, 0), textcoords="offset points",
                            va="center", fontsize=8, color=INK)
        ax.axvline(1, color=INK2, lw=1.2, ls=":")
        ax.set_yticks(range(len(order)), [LABEL[g] for g in order])
        ax.tick_params(axis="y", length=0, labelcolor=INK)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, xmax); ax.set_ylim(-0.6, len(order) - 0.4)
        ax.set_xlabel("share of the photo's contrast kept")
        ax.set_title(title)
    axes[2].set_yticklabels([])
    fig.text(0.01, 0.905, "In B and C each group has two rows: upper = " + data[tags[0]][0]
             + " (hollow, dashed), lower = " + data[tags[-1]][0] + " (filled, solid).",
             fontsize=9, color=INK2)
    fig.suptitle("Fig 6. Run v2 vs run v3: what held when the photos doubled",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.005, "A: scoreboard model, 240 electrodes, gray + edges pooled, median over "
             "all photos. B, C: axon map model, 240 electrodes; dot = median, line = 95% "
             "bootstrap interval (15 photos per group in v2, 30 in v3).\nExploratory: rho = 150 "
             "um and lambda = 500 um in B and C are placeholders (PLACEHOLDER: confirm with "
             "mentor). Survival = percept contrast / input contrast.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.06, 1, 0.9))
    save_figure(fig, out, dpi=150)
    plt.close(fig)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default=str(OUT))
    a = p.parse_args(argv)
    print("saved", figure(load(), Path(a.out)))


if __name__ == "__main__":
    main()
