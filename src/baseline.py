"""Baseline: how much contrast each feature has in the input image, BEFORE simulation.

Run from the project root:   python -m src.baseline
Writes results/BASELINE_<tag>.csv (tag from src/outputs.py, currently v3): one row per real
scene x condition (gray, edges, highlight).

Dividing a percept's contrast by this baseline gives "survival": the share of the input's
contrast that is still there after the implant and model (see src/survival.py).

How it stays comparable with the percept metrics
------------------------------------------------
The metric functions in src/metrics.py score a percept on the model's percept grid: the mask
is mapped onto that grid, only points over the implant footprint count, and the edge band is
drawn in dva. To use the very same functions and pixels, the input image is resampled onto
the same grid (metrics.image_to_percept_grid, bilinear) and wrapped so it looks like a
percept. log_contrast and edge_band_log are then called unchanged.

The grid samples the 1800-px-wide image only every ~6 pixels, so thin lines (the "edges"
condition, thin curb masks) would alias. The image is therefore blurred at the grid's own
sampling scale first, with the same rule as antialias_for_implant: sigma = (scale - 1) / 2,
scale = image pixels per grid step, measured from the grid itself. (A check on
curbs_crossings_16 / edges: without it, log_contrast moved by ~27% with a small blur.)

The input image is exactly what src.simulate.load_stimulus returns for each condition, i.e.
what the pipeline feeds the implant, but BEFORE antialias_for_implant. That blur depends on
the implant, and the baseline must be one value per scene x condition; its loss therefore
counts as part of what the implant loses.

The grid depends only on the model's xrange, yrange and step and on the implant's outermost
electrodes, which all three implants share (tests check this). So any model built with the
default grid gives the same baseline.

"highlight": everything outside the mask is zero in the input by construction, so the
whole-feature ratio (feature_contrast, log_contrast) is undefined. Resampling leaks a sliver
of feature brightness just past the mask edge, which would give huge, meaningless ratios
(e.g. 9000x), so those two are set to NaN for highlight. The edge band's "outside" includes
the feature interior, so edge_band_* stays defined, except for masks so thin that all of
the feature lies inside the band (then it is NaN too).
"""
import warnings
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter

from src.metrics import (DEFAULT_BAND_WIDTH_DVA, edge_band_contrast, edge_band_log,
                         feature_contrast, image_to_percept_grid, log_contrast)
from src.run import save_results
from src.outputs import output_paths
from src.simulate import (CONDITIONS, MASK_DIR, PHOTO_INFO_COLUMNS, SCENE_DIR, _img_shape,
                          find_masks, list_real_scenes, load_categories, load_mask,
                          load_photo_info, load_stimulus, make_implant, make_model,
                          photo_info_for)

OUT = output_paths()["baseline"]


def grid_step_pixels(shape, model):
    """Median number of image pixels between neighboring percept-grid points (rows, cols).

    Measured by resampling the pixel-index images themselves onto the grid, so it uses the
    exact image-to-grid mapping of image_to_percept_grid (the Watson map makes it vary a
    little across the field; the median is used).
    """
    h, w = shape
    rows = image_to_percept_grid(np.repeat(np.arange(h, dtype=float)[:, None], w, 1), model, 1)
    cols = image_to_percept_grid(np.repeat(np.arange(w, dtype=float)[None, :], h, 0), model, 1)
    return (float(np.nanmedian(np.abs(np.diff(rows, axis=0)))),
            float(np.nanmedian(np.abs(np.diff(cols, axis=1)))))


def image_as_percept(img, model, antialias=True):
    """Put a 2D input image on the model's percept grid, shaped like Percept.data.

    antialias : blur at the grid's sampling scale first (see the module docstring).
    Returns an object with a ``.data`` array of shape (rows, cols, 1), which is all the
    metric functions read. Points off the implant footprint are NaN (never used by them).
    """
    img = np.asarray(img, dtype=float)
    if antialias:
        scale = grid_step_pixels(img.shape, model)
        sigma = tuple(max((s - 1) / 2, 0) for s in scale)
        img = gaussian_filter(img, sigma=sigma, mode="nearest")
    grid = image_to_percept_grid(img, model, order=1)       # bilinear, as for photos
    return SimpleNamespace(data=grid[..., np.newaxis])


def input_image(scene_path, condition, mask_path):
    """The 2D image the pipeline gives the implant for this condition (before anti-aliasing)."""
    stim = load_stimulus(scene_path, condition, mask_path=mask_path)
    return stim.data.reshape(_img_shape(stim))


def baseline_scene(scene_path, model, conditions=CONDITIONS, mask_dir=MASK_DIR):
    """Baseline metrics for every mask of one scene, one row per (feature, condition)."""
    masks = find_masks(scene_path, mask_dir)
    if not masks:
        raise FileNotFoundError(f"no masks found for {scene_path.name} in {mask_dir}")
    rows = []
    for feature, mask_path in masks.items():
        for cond in conditions:
            img = input_image(scene_path, cond, mask_path)
            mask = load_mask(mask_path, shape=img.shape)
            p = image_as_percept(img, model)
            undefined = cond == "highlight"      # outside is zero by construction (docstring)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                warnings.simplefilter("ignore", UserWarning)        # thin-mask band NaN
                rows.append(dict(
                    scene=scene_path.stem, feature=feature, condition=cond,
                    feature_contrast=np.nan if undefined else feature_contrast(p, mask, model),
                    log_contrast=np.nan if undefined else log_contrast(p, mask, model),
                    edge_band_contrast=edge_band_contrast(p, mask, model),
                    edge_band_log=edge_band_log(p, mask, model),
                    step_dva=float(model.spatial.step),
                    band_width_dva=DEFAULT_BAND_WIDTH_DVA))
    return rows


def run_baseline(scenes=None, scene_dir=SCENE_DIR, mask_dir=MASK_DIR, model=None,
                 conditions=CONDITIONS):
    """Baseline for every scene (default: every real scene in scene_dir). Nothing is saved."""
    scenes = list_real_scenes(scene_dir) if scenes is None else list(scenes)
    if not scenes:
        raise FileNotFoundError(f"no real scenes in {scene_dir}")
    if model is None:      # only its grid is used; see the module docstring
        model = make_model("scoreboard", make_implant("medium", verbose=False))
    categories, info = load_categories(), load_photo_info()
    rows = []
    for scene in scenes:
        for r in baseline_scene(scene, model, conditions, mask_dir):
            stem = find_masks(scene, mask_dir)[r["feature"]].stem
            rows.append(dict(r, category=categories.get(stem, ""), **photo_info_for(info, stem)))
    cols = ["scene", "feature", "category", *PHOTO_INFO_COLUMNS, "condition",
            "feature_contrast", "log_contrast", "edge_band_contrast", "edge_band_log",
            "step_dva", "band_width_dva"]
    return pd.DataFrame(rows)[cols]


def main():
    warnings.simplefilter("ignore", UserWarning)
    save_results(run_baseline(), OUT)


if __name__ == "__main__":
    main()
