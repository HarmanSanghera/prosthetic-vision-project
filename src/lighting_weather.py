"""Survival by lighting and weather (new in run v3).

Run from the project root (after src.survival):   python -m src.lighting_weather
(also step 6 of python -m src.pipeline)

Reads (never modifies):  results/SURVIVAL_RUN_<tag>.csv
Writes:  results/SURVIVAL_by_lighting_weather_<tag>.csv
         results/figures_<tag>/fig5_survival_by_lighting_weather.png

For every model x implant x condition (gray, edges) and every lighting level (day, dusk,
night, indoor) or weather level, the table gives the median survival of log_contrast with
a 95% bootstrap interval (same method as src/survival.py), the number of photos in that cell
and how many of them come from each feature group. Lighting and weather are not balanced
across groups (e.g. most indoor photos are stairs), so a difference between lighting levels
can be a difference between groups; the group counts are there to make that visible.
'highlight' is left out: its survival is undefined (see src/survival.py).
"""
import argparse

import matplotlib
matplotlib.use("Agg")                 # file output only; set before pyplot is imported
import matplotlib.pyplot as plt      # noqa: E402
import numpy as np                   # noqa: E402
import pandas as pd                  # noqa: E402

from src.outputs import RESULTS, RUN_TAG, output_paths, save_csv, save_figure  # noqa: E402
from src.survival import GROUPS, N_ELECTRODES, bootstrap_median  # noqa: E402

FACTORS = {
    "lighting": ["day", "dusk", "night", "indoor"],
    "weather": ["sunny", "clear", "overcast", "fog", "rain", "snow", "indoor"],
}
CONDITIONS = ("gray", "edges")
METRIC = "survival_log_contrast"
SMALL_N = 10          # cells with fewer photos are drawn hollow and flagged in the table


def _levels(factor, present):
    """Known levels in their fixed order, then any unexpected ones (sorted)."""
    known = [lv for lv in FACTORS[factor] if lv in present]
    return known + sorted(set(present) - set(known))


def summarize(run_surv):
    """One row per factor x level x model x implant x condition, with n and group mix."""
    df = run_surv[run_surv.condition.isin(CONDITIONS)]
    for factor in FACTORS:
        if df[factor].isna().any():
            raise ValueError(f"{int(df[factor].isna().sum())} rows have no {factor}")
    rows = []
    for factor in FACTORS:
        for (model, implant, cond), d in df.groupby(["model", "implant", "condition"]):
            for level in _levels(factor, d[factor].unique()):
                g = d[d[factor] == level]
                med, lo, hi, n = bootstrap_median(g[METRIC])
                photos = g.drop_duplicates("scene")
                mix = photos.category.value_counts()
                rows.append(dict(factor=factor, level=level, model=model, implant=implant,
                                 condition=cond, median=med, ci_low=lo, ci_high=hi,
                                 n_values=n, n_photos=len(photos), small_n=len(photos) < SMALL_N,
                                 **{f"n_{grp}": int(mix.get(grp, 0)) for grp in GROUPS}))
    return pd.DataFrame(rows)


def figure(summary, out, model="axonmap", implant="medium"):
    """Rows: lighting, weather. Columns: gray, edges. Dot = median, line = 95% interval."""
    ink, ink2, dot = "#191919", "#666666", "#257de0"
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": ink2,
                         "xtick.color": ink2, "ytick.color": ink2, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.color": "#e7e7e7",
                         "grid.linewidth": 0.6, "axes.axisbelow": True, "text.color": ink,
                         "axes.titlesize": 11, "axes.titleweight": "bold"})
    s = summary[(summary.model == model) & (summary.implant == implant)]
    xmax = max(1.2, float(np.ceil((s.ci_high.max() + 0.1) * 5) / 5)) if len(s) else 1.2
    heights = [max(len(s[s.factor == f].level.unique()), 1) for f in FACTORS]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=True,
                             gridspec_kw={"height_ratios": heights})
    for r, factor in enumerate(FACTORS):
        for c, cond in enumerate(CONDITIONS):
            ax = axes[r, c]
            t = s[(s.factor == factor) & (s.condition == cond)].set_index("level")
            levels = _levels(factor, list(t.index))[::-1]          # first level at the top
            for y, lv in enumerate(levels):
                m, lo, hi, small = t.loc[lv, ["median", "ci_low", "ci_high", "small_n"]]
                ax.plot([lo, hi], [y, y], color=dot, lw=2.5, solid_capstyle="round", zorder=2)
                ax.scatter([m], [y], s=90, zorder=3, linewidth=1.5,
                           color="white" if small else dot, edgecolor=dot)
                ax.annotate(f"{m:.2f}", (m, y), xytext=(0, 8), textcoords="offset points",
                            ha="center", fontsize=9, color=ink, zorder=4,
                            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"))
            ax.axvline(1, color=ink2, lw=1.2, ls=":", zorder=1)
            ax.set_yticks(range(len(levels)),
                          [f"{lv} (n={int(t.loc[lv, 'n_photos'])})" for lv in levels])
            ax.set_ylim(-0.6, len(levels) - 0.4)
            ax.tick_params(axis="y", length=0, labelcolor=ink)
            ax.grid(axis="y", visible=False)
            ax.set_xlim(0, xmax)
            ax.set_title(f"{factor}, {cond} input")
            if r == 1:
                ax.set_xlabel("share of the photo's contrast kept (survival)")
    fig.suptitle("Fig 5. Share of the input's contrast that survives, by lighting and weather",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.948, f"{model} model, {N_ELECTRODES[implant]}-electrode implant. "
             "Dot = median; line = 95% bootstrap interval; n = photos. Hollow dot: fewer than "
             f"{SMALL_N} photos.", fontsize=9, color=ink2)
    fig.text(0.01, 0.005, "Lighting and weather are not balanced across feature groups (e.g. "
             "most indoor photos are stairs), so these are not controlled comparisons.\n"
             "rho = 150 um, lambda = 500 um (PLACEHOLDER: confirm with mentor).",
             fontsize=8, color=ink2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    save_figure(fig, out, dpi=150)
    plt.close(fig)


FIGURE_NAME = "fig5_survival_by_lighting_weather.png"


def run(results=RESULTS, tag=RUN_TAG):
    """Read SURVIVAL_RUN_<tag>.csv, write the lighting/weather table and fig 5."""
    paths = output_paths(tag, results)
    summary = summarize(pd.read_csv(paths["survival_run"]))
    save_csv(summary, paths["lighting_weather"])
    figure(summary, paths["figures"] / FIGURE_NAME)
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tag", default=RUN_TAG)
    p.add_argument("--data", default=str(RESULTS))
    a = p.parse_args(argv)
    summary = run(a.data, a.tag)
    paths = output_paths(a.tag, a.data)
    print(f"saved {paths['lighting_weather'].name} ({len(summary)} rows), "
          f"{paths['figures'].name}/{FIGURE_NAME}")


if __name__ == "__main__":
    main()
