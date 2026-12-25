"""Checks for src/sweep.py on a tiny SYNTHETIC scene. They test bookkeeping, not results."""
import numpy as np
import pandas as pd
import pytest
from skimage.io import imsave

from src.sweep import PROTECTED, parameter_sets, run_sweep, save


def test_parameter_sets_scoreboard_once_per_rho():
    sets = parameter_sets(rhos=(150, 300, 450), lambdas=(250, 750, 1500))
    sb = [s for s in sets if s[0] == "scoreboard"]
    ax = [s for s in sets if s[0] == "axonmap"]
    assert sb == [("scoreboard", r, None) for r in (150, 300, 450)]
    assert len(ax) == 9 and len(set(ax)) == 9


def test_small_sweep_records_each_models_parameters(tmp_path):
    scene_dir, mask_dir = tmp_path / "scenes", tmp_path / "masks"
    scene_dir.mkdir()
    mask_dir.mkdir()
    scene = np.full((60, 100), 0.2)
    mask = np.zeros((60, 100), dtype=bool)
    mask[10:30, 40:60] = True
    scene[mask] = 0.9
    imsave(scene_dir / "SYNTHETIC_sweep.png", (scene * 255).astype(np.uint8), check_contrast=False)
    imsave(mask_dir / "SYNTHETIC_sweep.png", (mask * 255).astype(np.uint8), check_contrast=False)

    df = run_sweep(scenes=("SYNTHETIC_sweep",), levels=("low",), rhos=(150, 300),
                   lambdas=(250, 1500), conditions=("gray",), scene_dir=scene_dir,
                   mask_dir=mask_dir)
    # 2 scoreboard (one per rho) + 4 axon map (every pair), 1 feature, 1 implant, 1 condition
    assert len(df) == 6
    sb, ax = df[df.model == "scoreboard"], df[df.model == "axonmap"]
    assert sorted(sb.rho_um) == [150, 300] and sb.axlambda_um.isna().all()
    assert sorted(zip(ax.rho_um, ax.axlambda_um)) == [(150, 250), (150, 1500),
                                                      (300, 250), (300, 1500)]


def test_save_refuses_practice_run_folder(tmp_path):
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(ValueError):
        save(df, PROTECTED / "SWEEP_rho_lambda.csv")
    save(df, tmp_path / "ok.csv")                      # anywhere else is fine
    assert (tmp_path / "ok.csv").exists()
