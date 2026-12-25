"""Where a run's outputs go, and what must never be overwritten.

Every script that writes results uses this module, so the rules live in one place:

* RUN_TAG names the current run ("v4"). Output files are RUN_<tag>.csv,
  SWEEP_rho_lambda_<tag>.csv, BASELINE_<tag>.csv, SURVIVAL_*_<tag>.csv (including
  SURVIVAL_by_lighting_weather_<tag>.csv) and figures in
  results/figures_<tag>/.
* check_writable refuses any path inside results/run_v2/, results/run_v3/ or
  results/practice_run_v1/, any file whose name ends in _v2 or _v3 (e.g. RUN_v3.csv), and any
  project folder whose name ends in _v2 or _v3 (e.g. results/figures_v3/). Earlier runs are
  frozen.
* save_csv / save_figure write to a temporary file first and then rename it, so an
  interrupted write never leaves a half-finished file that looks complete (src.pipeline
  skips steps whose outputs exist).

Deliberately light (no pulse2percept import), so plotting scripts can use it too.
"""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT_ROOT / "results"
RUN_TAG = "v4"
PROTECTED = RESULTS / "practice_run_v1"                 # the frozen practice run
PROTECTED_DIRS = (RESULTS / "run_v2", RESULTS / "run_v3", PROTECTED)   # frozen earlier runs
FROZEN_SUFFIXES = ("_v2", "_v3")                        # names that are never overwritten


def output_paths(tag=RUN_TAG, results=RESULTS):
    """All output paths of one run, by role."""
    results = Path(results)
    return {
        "run": results / f"RUN_{tag}.csv",
        "sweep": results / f"SWEEP_rho_lambda_{tag}.csv",
        "baseline": results / f"BASELINE_{tag}.csv",
        "survival_run": results / f"SURVIVAL_RUN_{tag}.csv",
        "survival_sweep": results / f"SURVIVAL_SWEEP_{tag}.csv",
        "survival_summary": results / f"SURVIVAL_summary_{tag}.csv",
        "lighting_weather": results / f"SURVIVAL_by_lighting_weather_{tag}.csv",
        "figures": results / f"figures_{tag}",
    }


def check_writable(path):
    """Return the resolved path, or raise ValueError if it would overwrite a frozen run."""
    path = Path(path).resolve()
    for d in PROTECTED_DIRS:
        d = d.resolve()
        if path == d or d in path.parents:
            raise ValueError(f"refusing to write into {d}: that run is frozen")
    if path.stem.endswith(FROZEN_SUFFIXES):
        raise ValueError(f"refusing to write {path.name}: *_v2 and *_v3 files belong to frozen runs")
    root = PROJECT_ROOT.resolve()
    if root in path.parents:                            # folder names inside the project
        for part in path.relative_to(root).parts[:-1]:
            if part.endswith(FROZEN_SUFFIXES):
                raise ValueError(f"refusing to write into {part}/: it belongs to a frozen run")
    return path


def _tmp_name(path):
    return path.with_name(f".{path.stem}.partial{path.suffix}")


def save_csv(df, path):
    """Write df to path as CSV (atomically), refusing frozen locations."""
    path = check_writable(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = _tmp_name(path)
    df.to_csv(tmp, index=False)
    os.replace(tmp, path)
    return path


def save_figure(fig, path, **kwargs):
    """fig.savefig(path) atomically, refusing frozen locations."""
    path = check_writable(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = _tmp_name(path)
    fig.savefig(tmp, **kwargs)
    os.replace(tmp, path)
    return path
