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


def test_real_runs_refuse_synthetic_only_folders(tmp_path):
    """run_all and run_sweep default to real scenes, so a folder with only SYNTHETIC files
    must raise rather than silently run the test image."""
    from src.run import run_all
    imsave(tmp_path / "SYNTHETIC_only.png", np.zeros((60, 100), np.uint8), check_contrast=False)
    with pytest.raises(FileNotFoundError):
        run_all(scene_dir=tmp_path, mask_dir=tmp_path)
    with pytest.raises(FileNotFoundError):
        run_sweep(scene_dir=tmp_path, mask_dir=tmp_path)


def test_run_save_refuses_practice_run_folder():
    from src.run import save_results
    with pytest.raises(ValueError):
        save_results(pd.DataFrame({"a": [1]}), PROTECTED / "RUN_v2.csv")


def test_default_outputs_are_v3_and_writable():
    from src.baseline import OUT as BASELINE_OUT
    from src.figures_v2 import OUT as FIG_OUT
    from src.outputs import check_writable
    from src.run import OUT as RUN_OUT
    from src.sweep import OUT as SWEEP_OUT
    assert (RUN_OUT.name, SWEEP_OUT.name, BASELINE_OUT.name, FIG_OUT.name) == (
        "RUN_v3.csv", "SWEEP_rho_lambda_v3.csv", "BASELINE_v3.csv", "figures_v3")
    for out in (RUN_OUT, SWEEP_OUT, BASELINE_OUT, FIG_OUT / "fig0_headline.png"):
        check_writable(out)                                 # raises if it were frozen


def test_outputs_carry_photo_info(tmp_path, monkeypatch):
    """RUN, SWEEP, BASELINE and SURVIVAL rows get mask_source, batch, lighting and weather from
    photo_credits.csv; a mask that is not listed gets "". Uses a temporary credits file."""
    import src.simulate
    from src.baseline import run_baseline
    from src.run import run_all
    from src.survival import add_survival
    scene_dir, mask_dir = tmp_path / "scenes", tmp_path / "masks"
    scene_dir.mkdir()
    mask_dir.mkdir()
    scene = np.full((60, 100), 50, np.uint8)
    mask = np.zeros((60, 100), np.uint8)
    mask[10:30, 40:60] = 255
    for name in ("real_listed", "real_unlisted"):          # names without "synthetic", so the
        imsave(scene_dir / f"{name}.png", scene, check_contrast=False)   # real runs pick them up
        imsave(mask_dir / f"{name}.png", mask, check_contrast=False)
    credits = tmp_path / "credits.csv"
    credits.write_text("batch,group,photo,lighting,weather,mask_source\n"
                       "2,openings,real_listed,dusk,snow,Open Images box\n")
    monkeypatch.setattr(src.simulate, "CREDITS_CSV", credits)

    run_df = run_all(levels=("low",), kinds=("scoreboard",), conditions=("gray",),
                     scene_dir=scene_dir, mask_dir=mask_dir)
    sweep_df = run_sweep(levels=("low",), rhos=(150,), lambdas=(250,), conditions=("gray",),
                         scene_dir=scene_dir, mask_dir=mask_dir)
    base_df = run_baseline(scene_dir=scene_dir, mask_dir=mask_dir, conditions=("gray",))
    surv_df = add_survival(run_df, base_df)
    expected = {"mask_source": "Open Images box", "batch": "2", "lighting": "dusk",
                "weather": "snow"}
    for name, df in [("run", run_df), ("sweep", sweep_df), ("baseline", base_df),
                     ("survival", surv_df)]:
        for col, value in expected.items():
            got = df.astype({col: str}).groupby("scene")[col].unique().apply(list).to_dict()
            got = {k: [("" if x == "nan" else x) for x in v] for k, v in got.items()}
            assert got == {"real_listed": [value], "real_unlisted": [""]}, (name, col, got)
