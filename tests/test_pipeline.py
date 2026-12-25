"""Small sanity checks for src/. Run with:  pytest

These tests use tiny SYNTHETIC images made on the fly. They check shapes, value ranges and
geometry. They are not results.
"""
import numpy as np
import pytest
from skimage.io import imsave

from src.metrics import (feature_contrast, image_to_percept_grid, mask_to_percept_grid,
                         ssim_score)
from src.simulate import (IMPLANT_SHAPES, load_stimulus, make_implant, make_model, simulate)


@pytest.fixture(scope="module")
def synthetic_files(tmp_path_factory):
    """A 60x100 synthetic scene (bright rectangle on dark gray) and its mask."""
    d = tmp_path_factory.mktemp("synthetic")
    scene = np.full((60, 100), 0.2)
    mask = np.zeros((60, 100), dtype=bool)
    mask[10:50, 40:60] = True
    scene[mask] = 0.9
    imsave(d / "SYNTHETIC_scene.png", (scene * 255).astype(np.uint8), check_contrast=False)
    imsave(d / "SYNTHETIC_mask.png", (mask * 255).astype(np.uint8), check_contrast=False)
    return d / "SYNTHETIC_scene.png", d / "SYNTHETIC_mask.png", mask


@pytest.fixture(scope="module")
def low_scoreboard():
    implant = make_implant("low", verbose=False)
    return implant, make_model("scoreboard", implant)


@pytest.mark.parametrize("level", list(IMPLANT_SHAPES))
def test_implant_electrode_count(level):
    rows, cols = IMPLANT_SHAPES[level]
    assert make_implant(level, verbose=False).n_electrodes == rows * cols


def test_implants_share_footprint():
    """Only density changes: the outermost electrode centers must coincide."""
    from pulse2percept.units import um
    boxes = []
    for level in IMPLANT_SHAPES:
        xyz = make_implant(level, verbose=False).electrode_array.coordinates(um)
        boxes.append([xyz[:, 0].min(), xyz[:, 0].max(), xyz[:, 1].min(), xyz[:, 1].max()])
    np.testing.assert_allclose(boxes[1:], [boxes[0]] * 2, atol=1e-6)


@pytest.mark.parametrize("condition", ["gray", "edges", "highlight"])
def test_load_stimulus_shape_and_range(synthetic_files, condition):
    scene, mask_path, mask = synthetic_files
    stim = load_stimulus(scene, condition, mask_path=mask_path)
    img = stim.data.reshape(stim.img_shape)
    assert img.shape == (60, 100)
    assert img.min() >= 0 and img.max() <= 1 + 1e-6
    if condition == "highlight":
        assert np.all(img[~mask] == 0)          # everything outside the feature is blacked out


def test_highlight_requires_mask(synthetic_files):
    with pytest.raises(ValueError):
        load_stimulus(synthetic_files[0], "highlight")


def test_simulate_percept_shape(synthetic_files, low_scoreboard):
    implant, model = low_scoreboard
    scene, mask_path, _ = synthetic_files
    percept = simulate(scene, mask_path, implant, model, "gray")
    assert percept.data.shape[:2] == model.spatial.grid.x.shape
    assert np.all(np.isfinite(percept.data)) and percept.data.min() >= 0


def test_simulate_rejects_mismatched_implant(synthetic_files, low_scoreboard):
    _, model = low_scoreboard
    other = make_implant("medium", verbose=False)
    with pytest.raises(ValueError):
        simulate(synthetic_files[0], synthetic_files[1], other, model, "gray")


def test_mask_mapping(synthetic_files, low_scoreboard):
    _, model = low_scoreboard
    _, _, mask = synthetic_files
    grid_mask = mask_to_percept_grid(mask, model)
    assert grid_mask.shape == model.spatial.grid.x.shape
    assert set(np.unique(grid_mask[~np.isnan(grid_mask)])) <= {0.0, 1.0}
    # The grid is larger than the implant, so some pixels must be off-implant (NaN):
    assert np.isnan(grid_mask).any()
    # Percept pixels at the center of the visual field sit on the center of the image, which
    # lies inside the rectangle:
    gx, gy = model.spatial.grid.x, model.spatial.grid.y
    center = np.unravel_index(np.argmin(gx ** 2 + gy ** 2), gx.shape)
    assert grid_mask[center] == 1


def test_mapping_orientation(low_scoreboard):
    """The image's top-left corner should land in the upper-left visual field."""
    _, model = low_scoreboard
    img = np.zeros((60, 100))
    img[:5, :5] = 1
    mapped = image_to_percept_grid(img, model, order=0)
    gx, gy = model.spatial.grid.x, model.spatial.grid.y
    hit = mapped == 1
    assert hit.any()
    assert np.all(gx[hit] < 0) and np.all(gy[hit] > 0)


def test_mask_aligns_with_real_percept():
    """Cross-check against pulse2percept itself: an off-center bright patch should produce a
    percept whose brightness centroid matches the centroid of the mapped patch."""
    from pulse2percept.stimuli import ImageStimulus
    implant = make_implant("high", verbose=False)
    model = make_model("scoreboard", implant, rho=50, step=0.25)   # small rho: sharp phosphenes
    img = np.zeros((60, 100))
    img[5:20, 10:35] = 1                                           # upper-left region
    percept = model.predict_percept(ImageStimulus(img))
    frame = percept.data[..., 0]
    mapped = np.nan_to_num(image_to_percept_grid(img, model, order=0))
    gx, gy = model.spatial.grid.x, model.spatial.grid.y
    centroid = lambda w: (np.sum(w * gx) / w.sum(), np.sum(w * gy) / w.sum())
    (px, py), (mx, my) = centroid(frame), centroid(mapped)
    assert abs(px - mx) < 1.0 and abs(py - my) < 1.0, (px, py, mx, my)


@pytest.mark.parametrize("level", list(IMPLANT_SHAPES))
def test_thin_line_reaches_electrodes(level):
    """Regression: a 2-px line must not fall between electrodes (point-sampling aliasing)."""
    from pulse2percept.stimuli import ImageStimulus
    from src.simulate import antialias_for_implant
    implant = make_implant(level, verbose=False)
    img = np.zeros((300, 540))
    img[:, 300:302] = 1.0                      # thin vertical line
    stim = antialias_for_implant(ImageStimulus(img), implant)
    drive = implant._prepare_stim(stim, allow_dimensionless=True).data
    assert np.max(drive) > 0.01


def test_metrics_ranges(synthetic_files, low_scoreboard):
    implant, model = low_scoreboard
    scene, mask_path, mask = synthetic_files
    percept = simulate(scene, mask_path, implant, model, "gray")
    c = feature_contrast(percept, mask, model)
    assert np.isfinite(c) and c > 0
    s = ssim_score(percept, scene, model)
    assert -1 <= s <= 1


def test_run_scene_records_model_parameters(tmp_path):
    """rho_um / axlambda_um / step_dva must be the values each model was built with.

    Uses rho=300, lam=900 and step=0.25 (none is a default) so a regression to DEFAULT_RHO,
    DEFAULT_AXLAMBDA or DEFAULT_STEP would fail. Synthetic scene; not a result.
    """
    from src.run import run_scene
    scene_dir, mask_dir = tmp_path / "scenes", tmp_path / "masks"
    scene_dir.mkdir()
    mask_dir.mkdir()
    scene = np.full((60, 100), 0.2)
    mask = np.zeros((60, 100), dtype=bool)
    mask[10:30, 40:60] = True                  # under half the image, so "outside" exists
    scene[mask] = 0.9
    imsave(scene_dir / "SYNTHETIC_params.png", (scene * 255).astype(np.uint8),
           check_contrast=False)
    imsave(mask_dir / "SYNTHETIC_params.png", (mask * 255).astype(np.uint8),
           check_contrast=False)

    implant = make_implant("low", verbose=False)
    models = {("low", "scoreboard"): make_model("scoreboard", implant, rho=300, step=0.25),
              ("low", "axonmap"): make_model("axonmap", implant, rho=300, axlambda=900,
                                             step=0.25)}
    df, _, _ = run_scene(scene_dir / "SYNTHETIC_params.png", {"low": implant}, models,
                         conditions=("gray",), mask_dir=mask_dir)

    assert len(df) == 2
    assert (df["rho_um"] == 300).all()
    assert (df.loc[df.model == "axonmap", "axlambda_um"] == 900).all()
    assert df.loc[df.model == "scoreboard", "axlambda_um"].isna().all()
    assert (df["step_dva"] == 0.25).all()              # DEFAULT_STEP is 0.1
