"""Time model build and prediction at several grid steps on the 960-electrode implant.

Run from the project root:   python -m src.benchmark
Writes results/benchmark_timings.csv with columns:
    model, implant, step, build_s, predict_s, n_grid_points

Notes
-----
* Builds are COLD: the axon map regenerates its nerve-fiber geometry (ignore_pickle=True), so
  build_s includes the work the cache would normally skip.
* predict_s times ONE model.predict_percept() call on the SYNTHETIC door scene ("gray"
  condition, anti-aliased). Image loading and preprocessing happen before the timer starts.
* Uses the project's default xrange/yrange, rho and axlambda (see src/simulate.py).
"""
import time
import warnings

import pandas as pd

from src.outputs import save_csv
from src.simulate import (AXON_CACHE, DEFAULT_AXLAMBDA, DEFAULT_RHO, PROJECT_ROOT, XRANGE,
                          YRANGE, antialias_for_implant, load_stimulus, make_implant)
from pulse2percept.models.retina import AxonMapModel, ScoreboardModel

STEPS = (0.5, 0.25, 0.1, 0.05)        # 0.5 = the current default, included for comparison
SCENE = PROJECT_ROOT / "data" / "scenes" / "SYNTHETIC_door.png"
OUT = PROJECT_ROOT / "results" / "benchmark_timings.csv"


def time_one(kind, implant, stim, step):
    """Return (build_s, predict_s, n_grid_points) for one model at one step."""
    common = dict(rho=DEFAULT_RHO, xrange=XRANGE, yrange=YRANGE, step=step, verbose=False)
    if kind == "scoreboard":
        model = ScoreboardModel(implant, **common)
    else:
        AXON_CACHE.parent.mkdir(exist_ok=True)
        model = AxonMapModel(implant, lam=DEFAULT_AXLAMBDA, axon_pickle=str(AXON_CACHE),
                             ignore_pickle=True, **common)
    t0 = time.perf_counter()
    model.build()
    build_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    model.predict_percept(stim)
    predict_s = time.perf_counter() - t0
    return build_s, predict_s, model.spatial.grid.x.size


def main():
    warnings.simplefilter("ignore", UserWarning)    # rho-vs-pitch warning; known, see README
    implant = make_implant("high", verbose=False)
    stim = antialias_for_implant(load_stimulus(SCENE, "gray"), implant)
    rows = []
    for step in STEPS:
        for kind in ("scoreboard", "axonmap"):
            build_s, predict_s, n = time_one(kind, implant, stim, step)
            rows.append(dict(model=kind, implant=f"high ({implant.n_electrodes} el.)",
                             step=step, build_s=round(build_s, 4),
                             predict_s=round(predict_s, 4), n_grid_points=n))
            print(f"{kind:10s} step={step:<5} points={n:>7}  "
                  f"build={build_s:8.3f} s  predict={predict_s:8.3f} s", flush=True)
    save_csv(pd.DataFrame(rows), OUT)       # refuses frozen runs (src/outputs.py)
    print("saved", OUT.relative_to(PROJECT_ROOT))


if __name__ == "__main__":
    main()
