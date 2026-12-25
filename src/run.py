"""Run every implant x model x condition for one scene, once per feature mask.

Run from the project root:   python -m src.run
That runs every real scene in data/scenes (SYNTHETIC files skipped) and writes
results/RUN_v2.csv. Nothing is ever written into results/practice_run_v1/.

One row per (implant, model, condition, feature). "gray" and "edges" don't use the mask, so
their percepts are computed once and scored against each feature's mask. "highlight" is
re-simulated for each feature, because its input is the scene multiplied by that mask.
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from src.metrics import (DEFAULT_BAND_WIDTH_DVA, edge_band_contrast, edge_band_log,
                         feature_contrast, log_contrast, michelson_contrast, ssim_score)
from src.simulate import (CONDITIONS, MASK_DIR, PROJECT_ROOT, SCENE_DIR, find_masks,
                          list_real_scenes, load_categories, load_gray, load_mask,
                          load_mask_sources, make_implant, make_model, simulate)

IMPLANT_LEVELS = ("low", "medium", "high")
MODEL_KINDS = ("scoreboard", "axonmap")
OUT = PROJECT_ROOT / "results" / "RUN_v2.csv"
PROTECTED = PROJECT_ROOT / "results" / "practice_run_v1"   # the frozen practice run


def run_scene(scene_path, implants, models, conditions=CONDITIONS, mask_dir=MASK_DIR):
    """Simulate one scene in every condition and score it against every one of its masks.

    Parameters
    ----------
    scene_path : str or Path
    implants : dict  {level: implant}             from make_implant()
    models : dict    {(level, kind): model}       from make_model(kind, implants[level])
    conditions : tuple of condition names
    mask_dir : folder searched with find_masks()

    Returns
    -------
    df : pandas.DataFrame, one row per (implant, model, condition, feature)
    percepts : dict {(level, kind, condition, feature): Percept}
    masks : dict {feature: boolean mask array}
    """
    scene_path = Path(scene_path)
    mask_paths = find_masks(scene_path, mask_dir)
    if not mask_paths:
        raise FileNotFoundError(f"no masks found for {scene_path.name} in {mask_dir}")
    categories = load_categories()
    mask_sources = load_mask_sources()      # from data/photo_credits.csv
    shape = load_gray(scene_path).shape
    masks = {f: load_mask(p, shape=shape) for f, p in mask_paths.items()}   # checks sizes

    rows, percepts = [], {}
    for (lvl, kind), model in models.items():
        implant = implants[lvl]
        shared = {c: simulate(scene_path, None, implant, model, c)
                  for c in conditions if c != "highlight"}
        for feature, mask in masks.items():
            for cond in conditions:
                p = shared[cond] if cond in shared else simulate(
                    scene_path, mask_paths[feature], implant, model, cond)
                percepts[lvl, kind, cond, feature] = p
                rows.append(dict(
                    scene=scene_path.stem, feature=feature,
                    category=categories.get(mask_paths[feature].stem, ""),   # "" = not listed
                    mask_source=mask_sources.get(mask_paths[feature].stem, ""),  # "" = not listed
                    implant=lvl,
                    n_electrodes=implant.n_electrodes, model=kind, condition=cond,
                    feature_contrast=feature_contrast(p, mask, model),
                    log_contrast=log_contrast(p, mask, model),
                    michelson=michelson_contrast(p, mask, model),
                    edge_band_contrast=edge_band_contrast(p, mask, model),
                    edge_band_log=edge_band_log(p, mask, model),
                    ssim=ssim_score(p, scene_path, model),
                    # Read from the model itself so a rho/lambda sweep records the values
                    # each model was built with. In pulse2percept 0.11 they live on
                    # model.spatial, and axlambda is called `lam` (axon map only).
                    rho_um=float(model.spatial.rho),
                    axlambda_um=float(model.spatial.lam) if kind == "axonmap" else np.nan,
                    step_dva=float(model.spatial.step),          # also on model.spatial
                    band_width_dva=DEFAULT_BAND_WIDTH_DVA))
    return pd.DataFrame(rows), percepts, masks


def run_all(scenes=None, levels=IMPLANT_LEVELS, kinds=MODEL_KINDS, conditions=CONDITIONS,
            scene_dir=SCENE_DIR, mask_dir=MASK_DIR):
    """run_scene for every scene (default: every real scene in scene_dir), default models.

    Returns one DataFrame; nothing is saved here.
    """
    scenes = list_real_scenes(scene_dir) if scenes is None else [Path(s) for s in scenes]
    if not scenes:
        raise FileNotFoundError(f"no real scenes in {scene_dir}")
    implants = {lvl: make_implant(lvl, verbose=False) for lvl in levels}
    models = {(lvl, k): make_model(k, implants[lvl]) for lvl in levels for k in kinds}
    frames = []
    for i, scene in enumerate(scenes, 1):
        df, _, _ = run_scene(scene, implants, models, conditions=conditions, mask_dir=mask_dir)
        frames.append(df)
        print(f"[{i}/{len(scenes)}] {scene.name}  rows={len(df)}", flush=True)
    return pd.concat(frames, ignore_index=True)


def save_results(df, out):
    """Save df to out as CSV, refusing any path inside results/practice_run_v1/."""
    out = Path(out).resolve()
    if out == PROTECTED.resolve() or PROTECTED.resolve() in out.parents:
        raise ValueError(f"refusing to write into {PROTECTED}: the practice run is frozen")
    df.to_csv(out, index=False)
    print("saved", out, f"({len(df)} rows)")


def main():
    warnings.simplefilter("ignore", UserWarning)   # rho wider than electrode spacing, expected
    save_results(run_all(), OUT)


if __name__ == "__main__":
    main()
