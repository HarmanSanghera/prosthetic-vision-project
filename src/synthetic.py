"""Generate SYNTHETIC test scenes. These are drawn in code for testing the pipeline: NOT real data."""
from pathlib import Path

import numpy as np
from skimage.io import imsave

# The implant footprint is 5175 x 2875 um, a width:height ratio of 1.8. An image with the same
# ratio is mapped onto the electrodes without being stretched.
SCENE_SHAPE = (300, 540)    # (rows, cols)


def make_synthetic_door(shape=SCENE_SHAPE):
    """Draw a simple SYNTHETIC doorway scene and its mask.

    Layout (gray levels in [0, 1]):
      * wall:  0.25 (upper part of the image)
      * floor: 0.35 (bottom fifth), giving one extra horizontal edge that is NOT the feature
      * door:  0.85, a tall bright rectangle standing on the floor line, slightly right of center

    Returns
    -------
    scene : 2D float array in [0, 1]
    mask  : 2D bool array, True on the doorway
    """
    rows, cols = shape
    scene = np.full(shape, 0.25)
    floor_row = int(rows * 0.8)
    scene[floor_row:, :] = 0.35

    mask = np.zeros(shape, dtype=bool)
    top, bottom = int(rows * 0.2), floor_row          # door reaches down to the floor
    left = int(cols * 0.55)
    right = left + int(cols * 0.15)
    mask[top:bottom, left:right] = True
    scene[mask] = 0.85
    return scene, mask


def save_synthetic_door(project_root):
    """Save the synthetic door to data/scenes/SYNTHETIC_door.png and data/masks/SYNTHETIC_door.png."""
    root = Path(project_root)
    scene, mask = make_synthetic_door()
    scene_path = root / "data" / "scenes" / "SYNTHETIC_door.png"
    mask_path = root / "data" / "masks" / "SYNTHETIC_door.png"
    imsave(scene_path, np.round(scene * 255).astype(np.uint8), check_contrast=False)
    imsave(mask_path, (mask * 255).astype(np.uint8), check_contrast=False)
    return scene_path, mask_path
