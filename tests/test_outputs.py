"""The frozen-run rules and atomic writes in src/outputs.py. Uses temp files only."""
import pandas as pd
import pytest

from src.outputs import (PROJECT_ROOT, RESULTS, RUN_TAG, check_writable, output_paths,
                         save_csv)


def test_output_paths_use_the_run_tag():
    p = output_paths()
    assert RUN_TAG == "v3"
    assert {k: v.name for k, v in p.items()} == {
        "run": "RUN_v3.csv", "sweep": "SWEEP_rho_lambda_v3.csv", "baseline": "BASELINE_v3.csv",
        "survival_run": "SURVIVAL_RUN_v3.csv", "survival_sweep": "SURVIVAL_SWEEP_v3.csv",
        "survival_summary": "SURVIVAL_summary_v3.csv",
        "lighting_weather": "SURVIVAL_by_lighting_weather_v3.csv", "figures": "figures_v3"}
    assert all(v.parent == RESULTS for v in p.values())


@pytest.mark.parametrize("path", [
    RESULTS / "run_v2" / "RUN_v3.csv",                    # inside the frozen v2 run
    RESULTS / "run_v2",
    RESULTS / "practice_run_v1" / "anything.csv",         # inside the practice run
    RESULTS / "RUN_v2.csv",                               # a *_v2 file in results/
    RESULTS / "figures_v2" / "fig0_headline.png",         # a *_v2 folder in the project
    PROJECT_ROOT / "data" / "SURVIVAL_summary_v2.csv",
])
def test_frozen_locations_are_refused(path):
    with pytest.raises(ValueError):
        check_writable(path)


def test_v2_named_file_is_refused_anywhere(tmp_path):
    with pytest.raises(ValueError):
        check_writable(tmp_path / "SWEEP_rho_lambda_v2.csv")


@pytest.mark.parametrize("name", ["RUN_v3.csv", "figures_v3/fig0_headline.png",
                                  "CHECK_metrics.csv", "benchmark_timings.csv"])
def test_current_outputs_are_allowed(name):
    assert check_writable(RESULTS / name) == (RESULTS / name).resolve()


def test_save_csv_is_atomic_and_refuses_frozen(tmp_path):
    out = save_csv(pd.DataFrame({"a": [1, 2]}), tmp_path / "sub" / "RUN_v3.csv")
    assert pd.read_csv(out).a.tolist() == [1, 2]
    assert sorted(p.name for p in (tmp_path / "sub").iterdir()) == ["RUN_v3.csv"]  # no .partial
    with pytest.raises(ValueError):
        save_csv(pd.DataFrame({"a": [1]}), tmp_path / "RUN_v2.csv")
    assert not (tmp_path / "RUN_v2.csv").exists()
