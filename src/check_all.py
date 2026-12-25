"""PIPELINE CHECK on every scene: catch crashes, misaligned masks and odd values early.

Run from the project root:   python -m src.check_all
Writes (all prefixed CHECK_, these are checks, not findings):
    results/CHECK_metrics.csv    every metric, all scenes x features x 18 conditions
    results/CHECK_flags.csv      one row per flagged value (rules below, fixed before running)
    results/CHECK_overlays.png   scene + mask and percept + mask, medium implant, scoreboard, gray

Flag rules
----------
* any metric NaN or infinite (any condition)
* gray / edges: log_contrast or edge_band_log > 2.3 (a ratio beyond 10x either way), ssim < 0
* highlight (an idealized upper bound): log_contrast > 4.6 (beyond 100x)
* mask covering < 0.5% or > 50% of the implant footprint; a percept that is all zero
"""
import time
import traceback
import warnings

import numpy as np
import pandas as pd
import pulse2percept  # noqa: F401  (import before pyplot: it sets the matplotlib backend)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.metrics import mask_to_percept_grid  # noqa: E402
from src.outputs import save_csv, save_figure  # noqa: E402
from src.run import run_scene  # noqa: E402
from src.simulate import (PROJECT_ROOT, assign_masks, load_gray, make_implant,  # noqa: E402
                          make_model)

METRICS = ["feature_contrast", "log_contrast", "michelson", "edge_band_contrast",
           "edge_band_log", "ssim"]
OUT = PROJECT_ROOT / "results"


def flag_rows(df, coverage):
    flags = []
    for r in df.itertuples():
        where = dict(scene=r.scene, feature=r.feature, implant=r.implant, model=r.model,
                     condition=r.condition)
        for m in METRICS:
            v = getattr(r, m)
            if not np.isfinite(v):
                flags.append({**where, "metric": m, "value": v, "rule": "NaN or infinite"})
        if r.condition in ("gray", "edges"):
            for m in ("log_contrast", "edge_band_log"):
                v = getattr(r, m)
                if np.isfinite(v) and v > 2.3:
                    flags.append({**where, "metric": m, "value": v, "rule": "> 2.3 (10x)"})
            if np.isfinite(r.ssim) and r.ssim < 0:
                flags.append({**where, "metric": "ssim", "value": r.ssim, "rule": "< 0"})
        elif np.isfinite(r.log_contrast) and r.log_contrast > 4.6:
            flags.append({**where, "metric": "log_contrast", "value": r.log_contrast,
                          "rule": "highlight > 4.6 (100x)"})
    for (scene, feature), frac in coverage.items():
        if not 0.005 <= frac <= 0.5:
            flags.append(dict(scene=scene, feature=feature, implant="medium", model="scoreboard",
                              condition="-", metric="mask_footprint_fraction", value=frac,
                              rule="outside 0.5%-50%"))
    return pd.DataFrame(flags)


def main():
    warnings.simplefilter("ignore", UserWarning)
    implants = {l: make_implant(l, verbose=False) for l in ("low", "medium", "high")}
    models = {(l, k): make_model(k, implants[l]) for l in implants
              for k in ("scoreboard", "axonmap")}
    assigned, orphans = assign_masks()
    scenes = [s for s in assigned if "synthetic" not in s.name.lower()]
    print(f"{len(scenes)} scenes, {sum(len(assigned[s]) for s in scenes)} masks, "
          f"orphan masks: {[o.name for o in orphans]}", flush=True)

    frames, panels, coverage, crashes = [], [], {}, []
    m_med = models["medium", "scoreboard"]
    for s in scenes:
        t0 = time.perf_counter()
        try:
            df, percepts, masks = run_scene(s, implants, models)
        except Exception as e:                      # a crash is exactly what we want to see
            crashes.append((s.name, repr(e)))
            traceback.print_exc()
            continue
        frames.append(df)
        for (lvl, kind, cond, feat), p in percepts.items():
            if not p.data.max() > 0:
                crashes.append((s.name, f"all-zero percept {lvl}/{kind}/{cond}/{feat}"))
        for feat, mask in masks.items():
            g = mask_to_percept_grid(mask, m_med)
            coverage[s.stem, feat] = float(np.nanmean(g))
            panels.append((s, feat, mask, g, percepts["medium", "scoreboard", "gray", feat]))
        print(f"{s.stem:14s} {len(masks)} mask(s)  {time.perf_counter() - t0:5.1f} s", flush=True)

    df = pd.concat(frames, ignore_index=True)
    df["mask_footprint_fraction"] = [coverage[r.scene, r.feature] for r in df.itertuples()]
    save_csv(df, OUT / "CHECK_metrics.csv")
    flags = flag_rows(df, coverage)
    save_csv(flags, OUT / "CHECK_flags.csv")

    # Overlay figure: per mask, scene + mask outline, then percept + mapped mask outline.
    n_per_row = 3
    rows = int(np.ceil(len(panels) / n_per_row))
    fig, axes = plt.subplots(rows, 2 * n_per_row, figsize=(6 * n_per_row, 1.9 * rows))
    axes = np.atleast_2d(axes)
    grid = m_med.spatial.grid
    ext = [grid.x[0, 0], grid.x[0, -1], grid.y[-1, 0], grid.y[0, 0]]
    for i, (s, feat, mask, g, p) in enumerate(panels):
        a1, a2 = axes[i // n_per_row, 2 * (i % n_per_row)], axes[i // n_per_row, 2 * (i % n_per_row) + 1]
        a1.imshow(load_gray(s), cmap="gray", vmin=0, vmax=1)
        a1.contour(mask, levels=[0.5], colors="red", linewidths=1)
        a1.set_title(f"{s.stem} / {feat}", fontsize=8)
        fr = p.data[..., 0]
        a2.imshow(fr, cmap="gray", vmin=0, vmax=fr.max(), origin="upper", extent=ext)
        a2.contour(grid.x, grid.y, np.nan_to_num(g), levels=[0.5], colors="red", linewidths=1)
        a2.set_xlim(-10.5, 10.5); a2.set_ylim(-6.3, 6.3)
        a2.set_title("percept: medium / scoreboard / gray", fontsize=7)
    for a in axes.ravel():
        a.set_xticks([]); a.set_yticks([])
    for a in axes.ravel()[2 * len(panels):]:
        a.axis("off")
    fig.suptitle("PIPELINE CHECK (not findings): masks over scenes and percepts", y=1.0)
    plt.tight_layout()
    save_figure(fig, OUT / "CHECK_overlays.png", dpi=80, bbox_inches="tight")

    print(f"\nrows: {len(df)}  crashes/all-zero: {crashes}  flags: {len(flags)}")
    if len(flags):
        print(flags.to_string(index=False))
    print("saved results/CHECK_metrics.csv, CHECK_flags.csv, CHECK_overlays.png")


if __name__ == "__main__":
    main()
