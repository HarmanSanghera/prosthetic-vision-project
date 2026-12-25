"""Checks for src/survival_by_rho.py (fig 7) on small made-up tables (not real results)."""
import itertools

import numpy as np
import pandas as pd
import pytest

from src.figures_v2 import G
from src.outputs import RESULTS, check_writable
from src.survival_by_rho import OUT_DIR, SOURCE, figure, rankings, summarize


def _fake_sweep():
    settings = [("scoreboard", r, np.nan) for r in (150, 300, 450)] + \
               [("axonmap", r, lam) for r in (150, 300, 450) for lam in (250, 750, 1500)]
    rows = []
    for (m, r, lam), g, i, c, imp in itertools.product(settings, G, range(3),
                                                        ["gray", "edges", "highlight"],
                                                        ["low", "medium", "high"]):
        surv = np.nan if c == "highlight" else (G.index(g) + 1) / 4 - r / 3000 + i * 0.01
        rows.append(dict(scene=f"{g}_{i}", category=g, model=m, rho_um=float(r),
                         axlambda_um=lam, condition=c, implant=imp,
                         survival_log_contrast=surv, log_contrast=0.3 - r / 3000))
    return pd.DataFrame(rows)


def test_one_row_per_setting_with_counts_and_percept_contrast():
    s = summarize(_fake_sweep())
    # 4 groups x 2 inputs x 3 implants x (3 scoreboard + 9 axon map settings)
    assert len(s) == 4 * 2 * 3 * 12
    assert set(s.condition) == {"gray", "edges"}                     # highlight left out
    assert (s.n_photos == 3).all()
    row = s[(s.category == "stairs") & (s.model == "axonmap") & (s.rho_um == 300) &
            (s.axlambda_um == 750) & (s.condition == "gray") & (s.implant == "medium")].iloc[0]
    assert row.median_survival == pytest.approx(3 / 4 - 0.1 + 0.01)  # middle photo
    assert row.median_log_contrast == pytest.approx(0.2)
    assert row.ci_low <= row.median_survival <= row.ci_high
    assert s[s.model == "scoreboard"].axlambda_um.isna().all()


def test_rankings_give_highest_and_lowest_per_setting():
    r = rankings(summarize(_fake_sweep()))
    assert len(r) == 2 * 9                                          # 2 inputs x 9 settings
    assert (r.highest == "landmark").all() and (r.lowest == "opening").all()


def test_figure_is_written(tmp_path):
    out = figure(summarize(_fake_sweep()), tmp_path / "fig7.png")
    assert out.stat().st_size > 10_000


def test_new_folder_is_allowed_and_run_v3_stays_frozen():
    assert OUT_DIR == RESULTS / "run_v3_by_rho"
    check_writable(OUT_DIR / "survival_by_rho.csv")
    check_writable(OUT_DIR / "fig7_survival_by_rho.png")
    for p in (RESULTS / "run_v3" / "survival_by_rho.csv",
              RESULTS / "run_v3" / "figures_v3" / "fig7_survival_by_rho.png",
              OUT_DIR / "survival_by_rho_v3.csv", SOURCE):
        with pytest.raises(ValueError):
            check_writable(p)
