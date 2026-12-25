"""Checks for src/baseline.py on tiny SYNTHETIC scenes. They test the method, not results."""
import numpy as np
import pytest
from skimage.io import imsave

from src.baseline import baseline_scene, grid_step_pixels, image_as_percept, run_baseline
from src.metrics import log_contrast
from src.simulate import make_implant, make_model


@pytest.fixture(scope="module")
def synthetic_dirs(tmp_path_factory):
    """Two 90x162 scenes (same 9:5 shape as the real photos): bright block on dark gray."""
    root = tmp_path_factory.mktemp("baseline")
    scenes, masks = root / "scenes", root / "masks"
    scenes.mkdir()
    masks.mkdir()
    scene = np.full((90, 162), 0.2)
    mask = np.zeros((90, 162), dtype=bool)
    mask[20:60, 50:100] = True
    scene[mask] = 0.9
    for name in ("real_a", "real_b"):                      # names without "synthetic", so the
        imsave(scenes / f"{name}.png", (scene * 255).astype(np.uint8), check_contrast=False)
        imsave(masks / f"{name}.png", (mask * 255).astype(np.uint8), check_contrast=False)
    imsave(scenes / "SYNTHETIC_skip.png", (scene * 255).astype(np.uint8), check_contrast=False)
    imsave(masks / "SYNTHETIC_skip.png", (mask * 255).astype(np.uint8), check_contrast=False)
    return scenes, masks, mask                             # real-scene listing picks them up


@pytest.fixture(scope="module")
def medium_scoreboard():
    return make_model("scoreboard", make_implant("medium", verbose=False))


def test_gray_baseline_matches_known_contrast(synthetic_dirs, medium_scoreboard):
    """0.9 block on 0.2 background: baseline log_contrast should be close to |log(0.9/0.2)|."""
    scenes, masks, _ = synthetic_dirs
    rows = {r["condition"]: r for r in baseline_scene(scenes / "real_a.png", medium_scoreboard,
                                                      mask_dir=masks)}
    expected = abs(np.log(round(0.9 * 255) / round(0.2 * 255)))   # 8-bit values as saved
    # the grid-scale blur mixes a little across the block edge, so allow a few percent
    assert rows["gray"]["log_contrast"] == pytest.approx(expected, rel=0.08)
    assert rows["gray"]["feature_contrast"] > 1                     # block is brighter


def test_highlight_whole_feature_baseline_is_nan(synthetic_dirs, medium_scoreboard):
    scenes, masks, _ = synthetic_dirs
    rows = {r["condition"]: r for r in baseline_scene(scenes / "real_a.png", medium_scoreboard,
                                                      mask_dir=masks)}
    assert np.isnan(rows["highlight"]["log_contrast"])
    assert np.isnan(rows["highlight"]["feature_contrast"])
    assert np.isfinite(rows["highlight"]["edge_band_log"])         # block is wide enough


def test_baseline_does_not_depend_on_implant_or_model(synthetic_dirs):
    scenes, masks, _ = synthetic_dirs
    keys = ["feature_contrast", "log_contrast", "edge_band_contrast", "edge_band_log"]
    results = []
    for level in ("low", "high"):
        implant = make_implant(level, verbose=False)
        for kind in ("scoreboard", "axonmap"):
            rows = baseline_scene(scenes / "real_a.png", make_model(kind, implant), mask_dir=masks)
            results.append(np.array([[r[k] for k in keys] for r in rows], dtype=float))
    for r in results[1:]:
        np.testing.assert_allclose(r, results[0], rtol=1e-6, equal_nan=True)


def test_run_baseline_one_row_per_scene_and_condition(synthetic_dirs, medium_scoreboard):
    scenes, masks, _ = synthetic_dirs
    df = run_baseline(scene_dir=scenes, mask_dir=masks, model=medium_scoreboard)
    assert len(df) == 2 * 3                                  # SYNTHETIC_skip is left out
    assert sorted(df.scene.unique()) == ["real_a", "real_b"]
    assert sorted(df.condition.unique()) == ["edges", "gray", "highlight"]


def test_run_baseline_refuses_synthetic_only_folder(tmp_path, medium_scoreboard):
    imsave(tmp_path / "SYNTHETIC_only.png", np.zeros((90, 162), np.uint8), check_contrast=False)
    with pytest.raises(FileNotFoundError):
        run_baseline(scene_dir=tmp_path, mask_dir=tmp_path, model=medium_scoreboard)


def test_grid_step_pixels_scales_with_image_size(medium_scoreboard):
    """Twice the pixels across the same footprint -> about twice the pixels per grid step."""
    r1, c1 = grid_step_pixels((100, 180), medium_scoreboard)
    r2, c2 = grid_step_pixels((200, 360), medium_scoreboard)
    assert r2 / r1 == pytest.approx(2, rel=0.05) and c2 / c1 == pytest.approx(2, rel=0.05)


def test_antialiasing_keeps_a_thin_line(medium_scoreboard):
    """Slide a 1-px line across 10 positions. Without the blur the grid (~9 px apart) misses it
    at some positions; with the blur its total brightness on the grid stays about the same."""
    raw, smooth = [], []
    for offset in range(10):
        img = np.zeros((1000, 1800))
        img[:, 900 + offset] = 1.0
        raw.append(np.nansum(image_as_percept(img, medium_scoreboard, antialias=False).data))
        smooth.append(np.nansum(image_as_percept(img, medium_scoreboard, antialias=True).data))
    assert min(raw) == 0                                   # aliasing: line missed entirely
    assert min(smooth) > 0 and max(smooth) / min(smooth) < 1.2
