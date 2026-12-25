"""Run every implant x model x condition for one scene, once per feature mask.

One row per (implant, model, condition, feature). "gray" and "edges" don't use the mask, so
their percepts are computed once and scored against each feature's mask. "highlight" is
re-simulated for each feature, because its input is the scene multiplied by that mask.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from src.metrics import (DEFAULT_BAND_WIDTH_DVA, edge_band_contrast, edge_band_log,
                         feature_contrast, log_contrast, michelson_contrast, ssim_score)
from src.simulate import (CONDITIONS, MASK_DIR, find_masks, load_categories, load_gray,
                          load_mask, simulate)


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
