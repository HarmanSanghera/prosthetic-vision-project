"""src/pipeline.py end to end on one tiny SYNTHETIC scene (made here, in a temp folder).

The grid is shrunk to one implant, one rho and one lambda so this runs in seconds. It checks
step order, timing output, skipping finished steps, --force, and stopping on a failure.
Nothing here writes into the project's results/ folder.
"""
import numpy as np
import pandas as pd
import pytest
from skimage.io import imsave

from src import pipeline
from src.pipeline import Config, PipelineError, run_pipeline

STEPS = ["run", "sweep", "baseline", "survival", "figures", "lighting_weather"]


@pytest.fixture
def tiny(tmp_path, monkeypatch):
    import src.simulate
    scene_dir, mask_dir, results = tmp_path / "scenes", tmp_path / "masks", tmp_path / "results"
    scene_dir.mkdir(); mask_dir.mkdir(); results.mkdir()
    img = np.full((60, 100), 40, np.uint8)
    img[15:45, 40:60] = 200                                  # a bright "doorway"
    mask = np.zeros((60, 100), np.uint8)
    mask[15:45, 40:60] = 255
    name = "SYNTHETIC_pipeline_door"
    imsave(scene_dir / f"{name}.png", img, check_contrast=False)
    imsave(mask_dir / f"{name}.png", mask, check_contrast=False)
    cats = tmp_path / "categories.csv"
    cats.write_text(f"mask,category\n{name},opening\n")
    credits = tmp_path / "credits.csv"
    credits.write_text(f"batch,group,photo,lighting,weather,mask_source\n"
                       f"9,openings,{name},day,clear,synthetic test mask\n")
    monkeypatch.setattr(src.simulate, "CATEGORY_CSV", cats)
    monkeypatch.setattr(src.simulate, "CREDITS_CSV", credits)
    return Config(results=results, tag="synthetic_test", scene_dir=scene_dir,
                  mask_dir=mask_dir, levels=("low",), rhos=(150,), lambdas=(250,),
                  scenes=(name,))


def _status(report):
    return [(name, status) for name, status, _ in report]


def test_pipeline_runs_all_steps_then_skips_then_forces(tiny):
    lines = []
    report = run_pipeline(tiny, out=lines.append)
    assert _status(report) == [(s, "ran") for s in STEPS]
    assert lines[0] == "[1/6] run: running ..."
    assert any(l.startswith("[5/6] figures: done in ") for l in lines)
    for key, path in tiny.paths.items():
        assert path.exists(), key
        assert "synthetic" in path.name
    assert len(list(tiny.paths["figures"].glob("*.png"))) == 6
    run = pd.read_csv(tiny.paths["survival_run"])
    assert set(run.scene) == {"SYNTHETIC_pipeline_door"} and len(run) == 2 * 3   # 2 models x 3 conds
    assert run[["batch", "lighting", "weather"]].iloc[0].astype(str).tolist() == ["9", "day", "clear"]
    assert not list(tiny.results.glob(".*partial*"))         # no leftover temp files

    again = run_pipeline(tiny, out=lambda _: None)            # everything done: all skipped
    assert _status(again) == [(s, "skipped") for s in STEPS]

    forced = run_pipeline(tiny, force=True, out=lambda _: None)
    assert _status(forced) == [(s, "ran") for s in STEPS]


def test_pipeline_resumes_after_interruption(tiny):
    run_pipeline(tiny, out=lambda _: None)
    tiny.paths["baseline"].unlink()                           # as if stopped during baseline
    report = run_pipeline(tiny, out=lambda _: None)
    # run and sweep are kept; baseline reruns, and so does everything after it
    assert _status(report) == [("run", "skipped"), ("sweep", "skipped"), ("baseline", "ran"),
                               ("survival", "ran"), ("figures", "ran"),
                               ("lighting_weather", "ran")]


def test_pipeline_stops_with_a_clear_message(tiny, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("baseline exploded")
    monkeypatch.setattr(pipeline, "run_baseline", boom)
    lines = []
    with pytest.raises(PipelineError) as err:
        run_pipeline(tiny, out=lines.append)
    assert err.value.step == "baseline"
    assert any("[3/6] baseline: FAILED" in l and "baseline exploded" in l for l in lines)
    assert tiny.paths["run"].exists() and tiny.paths["sweep"].exists()   # earlier steps kept
    assert not tiny.paths["survival_run"].exists()                       # later steps not run


def test_main_exits_nonzero_on_failure(monkeypatch):
    def fail(**k):
        raise PipelineError("run", RuntimeError("x"))
    monkeypatch.setattr(pipeline, "run_pipeline", fail)
    with pytest.raises(SystemExit) as e:
        pipeline.main([])
    assert e.value.code == 1


def test_pipeline_refuses_frozen_v2_names_before_running(tmp_path, monkeypatch):
    def must_not_run(*a, **k):
        raise AssertionError("a step ran")
    monkeypatch.setattr(pipeline, "run_all", must_not_run)
    lines = []
    with pytest.raises(PipelineError) as err:
        run_pipeline(Config(results=tmp_path, tag="v2"), out=lines.append)
    assert err.value.step == "setup" and isinstance(err.value.cause, ValueError)
    assert lines[0].startswith("not starting: refusing to write")
    assert not list(tmp_path.iterdir())


def test_lighting_weather_step_writes_fig5_and_reruns_alone(tiny):
    lines = []
    run_pipeline(tiny, out=lines.append)
    assert any(l.startswith("[6/6] lighting_weather: done in ") for l in lines)
    table = pd.read_csv(tiny.paths["lighting_weather"])
    assert set(table.factor) == {"lighting", "weather"} and (table.n_photos == 1).all()
    fig5 = tiny.paths["figures"] / "fig5_survival_by_lighting_weather.png"
    assert fig5.exists()
    fig5.unlink()                                             # as if stopped during step 6
    report = run_pipeline(tiny, out=lambda _: None)
    assert _status(report) == [(s, "skipped") for s in STEPS[:-1]] + [("lighting_weather", "ran")]
    assert fig5.exists()


@pytest.mark.parametrize("tag", ["v2", "v3"])
def test_pipeline_refuses_frozen_tags_before_running(tmp_path, monkeypatch, tag):
    def must_not_run(*a, **k):
        raise AssertionError("a step ran")
    monkeypatch.setattr(pipeline, "run_all", must_not_run)
    with pytest.raises(PipelineError) as err:
        run_pipeline(Config(results=tmp_path, tag=tag), out=lambda _: None)
    assert err.value.step == "setup" and isinstance(err.value.cause, ValueError)
    assert not list(tmp_path.iterdir())


def test_default_config_is_v4():
    assert Config().tag == "v4"
    assert Config().paths["run"].name == "RUN_v4.csv"
