"""Figures 0-3 for run v2 (figure 4 is made by src/survival.py).

Run from the project root:   python -m src.figures_v2
By default it reads the committed copies in results/run_v2/ and writes PNGs to
results/run_v2/figures_v2/. Use --data and --out to point elsewhere, e.g. after a rerun:
    python -m src.figures_v2 --data results --out results/figures_v2

fig0  headline: share of contrast kept (survival), axon map, medium implant, gray vs edges
fig1  log contrast left in the percept, by group and implant (gray, edges; both models)
fig2  effect of rho and lambda on contrast (medium implant)
fig3  group medians across all 12 rho/lambda settings (medium implant)

The bootstrap intervals and the jitter in fig3 use one random generator (seed 0) in a fixed
order, so the figures are the same on every run.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                 # file output only; set before pyplot is imported
import matplotlib.pyplot as plt      # noqa: E402
import numpy as np                   # noqa: E402
import pandas as pd                  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "results" / "run_v2"
OUT = DATA / "figures_v2"
PROTECTED = PROJECT_ROOT / "results" / "practice_run_v1"   # never written to

G = ["opening", "curb_crossing", "stairs", "landmark"]
LABEL = {"opening": "Openings", "curb_crossing": "Curbs & crossings", "stairs": "Stairs",
         "landmark": "Landmarks"}
COL = {"opening": "#257de0", "curb_crossing": "#f47230", "stairs": "#00b894",
       "landmark": "#f2a600"}
MARK = {"opening": "o", "curb_crossing": "s", "stairs": "^", "landmark": "D"}
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
IMPLANTS = ["low", "medium", "high"]
NEL = {"low": 60, "medium": 240, "high": 960}
FOOT = ("Each point: median of 15 photos per group; bars: 95% bootstrap interval. Placeholder "
        "rho = 150 um, lambda = 500 um (PLACEHOLDER: confirm with mentor).")


def _style():
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                         "grid.linewidth": 0.6, "axes.axisbelow": True, "text.color": INK,
                         "axes.titlesize": 11, "axes.titleweight": "bold"})


def _out(path):
    path = Path(path).resolve()
    if path == PROTECTED.resolve() or PROTECTED.resolve() in path.parents:
        raise ValueError(f"refusing to write into {PROTECTED}: the practice run is frozen")
    return path


def _boot_ci(x, rng, n=5000):
    b = np.median(rng.choice(np.asarray(x), (n, len(x))), axis=1)
    return np.quantile(b, .025), np.quantile(b, .975)


def fig1(run, out, rng):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharey=True)
    for r, model in enumerate(["scoreboard", "axonmap"]):
        for c, cond in enumerate(["gray", "edges"]):
            ax = axes[r, c]
            for k, g in enumerate(G):
                meds, lo, hi = [], [], []
                for lvl in IMPLANTS:
                    x = run[(run.model == model) & (run.condition == cond) &
                            (run.implant == lvl) & (run.category == g)].log_contrast
                    m = np.median(x)
                    a, b = _boot_ci(x, rng)
                    meds.append(m); lo.append(m - a); hi.append(b - m)
                xs = np.arange(3) + (k - 1.5) * 0.07
                ax.errorbar(xs, meds, yerr=[lo, hi], color=COL[g], marker=MARK[g], ms=8, lw=2,
                            capsize=0, elinewidth=1, mec="white", mew=1.2, label=LABEL[g])
                if c == 1:
                    ax.annotate(LABEL[g], (xs[-1], meds[-1]), xytext=(10, 0),
                                textcoords="offset points", va="center", color=INK, fontsize=9)
            ax.set_xticks(range(3), [f"{NEL[l]} el." for l in IMPLANTS])
            ax.set_xlim(-0.3, 2.9)
            ax.set_title(f"{model} model, {cond} input")
            if c == 0:
                ax.set_ylabel("log contrast |log(inside / outside)|")
            ax.set_ylim(bottom=0)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper left", bbox_to_anchor=(0.01, 0.955), ncol=4,
               fontsize=9)
    fig.suptitle("Fig 1. How much the feature stands out in the percept, by group and implant",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.005, FOOT + "\n'highlight' is omitted: it is an idealized upper bound "
             "(high by construction).", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(_out(out / "fig1_log_contrast_by_group_implant.png"), dpi=150)
    plt.close(fig)


def fig2(sweep, out):
    real = sweep[sweep.condition.isin(["gray", "edges"]) & (sweep.implant == "medium")]
    R = [150, 300, 450]
    lam_col = {250: "#84b9f3", 750: "#257de0", 1500: "#0f4a96"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for ax, metric, title in zip(axes, ["log_contrast", "edge_band_log"],
                                 ["Whole-feature contrast (log_contrast)",
                                  "Edge contrast (edge_band_log)"]):
        sb = real[real.model == "scoreboard"].groupby("rho_um")[metric].median().reindex(R)
        ax.plot(R, sb.values, color=INK2, ls="--", lw=2, marker="o", ms=8, mec="white",
                mew=1.2, label="scoreboard (no λ)")
        for lam, col in lam_col.items():
            a = real[(real.model == "axonmap") & (real.axlambda_um == lam)].groupby(
                "rho_um")[metric].median().reindex(R)
            ax.plot(R, a.values, color=col, lw=2, marker="s", ms=8, mec="white", mew=1.2,
                    label=f"axon map, λ = {lam} µm")
        ax.set_xticks(R); ax.set_xlim(130, 470); ax.set_xlabel("rho (µm)")
        ax.set_title(title); ax.set_ylim(bottom=0)
        ax.set_ylabel("median over 60 photos")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper left", bbox_to_anchor=(0.01, 0.93), ncol=4,
               fontsize=9)
    fig.suptitle("Fig 2. Effect of rho and lambda (medium implant, gray + edges pooled)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.01, "Lines: median over all photos and both realistic conditions. "
             "Per-photo changes vary widely (see summary); lambda only applies to the axon map "
             "model.", fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.88))
    fig.savefig(_out(out / "fig2_rho_lambda_effect.png"), dpi=150)
    plt.close(fig)


def fig3(sweep, out, rng):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, cond in zip(axes, ["gray", "edges"]):
        s = sweep[(sweep.condition == cond) & (sweep.implant == "medium")]
        med = s.groupby(["model", "rho_um", "axlambda_um", "category"],
                        dropna=False).log_contrast.median().unstack("category")[G]
        for k, g in enumerate(G):
            y = med[g].values
            x = np.full(len(y), k) + rng.uniform(-0.12, 0.12, len(y))
            ax.scatter(x, y, s=64, color=COL[g], marker=MARK[g], edgecolor="white",
                       linewidth=1.2, zorder=3)
            ax.hlines(np.median(y), k - 0.25, k + 0.25, color=INK, lw=2, zorder=4)
        ax.set_xticks(range(4), [LABEL[g] for g in G]); ax.set_title(f"{cond} input")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("group median log contrast")
    fig.suptitle("Fig 3. Does the group ranking hold across all 12 rho/lambda settings? "
                 "(medium implant)", x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.01, "Each dot: one setting (3 scoreboard rho values + 9 axon map rho x "
             "lambda pairs); dot = median of 15 photos. Black bar: median of the 12 settings.",
             fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(_out(out / "fig3_group_ranking_across_sweep.png"), dpi=150)
    plt.close(fig)


def fig0(summary, out, model="axonmap", implant="medium"):
    """Headline: median survival [95% CI] per group, gray vs edges side by side."""
    s = summary[(summary.metric == "survival_log_contrast") & (summary.model == model) &
                (summary.implant == implant)]
    order = G[::-1]                                    # first group at the top
    xmax = max(1.2, float(np.ceil((s.ci_high.max() + 0.1) * 5) / 5))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)
    for ax, cond, title in zip(axes, ["gray", "edges"], ["Gray input", "Edge input"]):
        t = s[s.condition == cond].set_index("category")
        for y, g in enumerate(order):
            m, lo, hi = t.loc[g, ["median", "ci_low", "ci_high"]]
            ax.plot([lo, hi], [y, y], color=COL[g], lw=2.5, solid_capstyle="round", zorder=2)
            ax.scatter([m], [y], s=110, color=COL[g], marker=MARK[g], edgecolor="white",
                       linewidth=1.5, zorder=3)
            ax.annotate(f"{m:.2f}", (m, y), xytext=(0, 9), textcoords="offset points",
                        ha="center", fontsize=10, color=INK, fontweight="bold", zorder=4,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
        ax.axvline(1, color=INK2, lw=1.2, ls=":", zorder=1)
        ax.set_xlim(0, xmax); ax.set_ylim(-0.6, len(order) - 0.4)
        ax.set_yticks(range(len(order)), [LABEL[g] for g in order])
        ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)
        ax.grid(axis="y", visible=False)
        ax.set_title(title, fontsize=12)
        ax.set_xlabel("share of the photo's contrast kept")
    axes[1].annotate("1 = all kept", (1, len(order) - 0.45), xytext=(4, 0),
                     textcoords="offset points", fontsize=9, color=INK2, va="top")
    fig.suptitle("How much of each feature's contrast survives simulated implant vision",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.875, f"Axon map model, {NEL[implant]}-electrode implant. Dot = median of "
             "15 photos; line = 95% interval.", fontsize=9, color=INK2)
    fig.text(0.01, 0.01, "Exploratory: rho = 150 µm, lambda = 500 µm are placeholders "
             "(PLACEHOLDER: confirm with mentor). Survival = percept contrast / input contrast.",
             fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.87))
    fig.savefig(_out(out / "fig0_headline.png"), dpi=150)
    plt.close(fig)


def make_all(data=DATA, out=OUT):
    """Make fig0-fig3 from the CSVs in `data`, writing PNGs to `out`."""
    data, out = Path(data), _out(out)
    out.mkdir(parents=True, exist_ok=True)
    _style()
    run = pd.read_csv(data / "RUN_v2.csv")
    sweep = pd.read_csv(data / "SWEEP_rho_lambda_v2.csv")
    summary = pd.read_csv(data / "SURVIVAL_summary_v2.csv")
    rng = np.random.default_rng(0)                 # fig1 then fig3, same order every time
    fig1(run, out, rng)
    fig2(sweep, out)
    fig3(sweep, out, rng)
    fig0(summary, out)
    return sorted(p.name for p in out.glob("fig[0-3]_*.png"))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--data", default=str(DATA), help="folder with the v2 CSVs")
    p.add_argument("--out", default=str(OUT), help="folder for the PNGs")
    a = p.parse_args(argv)
    print("saved", make_all(a.data, a.out))


if __name__ == "__main__":
    main()
