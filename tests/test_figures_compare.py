"""Checks for src/figures_compare.py (fig 6) on small made-up tables (not real results)."""
import itertools

import numpy as np
import pandas as pd
import pytest

from src.figures_compare import figure, group_survival, load, rho_medians
from src.figures_v2 import G
from src.outputs import RESULTS


def _fake_run(d, tag, shift):
    d.mkdir()
    rows = []
    for g, i, m, c, l, r in itertools.product(G, range(3), ["scoreboard", "axonmap"],
                                              ["gray", "edges", "highlight"],
                                              ["low", "medium", "high"], [150, 300, 450]):
        rows.append(dict(scene=f"{g}_{i}", category=g, model=m, condition=c, implant=l,
                         rho_um=float(r), log_contrast=0.3 - r / 3000 + shift + i * 0.01))
    pd.DataFrame(rows).to_csv(d / f"SWEEP_rho_lambda_{tag}.csv", index=False)
    summ = [dict(metric=met, model=m, condition=c, implant=l, category=g, median=0.7 + shift,
                 ci_low=0.5, ci_high=1.1, n_photos=3)
            for met, m, c, l, g in itertools.product(
                ["survival_log_contrast", "survival_edge_band_log"], ["scoreboard", "axonmap"],
                ["gray", "edges"], ["low", "medium", "high"], G)]
    pd.DataFrame(summ).to_csv(d / f"SURVIVAL_summary_{tag}.csv", index=False)


@pytest.fixture
def runs(tmp_path):
    _fake_run(tmp_path / "a", "v2", 0.0)
    _fake_run(tmp_path / "b", "v3", 0.05)
    return load(((("v2", tmp_path / "a", "Run v2")), ("v3", tmp_path / "b", "Run v3")))


def test_rho_medians_pool_gray_and_edges_only(runs):
    y = rho_medians(runs["v2"][1])
    # median over 4 groups x 3 photos x 2 conditions: photo offsets 0, .01, .02 -> middle .01
    np.testing.assert_allclose(y.values, [0.3 - r / 3000 + 0.01 for r in (150, 300, 450)])


def test_group_survival_picks_the_headline_setting(runs):
    t = group_survival(runs["v3"][2], "gray")
    assert list(t.index) == G and np.allclose(t["median"], 0.75)


def test_figure_is_written(runs, tmp_path):
    out = figure(runs, tmp_path / "fig6.png")
    assert out.stat().st_size > 10_000


def test_figure_refuses_frozen_run_v2(runs):
    with pytest.raises(ValueError):
        figure(runs, RESULTS / "run_v2" / "fig6.png")


def test_default_output_is_allowed_and_published_copy_is_frozen():
    from src.figures_compare import OUT, PUBLISHED
    from src.outputs import check_writable
    check_writable(OUT)
    with pytest.raises(ValueError):
        check_writable(PUBLISHED)
