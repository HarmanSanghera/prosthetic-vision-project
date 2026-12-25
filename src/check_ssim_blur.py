"""Pipeline check: how does the SSIM reference blur change the order of the implants?

Run from the project root:   python -m src.check_ssim_blur [scene_stem]
Writes results/CHECK_ssim_blur_<scene>.csv. This is a sensitivity CHECK, not a finding; the
default blur_sigma_dva in src/metrics.py is not changed.
"""
import sys
import warnings

import pandas as pd

from src.metrics import ssim_score
from src.outputs import save_csv
from src.simulate import (CONDITIONS, PROJECT_ROOT, SCENE_DIR, find_masks, list_real_scenes,
                          make_implant, make_model, simulate)

BLURS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)      # dva; 0.5, 1 and 2 are the ones asked for


def main(stem=None):
    """stem: scene name without extension; default is the first real scene in data/scenes."""
    warnings.simplefilter("ignore", UserWarning)
    if stem is None:
        stem = list_real_scenes()[0].stem
    scene = SCENE_DIR / f"{stem}.png"
    any_mask = next(iter(find_masks(scene).values()))   # only "highlight" uses a mask
    rows = []
    for lvl in ("low", "medium", "high"):
        implant = make_implant(lvl, verbose=False)
        for kind in ("scoreboard", "axonmap"):
            model = make_model(kind, implant)
            for cond in CONDITIONS:
                p = simulate(scene, any_mask, implant, model, cond)
                for b in BLURS:
                    rows.append(dict(scene=stem, implant=lvl, n_electrodes=implant.n_electrodes,
                                     model=kind, condition=cond, blur_sigma_dva=b,
                                     ssim=ssim_score(p, scene, model, blur_sigma_dva=b)))
    df = pd.DataFrame(rows)
    out = PROJECT_ROOT / "results" / f"CHECK_ssim_blur_{stem}.csv"
    save_csv(df, out)                       # refuses frozen runs (src/outputs.py)
    print("saved", out.relative_to(PROJECT_ROOT))
    return df


if __name__ == "__main__":
    main(*sys.argv[1:])
