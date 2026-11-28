"""Tests for log_contrast, michelson_contrast and edge_band_contrast.

Uses tiny SYNTHETIC masks and hand-made percept arrays, not results.
"""
from types import SimpleNamespace

import numpy as np
import pytest

from src.metrics import (DEFAULT_BAND_WIDTH_DVA, edge_band, edge_band_contrast, edge_band_log,
                         electrode_spacing_dva, feature_contrast, log_contrast,
                         mask_to_percept_grid, michelson_contrast)
from src.simulate import make_implant, make_model, simulate

SHAPE = (100, 180)                       # 1.8 : 1, like the implant footprint


@pytest.fixture(scope="module")
def low():
    implant = make_implant("low", verbose=False)
    return implant, make_model("scoreboard", implant)


@pytest.fixture(scope="module")
def rect_mask():
    m = np.zeros(SHAPE, bool)
    m[20:80, 50:130] = True               # SYNTHETIC rectangle, well inside the frame
    return m


def fake_percept(values):
    """Stand-in for a Percept: the metrics only read .data with shape (rows, cols, frames)."""
    return SimpleNamespace(data=np.asarray(values, float)[..., None])


def two_level(mask, model, v_in, v_out):
    g = mask_to_percept_grid(mask, model)
    return fake_percept(np.where(g == 1, v_in, v_out))


def test_log_and_michelson_match_feature_contrast(low, rect_mask, tmp_path):
    """On a real simulated percept, both are exact functions of the feature_contrast ratio."""
    from skimage.io import imsave
    implant, model = low
    scene = np.where(rect_mask, 0.9, 0.2)
    path = tmp_path / "SYNTHETIC_scene.png"
    imsave(path, (scene * 255).astype(np.uint8), check_contrast=False)
    p = simulate(path, None, implant, model, "gray")
    r = feature_contrast(p, rect_mask, model)
    assert log_contrast(p, rect_mask, model) == pytest.approx(abs(np.log(r)))
    assert michelson_contrast(p, rect_mask, model) == pytest.approx(abs(r - 1) / (r + 1))


def test_darker_and_brighter_count_the_same(low, rect_mask):
    _, model = low
    bright = two_level(rect_mask, model, 0.8, 0.4)     # ratio 2
    dark = two_level(rect_mask, model, 0.2, 0.4)       # ratio 0.5
    assert feature_contrast(bright, rect_mask, model) == pytest.approx(2.0)
    assert feature_contrast(dark, rect_mask, model) == pytest.approx(0.5)
    assert log_contrast(bright, rect_mask, model) == pytest.approx(np.log(2))
    assert log_contrast(dark, rect_mask, model) == pytest.approx(np.log(2))
    # Michelson: |0.8-0.4|/1.2 = 1/3 and |0.2-0.4|/0.6 = 1/3
    assert michelson_contrast(bright, rect_mask, model) == pytest.approx(1 / 3)
    assert michelson_contrast(dark, rect_mask, model) == pytest.approx(1 / 3)


def test_equal_regions_and_limits(low, rect_mask):
    _, model = low
    flat = two_level(rect_mask, model, 0.5, 0.5)
    assert log_contrast(flat, rect_mask, model) == pytest.approx(0.0)
    assert michelson_contrast(flat, rect_mask, model) == pytest.approx(0.0)
    black_out = two_level(rect_mask, model, 0.5, 0.0)
    assert michelson_contrast(black_out, rect_mask, model) == pytest.approx(1.0)
    assert np.isnan(log_contrast(black_out, rect_mask, model))      # log undefined


def test_electrode_spacing_dva_argus(low):
    # 575 um at roughly 268-271 um/deg (checked earlier for the Watson 2014 map) -> about 2.1 dva
    assert 2.0 < electrode_spacing_dva(low[1]) < 2.3


def test_edge_band_hugs_outline(low, rect_mask):
    _, model = low
    g = mask_to_percept_grid(rect_mask, model)
    band, valid = edge_band(rect_mask, model, band_width_dva=1.0)
    assert band.any() and not (band & ~valid).any()
    # every band pixel is within ~0.5 dva (+1 grid step) of the outline
    from scipy.ndimage import distance_transform_edt
    inside, outside = g == 1, valid & (g == 0)
    step = abs(model.spatial.grid.x[0, 1] - model.spatial.grid.x[0, 0])
    d_to_outline = np.minimum(distance_transform_edt(inside), distance_transform_edt(~inside)) * step
    assert d_to_outline[band].max() <= 0.5 + 2 * step
    # pixels far from the outline are not in the band, on either side
    assert not band[inside & (d_to_outline > 1.0)].any()
    assert not band[outside & (d_to_outline > 1.0)].any()


def test_edge_band_width_scales(low, rect_mask):
    _, model = low
    narrow, _ = edge_band(rect_mask, model, band_width_dva=0.5)
    wide, _ = edge_band(rect_mask, model, band_width_dva=1.5)
    assert wide.sum() > 2 * narrow.sum()
    assert not (narrow & ~wide).any()


def test_edge_band_ignores_frame_edge(low):
    """A mask filling the left half of the image has ONE real edge (the middle), not a frame."""
    _, model = low
    left = np.zeros(SHAPE, bool)
    left[:, :90] = True
    band, valid = edge_band(left, model, band_width_dva=1.0)
    x = model.spatial.grid.x
    assert band.any()
    assert np.abs(x[band]).max() < 1.5      # middle of the image is x = 0 dva


def test_edge_band_contrast_scores_outlines(low, rect_mask):
    """A percept that lights up only the outline scores high on the band, low on the fill."""
    _, model = low
    band, valid = edge_band(rect_mask, model, band_width_dva=1.0)
    p = fake_percept(np.where(band, 1.0, 0.1))
    assert edge_band_contrast(p, rect_mask, model, band_width_dva=1.0) == pytest.approx(10.0)
    assert feature_contrast(p, rect_mask, model) < edge_band_contrast(
        p, rect_mask, model, band_width_dva=1.0)


@pytest.fixture(scope="module")
def high():
    implant = make_implant("high", verbose=False)
    return implant, make_model("scoreboard", implant)


def test_default_band_is_fixed_width_for_all_implants(low, high, rect_mask):
    assert DEFAULT_BAND_WIDTH_DVA == 1.0
    b_low, _ = edge_band(rect_mask, low[1])
    b_high, _ = edge_band(rect_mask, high[1])
    assert np.array_equal(b_low, b_high)                  # same grid, same footprint, same band
    assert np.array_equal(b_low, edge_band(rect_mask, low[1], band_width_dva=1.0)[0])


def test_spacing_band_option(low, high, rect_mask):
    s_low, _ = edge_band(rect_mask, low[1], band_width_dva="spacing")
    s_high, _ = edge_band(rect_mask, high[1], band_width_dva="spacing")
    assert s_low.sum() > 2 * s_high.sum()                 # Argus II spacing is ~4.5x wider
    with pytest.raises(ValueError):
        edge_band(rect_mask, low[1], band_width_dva="wide")


def test_edge_band_log_symmetric(low, rect_mask):
    _, model = low
    band, _ = edge_band(rect_mask, model)
    bright = fake_percept(np.where(band, 0.8, 0.4))
    dark = fake_percept(np.where(band, 0.2, 0.4))
    flat = fake_percept(np.full(band.shape, 0.4))
    assert edge_band_log(bright, rect_mask, model) == pytest.approx(np.log(2))
    assert edge_band_log(dark, rect_mask, model) == pytest.approx(np.log(2))
    assert edge_band_log(flat, rect_mask, model) == pytest.approx(0.0)
    assert np.isnan(edge_band_log(fake_percept(np.where(band, 0.0, 0.4)), rect_mask, model))
