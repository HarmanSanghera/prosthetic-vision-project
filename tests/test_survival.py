"""Checks for src/survival.py's join and ratio logic on small made-up tables (no real data)."""
import numpy as np
import pandas as pd
import pytest

from src.survival import PROTECTED, _check_writable, add_survival, bootstrap_median


def _tables():
    base = pd.DataFrame({"scene": ["a", "a", "b"], "feature": "main",
                         "condition": ["gray", "highlight", "gray"],
                         "feature_contrast": [0.5, np.nan, 2.0],
                         "log_contrast": [0.69, np.nan, 0.69], "edge_band_log": [0.2, 0.4, 0.1]})
    run = pd.DataFrame({"scene": ["a", "a", "a", "b"], "feature": "main",
                        "condition": ["gray", "gray", "highlight", "gray"],
                        "model": ["scoreboard", "axonmap", "scoreboard", "scoreboard"],
                        "feature_contrast": [0.8, 1.2, 9.0, 1.5],
                        "log_contrast": [0.345, 0.18, 2.2, 0.405],
                        "edge_band_log": [0.1, 0.2, 1.0, 0.05]})
    return run, base


def test_survival_is_percept_over_baseline():
    run, base = _tables()
    out = add_survival(run, base)
    assert len(out) == len(run)                                   # no rows added or lost
    np.testing.assert_allclose(out.survival_log_contrast.iloc[[0, 3]], [0.5, 0.405 / 0.69])
    np.testing.assert_allclose(out.survival_edge_band_log, [0.5, 1.0, 2.5, 0.5])
    assert np.isnan(out.survival_log_contrast.iloc[2])             # highlight: NaN baseline


def test_direction_flip_flag():
    run, base = _tables()
    out = add_survival(run, base)
    # a: darker in input (0.5); percept 0.8 darker (no flip), 1.2 brighter (flip)
    assert out.direction_flipped.tolist() == [False, True, False, False]


def test_missing_baseline_raises():
    run, base = _tables()
    with pytest.raises(ValueError):
        add_survival(run, base[base.scene != "b"])
    with pytest.raises(ValueError):
        add_survival(run, pd.concat([base, base.iloc[[0]]]))       # duplicate baseline row


def test_bootstrap_median_and_writable_guard():
    med, lo, hi, n = bootstrap_median([1, 2, 3, np.nan, 4, 5])
    assert med == 3 and n == 5 and lo <= med <= hi
    with pytest.raises(ValueError):
        _check_writable(PROTECTED / "x.csv")


def test_fig4_axis_fits_every_interval_up_to_the_cap():
    from src.survival import Y_CAP, y_top
    assert y_top([0.5, 0.9]) == 1.2                       # at least room for the 1.0 line
    assert y_top([0.8, 1.54]) == pytest.approx(1.6)       # run v3's largest end fits
    assert y_top([1.0, 1.54, np.nan]) == pytest.approx(1.6)
    assert y_top([0.8, 9.0]) == Y_CAP                     # extreme ends are clipped instead


def test_fig4_marks_clipped_intervals(tmp_path):
    import itertools
    from src.survival import GROUPS, IMPLANTS, figure
    rows = [dict(metric="survival_log_contrast", model=m, condition=c, implant=i, category=g,
                 median=0.8, ci_low=0.5, ci_high=9.0 if g == "curb_crossing" else 1.1,
                 n_photos=3)
            for m, c, i, g in itertools.product(["scoreboard", "axonmap"], ["gray", "edges"],
                                                IMPLANTS, GROUPS)]
    out = tmp_path / "fig4.png"
    figure(pd.DataFrame(rows), out)
    assert out.stat().st_size > 10_000
