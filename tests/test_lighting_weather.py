"""Checks for src/lighting_weather.py on small made-up tables (not real results)."""
import itertools

import numpy as np
import pandas as pd
import pytest

from src.lighting_weather import figure, summarize


def _fake_survival():
    rows = []
    photos = [("a", "opening", "day", "sunny"), ("b", "stairs", "day", "snow"),
              ("c", "stairs", "indoor", "indoor"), ("d", "curb_crossing", "night", "clear")]
    for (scene, cat, light, weather), model, implant, cond in itertools.product(
            photos, ["scoreboard", "axonmap"], ["low", "medium", "high"],
            ["gray", "edges", "highlight"]):
        surv = np.nan if cond == "highlight" else {"a": 0.5, "b": 1.5, "c": 0.8, "d": 1.0}[scene]
        rows.append(dict(scene=scene, category=cat, lighting=light, weather=weather, model=model,
                         implant=implant, condition=cond, survival_log_contrast=surv))
    return pd.DataFrame(rows)


def test_counts_and_medians_per_cell():
    s = summarize(_fake_survival())
    assert set(s.condition) == {"gray", "edges"}                     # highlight left out
    day = s[(s.factor == "lighting") & (s.level == "day") & (s.model == "axonmap") &
            (s.implant == "medium") & (s.condition == "gray")].iloc[0]
    assert day.n_photos == 2 and day.n_values == 2
    assert day["median"] == pytest.approx(1.0)                       # median of 0.5 and 1.5
    assert (day.n_opening, day.n_stairs, day.n_curb_crossing, day.n_landmark) == (1, 1, 0, 0)
    assert day.small_n
    # every photo is counted once per factor x model x implant x condition
    tot = s.groupby(["factor", "model", "implant", "condition"]).n_photos.sum()
    assert (tot == 4).all()


def test_levels_keep_fixed_order():
    s = summarize(_fake_survival())
    lv = s[(s.factor == "lighting") & (s.model == "axonmap") & (s.implant == "low") &
           (s.condition == "gray")].level.tolist()
    assert lv == ["day", "night", "indoor"]


def test_missing_lighting_raises():
    df = _fake_survival()
    df.loc[0, "lighting"] = np.nan
    with pytest.raises(ValueError):
        summarize(df)


def test_figure_is_written(tmp_path):
    out = tmp_path / "fig5.png"
    figure(summarize(_fake_survival()), out)
    assert out.stat().st_size > 10_000
