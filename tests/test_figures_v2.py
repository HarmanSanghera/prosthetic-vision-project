"""Smoke test for src/figures_v2.py on small made-up tables (not real results)."""
import itertools

import numpy as np
import pandas as pd
import pytest

from src.figures_v2 import G, PROTECTED, make_all


def _fake_csvs(d, tag="v3"):
    rng = np.random.default_rng(1)
    implants, models, conds = ["low", "medium", "high"], ["scoreboard", "axonmap"], ["gray", "edges", "highlight"]
    run = pd.DataFrame([dict(scene=f"{g}_{i}", category=g, model=m, condition=c, implant=l,
                             log_contrast=rng.uniform(0.05, 0.5), rho_um=150.0,
                             axlambda_um=500.0 if m == "axonmap" else np.nan)
                        for g, i, m, c, l in itertools.product(G, range(3), models, conds, implants)])
    settings = [("scoreboard", r, np.nan) for r in (150, 300, 450)] + \
               [("axonmap", r, lam) for r in (150, 300, 450) for lam in (250, 750, 1500)]
    sweep = pd.DataFrame([dict(scene=f"{g}_{i}", category=g, model=m, condition=c, implant=l,
                               rho_um=float(r), axlambda_um=lam,
                               log_contrast=rng.uniform(0.05, 0.5),
                               edge_band_log=rng.uniform(0.05, 0.3))
                          for g, i, (m, r, lam), c, l in itertools.product(G, range(3), settings,
                                                                           conds, implants)])
    summary = pd.DataFrame([dict(metric="survival_log_contrast", model=m, condition=c, implant=l,
                                 category=g, median=0.8, ci_low=0.5, ci_high=1.1, n_photos=3)
                            for m, c, l, g in itertools.product(models, conds, implants, G)])
    run.to_csv(d / f"RUN_{tag}.csv", index=False)
    sweep.to_csv(d / f"SWEEP_rho_lambda_{tag}.csv", index=False)
    summary.to_csv(d / f"SURVIVAL_summary_{tag}.csv", index=False)


def test_make_all_writes_four_figures(tmp_path):
    _fake_csvs(tmp_path)
    names = make_all(data=tmp_path, out=tmp_path / "figs", tag="v3")
    assert names == ["fig0_headline.png", "fig1_log_contrast_by_group_implant.png",
                     "fig2_rho_lambda_effect.png", "fig3_group_ranking_across_sweep.png"]
    assert all((tmp_path / "figs" / n).stat().st_size > 10_000 for n in names)


def test_make_all_refuses_practice_run_folder(tmp_path):
    _fake_csvs(tmp_path)
    with pytest.raises(ValueError):
        make_all(data=tmp_path, out=PROTECTED / "figs")


def test_make_all_reads_other_tags_and_skips_missing_groups(tmp_path):
    """Reading a frozen run's CSVs is fine (only writing is refused); a run with fewer groups
    still draws."""
    import pandas as pd
    _fake_csvs(tmp_path, tag="v2")
    for name in ("RUN_v2.csv", "SWEEP_rho_lambda_v2.csv", "SURVIVAL_summary_v2.csv"):
        df = pd.read_csv(tmp_path / name)
        df[df.category != "landmark"].to_csv(tmp_path / name, index=False)
    assert len(make_all(data=tmp_path, out=tmp_path / "figs", tag="v2")) == 4


def test_make_all_refuses_frozen_v2_folders(tmp_path):
    from src.outputs import RESULTS
    _fake_csvs(tmp_path)
    for out in (RESULTS / "run_v2" / "figures_v2", RESULTS / "figures_v2"):
        with pytest.raises(ValueError):
            make_all(data=tmp_path, out=out, tag="v3")
