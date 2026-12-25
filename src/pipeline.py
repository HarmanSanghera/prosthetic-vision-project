"""One command for a whole run:   python -m src.pipeline   [--force]

Steps, in order (outputs named with the run tag from src/outputs.py, currently v4):
  1. run       src.run       -> results/RUN_<tag>.csv
  2. sweep     src.sweep     -> results/SWEEP_rho_lambda_<tag>.csv
  3. baseline  src.baseline  -> results/BASELINE_<tag>.csv
  4. survival  src.survival  -> results/SURVIVAL_{RUN,SWEEP,summary}_<tag>.csv + fig 4
  5. figures   src.figures_v2 -> results/figures_<tag>/fig0-fig3
  6. lighting_weather  src.lighting_weather -> results/SURVIVAL_by_lighting_weather_<tag>.csv
                       + results/figures_<tag>/fig5

Picking up after an interruption: a step whose outputs all exist is skipped, so rerunning
the same command continues where it stopped. Outputs are written atomically (src/outputs.py),
so an interrupted step never leaves a file that looks finished. Once a step actually runs,
every later step runs too, because its inputs have changed. --force reruns every step.

If a step fails, the pipeline stops, says which step and why, and exits with status 1.
Frozen earlier runs (results/run_v2/, results/run_v3/, results/practice_run_v1/, *_v2 and
*_v3 files) are never written to.
"""
import argparse
import sys
import time
import traceback
import warnings
from dataclasses import dataclass, field
from pathlib import Path

# Simulation modules first: pulse2percept asks matplotlib for the TkAgg backend when it is
# imported. That is harmless before pyplot is loaded, but fails on machines without Tk if the
# plotting modules (which load pyplot with the Agg backend) were imported first.
from src.baseline import run_baseline
from src.run import IMPLANT_LEVELS, MODEL_KINDS, run_all, save_results
from src.simulate import CONDITIONS, MASK_DIR, SCENE_DIR
from src.sweep import LAMBDAS_UM, RHOS_UM, run_sweep
from src.outputs import RESULTS, RUN_TAG, check_writable, output_paths   # noqa: E402
import src.figures_v2 as figures                          # noqa: E402
import src.survival as survival                           # noqa: E402
import src.lighting_weather as lighting_weather           # noqa: E402

FIGURE_NAMES = ("fig0_headline.png", "fig1_log_contrast_by_group_implant.png",
                "fig2_rho_lambda_effect.png", "fig3_group_ranking_across_sweep.png")


@dataclass
class Config:
    """What to run. The defaults are the full run; tests shrink them."""
    results: Path = RESULTS
    tag: str = RUN_TAG
    scene_dir: Path = SCENE_DIR
    mask_dir: Path = MASK_DIR
    levels: tuple = IMPLANT_LEVELS
    kinds: tuple = MODEL_KINDS
    conditions: tuple = CONDITIONS
    rhos: tuple = RHOS_UM
    lambdas: tuple = LAMBDAS_UM
    scenes: tuple = None          # scene stems in scene_dir; None = every real scene
    paths: dict = field(init=False)

    def __post_init__(self):
        self.paths = output_paths(self.tag, self.results)


@dataclass
class Step:
    name: str
    outputs: list
    run: callable


def build_steps(cfg):
    p = cfg.paths
    stems = None if cfg.scenes is None else list(cfg.scenes)
    paths = None if stems is None else [Path(cfg.scene_dir) / f"{s}.png" for s in stems]
    return [
        Step("run", [p["run"]], lambda: save_results(
            run_all(scenes=paths, levels=cfg.levels, kinds=cfg.kinds, conditions=cfg.conditions,
                    scene_dir=cfg.scene_dir, mask_dir=cfg.mask_dir), p["run"])),
        Step("sweep", [p["sweep"]], lambda: save_results(
            run_sweep(scenes=stems, levels=cfg.levels, rhos=cfg.rhos, lambdas=cfg.lambdas,
                      conditions=cfg.conditions, scene_dir=cfg.scene_dir,
                      mask_dir=cfg.mask_dir), p["sweep"])),
        Step("baseline", [p["baseline"]], lambda: save_results(
            run_baseline(scenes=paths, scene_dir=cfg.scene_dir, mask_dir=cfg.mask_dir,
                         conditions=cfg.conditions), p["baseline"])),
        Step("survival", [p["survival_run"], p["survival_sweep"], p["survival_summary"],
                          p["figures"] / "fig4_survival_by_group.png"],
             lambda: survival.main(cfg.results, cfg.tag)),
        Step("figures", [p["figures"] / n for n in FIGURE_NAMES],
             lambda: figures.make_all(cfg.results, p["figures"], cfg.tag)),
        Step("lighting_weather",
             [p["lighting_weather"], p["figures"] / lighting_weather.FIGURE_NAME],
             lambda: lighting_weather.run(cfg.results, cfg.tag)),
    ]


def _fmt(seconds):
    m, s = divmod(int(round(seconds)), 60)
    h, m = divmod(m, 60)
    return f"{h}h{m:02d}m{s:02d}s" if h else (f"{m}m{s:02d}s" if m else f"{seconds:.1f}s")


def run_pipeline(cfg=None, force=False, out=print):
    """Run every step; returns [(step, "ran" | "skipped" | "failed", seconds)].

    Raises PipelineError (after printing a clear message) if a step fails.
    """
    cfg = cfg or Config()
    steps = build_steps(cfg)
    try:                                   # refuse frozen names now, not after an hour of work
        for step in steps:
            for o in step.outputs:
                check_writable(o)
    except ValueError as e:
        out(f"not starting: {e}")
        raise PipelineError("setup", e) from e
    report, upstream_ran, t_all = [], False, time.perf_counter()
    for i, step in enumerate(steps, 1):
        head = f"[{i}/{len(steps)}] {step.name}"
        if not force and not upstream_ran and all(Path(o).exists() for o in step.outputs):
            out(f"{head}: skipped (outputs already exist; use --force to redo)")
            report.append((step.name, "skipped", 0.0))
            continue
        out(f"{head}: running ...")
        t0 = time.perf_counter()
        try:
            step.run()
        except Exception as e:
            dt = time.perf_counter() - t0
            report.append((step.name, "failed", dt))
            out(f"{head}: FAILED after {_fmt(dt)}: {type(e).__name__}: {e}")
            out("Steps before this one are saved. Fix the problem and run "
                "`python -m src.pipeline` again to continue from this step.")
            raise PipelineError(step.name, e) from e
        missing = [str(o) for o in step.outputs if not Path(o).exists()]
        if missing:
            report.append((step.name, "failed", time.perf_counter() - t0))
            out(f"{head}: FAILED: finished but did not write {missing}")
            raise PipelineError(step.name, FileNotFoundError(missing))
        dt = time.perf_counter() - t0
        report.append((step.name, "ran", dt))
        upstream_ran = True
        out(f"{head}: done in {_fmt(dt)}")
    out(f"pipeline finished in {_fmt(time.perf_counter() - t_all)}")
    return report


class PipelineError(RuntimeError):
    def __init__(self, step, cause):
        super().__init__(f"step '{step}' failed: {cause}")
        self.step, self.cause = step, cause


def main(argv=None):
    p = argparse.ArgumentParser(description="Run the whole pipeline for the current run tag.")
    p.add_argument("--force", action="store_true", help="redo every step, even if done")
    a = p.parse_args(argv)
    warnings.simplefilter("ignore", UserWarning)   # rho wider than electrode spacing, expected
    try:
        run_pipeline(force=a.force)
    except PipelineError:
        traceback.print_exc(limit=3)
        sys.exit(1)


if __name__ == "__main__":
    main()
