"""Survival at every rho and lambda of the run v3 sweep (fig 7). No simulation is rerun.

Run from the project root:   python -m src.survival_by_rho

Reads (never modifies):  results/run_v3/SURVIVAL_SWEEP_v3.csv   (frozen run v3)
Writes (new folder, allowed by src/outputs.py):
    results/run_v3_by_rho/survival_by_rho.csv
    results/run_v3_by_rho/fig7_survival_by_rho.png

For each group x input (gray, edges) x model x implant x rho x lambda (scoreboard has no
lambda), the table gives the median survival of log_contrast with a 95% bootstrap interval
(same method and seed as src/survival.py), the number of photos, and the median log
contrast left in the percept, so that survival is never read alone (a high ratio can come
from a weak input).

The headline numbers elsewhere use the main run's single setting, rho = 150 um and
lambda = 500 um (PLACEHOLDER: confirm with mentor); lambda = 500 is not on the sweep grid.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                 # file output only; set before pyplot is imported
import matplotlib.pyplot as plt      # noqa: E402
import numpy as np                   # noqa: E402
import pandas as pd                  # noqa: E402

from src.figures_v2 import COL, G, INK, INK2, LABEL, MARK, _style  # noqa: E402
from src.outputs import RESULTS, save_csv, save_figure  # noqa: E402
from src.survival import N_ELECTRODES, bootstrap_median  # noqa: E402

SOURCE = RESULTS / "run_v3" / "SURVIVAL_SWEEP_v3.csv"
OUT_DIR = RESULTS / "run_v3_by_rho"
TABLE = "survival_by_rho.csv"
FIGURE = "fig7_survival_by_rho.png"
RHOS = (150, 300, 450)
LAMBDAS = (250, 750, 1500)
CONDITIONS = ("gray", "edges")
KEYS = ["category", "condition", "model", "implant", "rho_um", "axlambda_um"]


def summarize(sweep):
    """One row per group x input x model x implant x rho x lambda (gray and edges only)."""
    s = sweep[sweep.condition.isin(CONDITIONS)]
    rows = []
    for key, g in s.groupby(KEYS, dropna=False):
        med, lo, hi, n = bootstrap_median(g["survival_log_contrast"])
        rows.append(dict(zip(KEYS, key), median_survival=med, ci_low=lo, ci_high=hi,
                         n_photos=g.scene.nunique(), n_values=n,
                         median_log_contrast=float(g.log_contrast.median())))
    out = pd.DataFrame(rows)
    order = {g: i for i, g in enumerate(G)}
    return out.sort_values(["model", "implant", "condition", "axlambda_um", "rho_um", "category"],
                           key=lambda c: c.map(order) if c.name == "category" else c,
                           na_position="first").reset_index(drop=True)


def rankings(summary, model="axonmap", implant="medium"):
    """Group order (highest survival first) for each input x rho x lambda."""
    s = summary[(summary.model == model) & (summary.implant == implant)]
    rows = []
    for (cond, lam, rho), g in s.groupby(["condition", "axlambda_um", "rho_um"], dropna=False):
        order = g.sort_values("median_survival", ascending=False).category.tolist()
        rows.append(dict(condition=cond, axlambda_um=lam, rho_um=rho, order=" > ".join(order),
                         highest=order[0], lowest=order[-1]))
    return pd.DataFrame(rows)


def figure(summary, out, model="axonmap", implant="medium"):
    """Survival vs rho, one line per group; columns gray / edges; one row per lambda."""
    _style()
    s = summary[(summary.model == model) & (summary.implant == implant)]
    top = max(1.2, float(np.ceil((s.ci_high.max() + 0.05) * 5) / 5)) if len(s) else 1.2
    fig, axes = plt.subplots(len(LAMBDAS), 2, figsize=(11, 10.5), sharex=True, sharey=True)
    for r, lam in enumerate(LAMBDAS):
        for c, cond in enumerate(CONDITIONS):
            ax = axes[r, c]
            ax.axhline(1, color=INK2, lw=1, ls=":")
            for k, grp in enumerate(G):
                t = s[(s.axlambda_um == lam) & (s.condition == cond) & (s.category == grp)]
                t = t.set_index("rho_um").reindex(list(RHOS))
                xs = np.array(RHOS) + (k - 1.5) * 9
                ax.errorbar(xs, t.median_survival, yerr=[t.median_survival - t.ci_low,
                                                         t.ci_high - t.median_survival],
                            color=COL[grp], marker=MARK[grp], ms=7, lw=2, elinewidth=1,
                            capsize=0, mec="white", mew=1.2, label=LABEL[grp])
            ax.set_xticks(RHOS); ax.set_xlim(110, 490); ax.set_ylim(0, top)
            ax.set_title(f"{cond} input, lambda = {lam} µm")
            if c == 0:
                ax.set_ylabel("survival")
            if r == len(LAMBDAS) - 1:
                ax.set_xlabel("rho (µm)")
    axes[0, 0].annotate("1 = all input contrast kept", (115, 1), xytext=(0, 4),
                        textcoords="offset points", fontsize=8, color=INK2)
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, loc="upper left", bbox_to_anchor=(0.01, 0.955), ncol=4,
               fontsize=9)
    n = s[s.n_photos > 0].n_photos
    n_txt = str(int(n.min())) if len(n) and n.min() == n.max() else f"{n.min()}-{n.max()}"
    fig.suptitle("Fig 7. Share of the input's contrast that survives, at each rho and lambda",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.005, f"{model} model, {N_ELECTRODES[implant]} electrodes, run v3. Each "
             f"point: median of {n_txt} photos; bars: 95% bootstrap interval.\nThe headline "
             "numbers use rho = 150 um, lambda = 500 um (PLACEHOLDER: confirm with mentor); "
             "lambda = 500 um is not on this grid.\nSweep values bracket Beyeler et al. 2019's "
             "fitted lambda range and nearly bracket its rho range (see METRICS.md).", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    save_figure(fig, out, dpi=150)
    plt.close(fig)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--source", default=str(SOURCE))
    p.add_argument("--out", default=str(OUT_DIR))
    a = p.parse_args(argv)
    out = Path(a.out)
    summary = summarize(pd.read_csv(a.source))
    save_csv(summary, out / TABLE)
    figure(summary, out / FIGURE)
    print(f"saved {out / TABLE} ({len(summary)} rows), {out / FIGURE}")


if __name__ == "__main__":
    main()
