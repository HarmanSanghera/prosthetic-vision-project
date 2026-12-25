"""rho / lambda sweep (mentor answers 2026-12-24: rho and lambda become a main swept variable).

Run from the project root:   python -m src.sweep
Runs every real scene in data/scenes (SYNTHETIC files skipped) and writes
results/SWEEP_rho_lambda_<tag>.csv (tag from src/outputs.py, currently v4): one row per scene x feature x implant x model x
(rho, lambda) x condition, with the same metric columns as src/run.py. Each row's rho_um and
axlambda_um are read from the model that produced it (see run_scene).

The scoreboard model has no lambda, so it is run once per rho (axlambda_um is NaN there).
The axon map model is run for every (rho, lambda) pair.
"""
import warnings

import pandas as pd

from src.run import PROTECTED, run_scene, save_results
from src.outputs import output_paths
from src.simulate import SCENE_DIR, list_real_scenes, make_implant, make_model

RHOS_UM = (150, 300, 450)
LAMBDAS_UM = (250, 750, 1500)
IMPLANT_LEVELS = ("low", "medium", "high")
CONDITIONS = ("gray", "edges", "highlight")

OUT = output_paths()["sweep"]


def parameter_sets(rhos=RHOS_UM, lambdas=LAMBDAS_UM):
    """Every (kind, rho, lambda) to run. Scoreboard ignores lambda, so its lambda is None."""
    sets = [("scoreboard", rho, None) for rho in rhos]
    sets += [("axonmap", rho, lam) for rho in rhos for lam in lambdas]
    return sets


def run_sweep(scenes=None, levels=IMPLANT_LEVELS, rhos=RHOS_UM, lambdas=LAMBDAS_UM,
              conditions=CONDITIONS, scene_dir=SCENE_DIR, mask_dir=None):
    """Run the sweep and return one DataFrame (nothing is saved here).

    scenes : scene names without extension, or None for every real scene in scene_dir.
    """
    scenes = ([p.stem for p in list_real_scenes(scene_dir)] if scenes is None
              else list(scenes))
    if not scenes:
        raise FileNotFoundError(f"no real scenes in {scene_dir}")
    implants = {lvl: make_implant(lvl, verbose=False) for lvl in levels}
    extra = {} if mask_dir is None else {"mask_dir": mask_dir}
    frames = []
    for kind, rho, lam in parameter_sets(rhos, lambdas):
        params = dict(rho=rho) if lam is None else dict(rho=rho, axlambda=lam)
        models = {(lvl, kind): make_model(kind, implants[lvl], **params) for lvl in levels}
        for stem in scenes:
            scene = scene_dir / f"{stem}.png"
            if not scene.exists():
                raise FileNotFoundError(f"{scene} not found")
            df, _, _ = run_scene(scene, implants, models, conditions=conditions, **extra)
            frames.append(df)
            print(f"{stem}  {kind:10s} rho={rho}  lambda={lam}  rows={len(df)}", flush=True)
    return pd.concat(frames, ignore_index=True)


def save(df, out=OUT):
    """Save df to out, refusing frozen runs (see src/outputs.py)."""
    save_results(df, out)


def main():
    # pulse2percept warns when rho is wider than the electrode spacing; expected in this sweep.
    warnings.simplefilter("ignore", UserWarning)
    save(run_sweep())


if __name__ == "__main__":
    main()
