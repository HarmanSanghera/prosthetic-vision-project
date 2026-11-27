"""Metrics: how much of a feature survives in a simulated percept?

How an image pixel is matched to a point in the percept (pulse2percept 0.11.0)
------------------------------------------------------------------------------
A percept is NOT a resized copy of the photo. Three coordinate systems are involved:

1. **Image pixels** (row, col): the scene photo and its mask.
2. **Retina, in microns** (x_ret, y_ret): where the electrodes are. When an image is given to
   an implant, pulse2percept stretches it so its corners land on the implant's outermost
   electrode centers (``Implant.reshape_stim``): column 0 -> leftmost electrode x, last column
   -> rightmost x, row 0 -> smallest electrode y, last row -> largest y. In between it is
   linear.
3. **Visual field, in degrees** (x_dva, y_dva): where the percept is drawn. The model's grid
   holds, for every percept pixel, both its dva position and the matching retinal position.
   That conversion is the nonlinear Watson (2014) retinotopic map, the same one the model
   uses to place phosphenes. It lives in ``model.spatial.grid.ret``.

So to find which image pixel sits "behind" each percept pixel, we:
  (a) read that percept pixel's retinal position from ``model.spatial.grid.ret``, and
  (b) undo the linear stretch from step 2 to get a (row, col) in the image.
We never convert degrees to microns ourselves. We reuse the exact numbers the model
used, so the mask lines up with the percept by construction.

Percept pixels whose position falls outside the image (i.e. outside the implant's electrode
footprint) get NaN. They are left out of the metrics: no electrode sits there, so the only
light there is blur spilling over from the edge of the array.
"""
import warnings

import numpy as np
from pulse2percept.units import um
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.metrics import structural_similarity

from src.simulate import load_gray


def _check_default_placement(model):
    """The mapping assumes the implant is centered on the fovea and not rotated."""
    pos = np.asarray(model.spatial.implant_position, dtype=float)
    rot = float(model.spatial.implant_rotation)
    if np.any(pos != 0) or rot != 0:
        raise NotImplementedError("image_to_percept_grid assumes implant_position=(0, 0) and "
                                  "implant_rotation=0 (the make_model defaults).")


def image_to_percept_grid(img, model, order=0):
    """Resample a 2D image (scene or mask) onto a model's percept grid.

    Parameters
    ----------
    img : 2D array, shape (rows, cols)
        Image in pixel coordinates, the same image size that was given to the implant.
    model : ScoreboardModel or AxonMapModel
        A built model from make_model(). Its implant defines the image-to-retina stretch.
    order : int
        Interpolation: 0 = nearest pixel (use for masks, so they stay 0/1), 1 = bilinear (use
        for photos).

    Returns
    -------
    out : 2D float array, same shape as one frame of ``percept.data``
        The image value behind each percept pixel, or NaN outside the implant footprint.
    """
    _check_default_placement(model)
    img = np.asarray(img, dtype=float)
    h, w = img.shape

    # Retinal position (um) of every percept pixel. Same array the model computed with.
    ret = model.spatial.grid.ret
    x_ret, y_ret = ret.x, ret.y

    # The image corners sit on the outermost electrode centers (Implant.reshape_stim):
    xyz = model.implant.electrode_array.coordinates(um)
    x_min, x_max = xyz[:, 0].min(), xyz[:, 0].max()
    y_min, y_max = xyz[:, 1].min(), xyz[:, 1].max()

    # Undo that linear stretch: retina (um) -> fractional (row, col) in the image.
    col = (x_ret - x_min) / (x_max - x_min) * (w - 1)
    row = (y_ret - y_min) / (y_max - y_min) * (h - 1)

    out = map_coordinates(img, [row.ravel(), col.ravel()], order=order, mode="constant",
                          cval=np.nan).reshape(x_ret.shape)
    # map_coordinates can round edge points back inside; mark everything off-image as NaN:
    outside = (col < 0) | (col > w - 1) | (row < 0) | (row > h - 1)
    out[outside] = np.nan
    return out


def mask_to_percept_grid(mask, model):
    """Map a binary feature mask onto the percept grid: 1 = feature, 0 = not, NaN = off-implant."""
    return image_to_percept_grid((np.asarray(mask) > 0.5).astype(float), model, order=0)


def _frame(percept):
    """Return the brightest time frame of a percept as a 2D array (same choice as Percept.plot)."""
    data = percept.data
    return data[..., int(np.argmax(data.max(axis=(0, 1))))]


def feature_contrast(percept, mask, model):
    """Mean percept brightness inside the feature divided by mean brightness outside it.

    Parameters
    ----------
    percept : pulse2percept Percept
        Output of simulate().
    mask : 2D bool/0-1 array, shape of the scene image
        The hand-drawn feature mask (True = doorway / curb / step).
    model : the model that produced the percept (needed for the coordinate mapping).

    Returns
    -------
    ratio : float
        > 1: the feature is brighter than its surroundings. About 1: indistinguishable.
        < 1: darker. NaN if the feature covers no percept pixels, or the surroundings have
        (near-)zero brightness, so the ratio is undefined.

    Notes
    -----
    Only percept pixels inside the implant footprint are counted (see the module docstring).
    The ratio doesn't change if the brightness scale changes (e.g. the encoder's 0-50 uA
    versus relative 0-1 drive).
    """
    frame = _frame(percept)
    grid_mask = mask_to_percept_grid(mask, model)
    inside = grid_mask == 1
    outside = grid_mask == 0           # NaN (off-implant) is neither
    if not inside.any() or not outside.any():
        warnings.warn("feature_contrast: mask covers no (or all) percept pixels; returning NaN")
        return float("nan")
    mean_in = float(frame[inside].mean())
    mean_out = float(frame[outside].mean())
    if mean_out <= 1e-12:
        return float("nan")
    return mean_in / mean_out


def ssim_score(percept, original, model, blur_sigma_dva=1.0):
    """Structural similarity (SSIM) between a percept and a blurred copy of the original scene.

    Parameters
    ----------
    percept : Percept
        Output of simulate().
    original : str/Path or 2D array
        The ORIGINAL scene (not the preprocessed one), as a path or a grayscale array in [0, 1].
        We ask how much of the real scene's structure survives, whatever the preprocessing.
    model : the model that produced the percept.
    blur_sigma_dva : float
        Gaussian blur applied to the reference, in degrees of visual angle.
        PLACEHOLDER: confirm with mentor. It stands for "the best an ideal low-resolution
        viewer could do". Results depend on this choice.

    Returns
    -------
    ssim : float in [-1, 1]
        1 = identical structure.

    Method
    ------
    1. Resample the original onto the percept grid with the same mapping as the masks
       (image_to_percept_grid, bilinear). This is the "resized" original.
    2. Crop both images to the rows/cols that fall inside the implant footprint.
    3. Blur the reference by ``blur_sigma_dva``, converted to grid pixels.
    4. Scale each image so its maximum is 1 (SSIM compares structure, not absolute
       brightness, and the two images are in different units), then compute SSIM with
       data_range=1.
    """
    gray = load_gray(original) if not isinstance(original, np.ndarray) else original
    ref = image_to_percept_grid(gray, model, order=1)
    frame = _frame(percept).astype(float)

    valid = ~np.isnan(ref)
    rows, cols = np.flatnonzero(valid.any(axis=1)), np.flatnonzero(valid.any(axis=0))
    r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    ref = np.nan_to_num(ref[r0:r1, c0:c1], nan=0.0)
    img = frame[r0:r1, c0:c1]

    grid_step = abs(float(model.spatial.grid.x[0, 1] - model.spatial.grid.x[0, 0]))  # dva/pixel
    ref = gaussian_filter(ref, sigma=blur_sigma_dva / grid_step)

    ref = ref / ref.max() if ref.max() > 0 else ref
    img = img / img.max() if img.max() > 0 else img

    win = min(7, *img.shape)
    win -= (win + 1) % 2          # SSIM window must be odd
    return float(structural_similarity(ref, img, data_range=1.0, win_size=win))
