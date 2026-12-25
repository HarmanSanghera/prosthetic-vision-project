"""Checks on mask files: loading/thresholding, name matching, and the real data folder.

The first tests use tiny SYNTHETIC files in a temp folder. The last two check the real
data/scenes and data/masks folders (they are skipped if no real scenes exist yet).
"""
import numpy as np
import pytest
from skimage.io import imread, imsave

from src.simulate import (MASK_DIR, SCENE_DIR, SINGLE_FEATURE, assign_masks, find_masks,
                          list_real_scenes, load_gray, load_mask)


def _png(path, arr):
    imsave(path, np.asarray(arr, dtype=np.uint8), check_contrast=False)
    return path


def test_load_mask_8bit_0_255(tmp_path):
    """A 0/255 uint8 PNG is scaled to 0-1 before thresholding: 127 -> False, 128 -> True."""
    raw = np.array([[0, 127, 128, 255]], dtype=np.uint8)
    m = load_mask(_png(tmp_path / "SYNTHETIC_mask.png", raw))
    assert m.dtype == bool
    assert m.tolist() == [[False, False, True, True]]


def test_assign_masks_naming(tmp_path):
    scenes, masks = tmp_path / "scenes", tmp_path / "masks"
    scenes.mkdir(); masks.mkdir()
    img = np.zeros((4, 6), np.uint8)
    for name in ["SYNTHETIC_a.jpg", "SYNTHETIC_b.png", "SYNTHETIC_b_2.png"]:
        _png(scenes / name, img)
    (scenes / ".gitkeep").touch()
    for name in ["SYNTHETIC_a.png",                       # single-feature
                 "SYNTHETIC_b_car.png", "SYNTHETIC_b_pole.png",
                 "SYNTHETIC_b_2_curb.png",                # belongs to b_2, not b
                 "SYNTHETIC_c_door.png"]:                 # no scene -> orphan
        _png(masks / name, img)
    assigned, orphans = assign_masks(scenes, masks)
    assert {k.name: sorted(v) for k, v in assigned.items()} == {
        "SYNTHETIC_a.jpg": [SINGLE_FEATURE],
        "SYNTHETIC_b.png": ["car", "pole"],
        "SYNTHETIC_b_2.png": ["curb"],
    }
    assert [o.name for o in orphans] == ["SYNTHETIC_c_door.png"]
    assert list(find_masks(scenes / "SYNTHETIC_b.png", masks)) == ["car", "pole"]


# ---- real data folder ------------------------------------------------------------------------

REAL_SCENES = list_real_scenes(SCENE_DIR)
needs_data = pytest.mark.skipif(not REAL_SCENES, reason="no real scenes in data/scenes yet")


@needs_data
def test_every_mask_has_a_scene():
    _, orphans = assign_masks(SCENE_DIR, MASK_DIR)
    assert not orphans, f"masks with no matching scene: {[o.name for o in orphans]}"


@needs_data
@pytest.mark.parametrize("scene", REAL_SCENES, ids=lambda p: p.name)
def test_masks_match_scene_size(scene):
    masks = find_masks(scene, MASK_DIR)
    assert masks, f"{scene.name} has no mask"
    scene_shape = imread(scene).shape[:2]
    bad = {f: imread(m).shape[:2] for f, m in masks.items() if imread(m).shape[:2] != scene_shape}
    assert not bad, f"{scene.name} is {scene_shape} (rows, cols); mismatched masks: {bad}"


@pytest.fixture(scope="module")
def medium_scoreboard():
    from src.simulate import make_implant, make_model
    return make_model("scoreboard", make_implant("medium", verbose=False))


@needs_data
@pytest.mark.parametrize("scene", REAL_SCENES, ids=lambda p: p.name)
def test_masks_cover_half_or_less(scene, medium_scoreboard):
    """Each mask covers 0.5-50% of the frame and of the implant footprint (mentor Q2 rule)."""
    from src.metrics import mask_to_percept_grid
    shape = load_gray(scene).shape
    for feature, path in find_masks(scene, MASK_DIR).items():
        mask = load_mask(path, shape=shape)
        frame = mask.mean()
        footprint = float(np.nanmean(mask_to_percept_grid(mask, medium_scoreboard)))
        assert 0.005 <= frame <= 0.5, f"{path.name}: {frame:.1%} of the frame"
        assert 0.005 <= footprint <= 0.5, f"{path.name}: {footprint:.1%} of the footprint"


def test_list_real_scenes_skips_synthetic(tmp_path):
    for name in ["SYNTHETIC_door.png", "synthetic_x.png", "real_01.png", "real_02.jpg"]:
        _png(tmp_path / name, np.zeros((4, 6)))
    assert [p.name for p in list_real_scenes(tmp_path)] == ["real_01.png", "real_02.jpg"]


# ---- feature categories ----------------------------------------------------------------------

def test_load_categories_rejects_bad_rows(tmp_path):
    from src.simulate import load_categories
    good = tmp_path / "ok.csv"
    good.write_text("mask,category\nSYNTHETIC_a,opening\nSYNTHETIC_b, curb_crossing \n"
                    "SYNTHETIC_c,stairs\nSYNTHETIC_d,landmark\n")
    assert load_categories(good) == {"SYNTHETIC_a": "opening", "SYNTHETIC_b": "curb_crossing",
                                     "SYNTHETIC_c": "stairs", "SYNTHETIC_d": "landmark"}
    for text in ["mask,category\nSYNTHETIC_a,window\n",                 # unknown category
                 "mask,category\nSYNTHETIC_a,obstacle\n",               # dropped 2026-12-24
                 "mask,category\nSYNTHETIC_a,edge\n",                   # renamed 2026-12-24
                 "mask,category\nSYNTHETIC_a,stairs\nSYNTHETIC_a,stairs\n",  # duplicate
                 "name,category\nSYNTHETIC_a,stairs\n"]:                # wrong header
        bad = tmp_path / "bad.csv"
        bad.write_text(text)
        with pytest.raises(ValueError):
            load_categories(bad)


@needs_data
def test_every_real_mask_has_a_category_and_vice_versa():
    from src.simulate import load_categories
    cats = load_categories()
    assigned, _ = assign_masks(SCENE_DIR, MASK_DIR)
    real_masks = {m.stem for s, feats in assigned.items() if s in REAL_SCENES
                  for m in feats.values()}
    assert not real_masks - set(cats), f"masks missing from feature_categories.csv: {sorted(real_masks - set(cats))}"
    assert not set(cats) - real_masks, f"rows with no mask file: {sorted(set(cats) - real_masks)}"


def test_load_mask_sources_rejects_bad_files(tmp_path):
    from src.simulate import load_mask_sources
    good = tmp_path / "ok.csv"
    good.write_text("group,photo,mask_source\nopenings,SYNTHETIC_a, Open Images box \n")
    assert load_mask_sources(good) == {"SYNTHETIC_a": "Open Images box"}
    for text in ["group,photo\nopenings,SYNTHETIC_a\n",                       # no mask_source
                 "photo,mask_source\nSYNTHETIC_a,x\nSYNTHETIC_a,y\n"]:         # duplicate
        bad = tmp_path / "bad.csv"
        bad.write_text(text)
        with pytest.raises(ValueError):
            load_mask_sources(bad)


@needs_data
def test_every_real_mask_has_a_mask_source():
    from src.simulate import load_mask_sources
    sources = load_mask_sources()
    real_masks = {m.stem for s in REAL_SCENES for m in find_masks(s, MASK_DIR).values()}
    missing = sorted(m for m in real_masks if not sources.get(m))
    assert not missing, f"masks with no mask_source in photo_credits.csv: {missing}"


def test_load_photo_info_fills_missing_columns(tmp_path):
    from src.simulate import load_photo_info, photo_info_for
    old = tmp_path / "old.csv"                       # a v2-style file: no batch/lighting/weather
    old.write_text("group,photo,mask_source\nopenings,SYNTHETIC_a,Open Images box\n")
    info = load_photo_info(old)
    assert photo_info_for(info, "SYNTHETIC_a") == {
        "mask_source": "Open Images box", "batch": "", "lighting": "", "weather": ""}
    assert photo_info_for(info, "not_listed") == {
        "mask_source": "", "batch": "", "lighting": "", "weather": ""}
    new = tmp_path / "new.csv"
    new.write_text("batch,group,photo,lighting,weather,mask_source\n"
                   "2,openings,SYNTHETIC_b, night , rain ,drawn by Claude\n")
    assert photo_info_for(load_photo_info(new), "SYNTHETIC_b") == {
        "mask_source": "drawn by Claude", "batch": "2", "lighting": "night", "weather": "rain"}


@needs_data
def test_every_real_mask_has_batch_lighting_and_weather():
    from src.simulate import load_photo_info
    info = load_photo_info()
    real_masks = {m.stem for s in REAL_SCENES for m in find_masks(s, MASK_DIR).values()}
    missing = sorted(m for m in real_masks
                     if not all(info.get(m, {}).get(c) for c in ("batch", "lighting", "weather")))
    assert not missing, f"masks missing batch/lighting/weather in photo_credits.csv: {missing}"
