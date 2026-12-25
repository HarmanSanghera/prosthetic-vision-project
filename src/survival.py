"""Survival: how much of the input's contrast is left in the percept.

Run from the project root (after src.run, src.sweep and src.baseline):
    python -m src.survival

survival = percept value / baseline value, for log_contrast and edge_band_log, where the
baseline is the same metric on the input image before simulation (src/baseline.py).
1 = all of the input's contrast survived; 0.5 = half; > 1 = the percept has more contrast
than the input (possible, e.g. when blur removes clutter around a feature).

Reads (never modifies):  results/RUN_v2.csv, results/SWEEP_rho_lambda_v2.csv,
                         results/BASELINE_v2.csv
Writes:  results/SURVIVAL_RUN_v2.csv, results/SURVIVAL_SWEEP_v2.csv   (originals + new columns)
         results/SURVIVAL_summary_v2.csv   (medians with 95% bootstrap intervals)
         results/figures_v2/fig4_survival_by_group.png

Caveats written into the outputs: survival is undefined for "highlight" log_contrast (its
baseline is NaN by construction), and very small baselines make survival very large, so
medians (not means) are reported. `direction_flipped` marks rows where the feature is darker
than its surroundings in the input but brighter in the percept, or the reverse; the log
metrics are absolute values and would hide that.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                 # file output only; set before pyplot is imported
import matplotlib.pyplot as plt      # noqa: E402
import numpy as np                   # noqa: E402
import pandas as pd                  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT_ROOT / "results"
PROTECTED = RESULTS / "practice_run_v1"          # the frozen practice run; never written to
METRICS = ("log_contrast", "edge_band_log")
GROUPS = ("opening", "curb_crossing", "stairs", "landmark")
IMPLANTS = ("low", "medium", "high")
N_ELECTRODES = {"low": 60, "medium": 240, "high": 960}


def _check_writable(path):
    path = Path(path).resolve()
    if path == PROTECTED.resolve() or PROTECTED.resolve() in path.parents:
        raise ValueError(f"refusing to write into {PROTECTED}: the practice run is frozen")
    return path


def add_survival(df, baseline):
    """Join baseline values (by scene, feature, condition) and add survival columns.

    Every row of df must find exactly one baseline row; otherwise this raises.
    """
    key = ["scene", "feature", "condition"]
    if baseline.duplicated(key).any():
        raise ValueError("baseline has duplicate (scene, feature, condition) rows")
    base = baseline[key + ["feature_contrast", *METRICS]].rename(
        columns={c: f"baseline_{c}" for c in ["feature_contrast", *METRICS]})
    out = df.merge(base, on=key, how="left", validate="many_to_one", indicator=True)
    missing = out["_merge"] != "both"
    if missing.any():
        raise ValueError(f"{int(missing.sum())} rows have no baseline, e.g. "
                         f"{out.loc[missing, key].head(3).to_dict('records')}")
    out = out.drop(columns="_merge")
    for m in METRICS:
        b = out[f"baseline_{m}"]
        out[f"survival_{m}"] = np.where(b > 0, out[m] / b, np.nan)
    # darker-in-input but brighter-in-percept (or the reverse); NaN baseline -> False
    out["direction_flipped"] = ((out["feature_contrast"] - 1) *
                                (out["baseline_feature_contrast"] - 1) < 0)
    return out


def bootstrap_median(x, n=5000, seed=0):
    """Median and 95% percentile-bootstrap interval of x (NaN dropped)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan, 0
    rng = np.random.default_rng(seed)
    boots = np.median(rng.choice(x, (n, len(x))), axis=1)
    return float(np.median(x)), float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975)), len(x)


def summarize(run_surv):
    """Median survival [95% CI] by metric x model x condition x implant x group."""
    rows = []
    for (model, cond, implant, group), g in run_surv.groupby(
            ["model", "condition", "implant", "category"]):
        for m in METRICS:
            med, lo, hi, n = bootstrap_median(g[f"survival_{m}"])
            rows.append(dict(metric=f"survival_{m}", model=model, condition=cond,
                             implant=implant, category=group, median=med, ci_low=lo,
                             ci_high=hi, n_photos=n))
    return pd.DataFrame(rows)


def figure(summary, out):
    """Median survival of log_contrast by group and implant; rows = model, cols = condition."""
    col = {"opening": "#257de0", "curb_crossing": "#f47230", "stairs": "#00b894",
           "landmark": "#f2a600"}
    mark = {"opening": "o", "curb_crossing": "s", "stairs": "^", "landmark": "D"}
    label = {"opening": "Openings", "curb_crossing": "Curbs & crossings", "stairs": "Stairs",
             "landmark": "Landmarks"}
    ink, ink2 = "#191919", "#666666"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": ink2,
                         "xtick.color": ink2, "ytick.color": ink2, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.color": "#e7e7e7",
                         "grid.linewidth": 0.6, "axes.axisbelow": True, "text.color": ink,
                         "axes.titlesize": 11, "axes.titleweight": "bold"})
    s = summary[summary.metric == "survival_log_contrast"]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.8), sharey=True)
    for r, model in enumerate(["scoreboard", "axonmap"]):
        for c, cond in enumerate(["gray", "edges"]):
            ax = axes[r, c]
            ax.axhline(1, color=ink2, lw=1, ls=":")
            for k, g in enumerate(GROUPS):
                t = s[(s.model == model) & (s.condition == cond) & (s.category == g)]
                t = t.set_index("implant").loc[list(IMPLANTS)]
                xs = np.arange(3) + (k - 1.5) * 0.07
                ax.errorbar(xs, t["median"], yerr=[t["median"] - t.ci_low, t.ci_high - t["median"]],
                            color=col[g], marker=mark[g], ms=8, lw=2, elinewidth=1, capsize=0,
                            mec="white", mew=1.2, label=label[g])
            ax.set_xticks(range(3), [f"{N_ELECTRODES[i]} el." for i in IMPLANTS])
            ax.set_xlim(-0.3, 2.3)
            ax.set_title(f"{model} model, {cond} input")
            if c == 0:
                ax.set_ylabel("survival = percept / input log contrast")
            ax.set_ylim(bottom=0)
    axes[0, 0].annotate("1 = all input contrast kept", (-0.27, 1), xytext=(0, 4),
                        textcoords="offset points", ha="left", fontsize=8, color=ink2)
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, loc="upper left", bbox_to_anchor=(0.01, 0.955), ncol=4,
               fontsize=9)
    fig.suptitle("Fig 4. Share of the input's contrast that survives, by group and implant",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.005, "Each point: median of 15 photos; bars: 95% bootstrap interval. "
             "rho = 150 um, lambda = 500 um (PLACEHOLDER: confirm with mentor).\n'highlight' "
             "is omitted: its input has no contrast outside the feature, so survival is "
             "undefined.", fontsize=8, color=ink2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(_check_writable(out), dpi=150)
    plt.close(fig)


def main():
    baseline = pd.read_csv(RESULTS / "BASELINE_v2.csv")
    run = add_survival(pd.read_csv(RESULTS / "RUN_v2.csv"), baseline)
    sweep = add_survival(pd.read_csv(RESULTS / "SWEEP_rho_lambda_v2.csv"), baseline)
    run.to_csv(_check_writable(RESULTS / "SURVIVAL_RUN_v2.csv"), index=False)
    sweep.to_csv(_check_writable(RESULTS / "SURVIVAL_SWEEP_v2.csv"), index=False)
    summary = summarize(run)
    summary.to_csv(_check_writable(RESULTS / "SURVIVAL_summary_v2.csv"), index=False)
    (RESULTS / "figures_v2").mkdir(exist_ok=True)
    figure(summary, RESULTS / "figures_v2" / "fig4_survival_by_group.png")
    print(f"saved SURVIVAL_RUN_v2.csv ({len(run)} rows), SURVIVAL_SWEEP_v2.csv ({len(sweep)} "
          f"rows), SURVIVAL_summary_v2.csv, figures_v2/fig4_survival_by_group.png")


if __name__ == "__main__":
    main()
