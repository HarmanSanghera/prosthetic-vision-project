# Run v2: 60 photos, rho/lambda sweep, input baseline

**Status: exploratory.** Model parameters, metric settings and mask methods are still being
reviewed with my mentor; the numbers below are not final findings. Every number here comes
from the CSVs in [`results/run_v2/`](results/run_v2/).

## What this run did

- **Photos:** 60 photos from Open Images V7 (CC BY 2.0, credits in
  [`data/photo_credits.csv`](data/photo_credits.csv)), 15 in each of four groups:
  openings, curbs & crossings, stairs, landmarks. Each photo has one mask covering 0.7–42%
  of the frame. Masks come from three sources: 30 drawn by Claude, 18 Open Images boxes,
  10 Open Images outlines, 2 outlines finished by Claude.
- **Simulation:** 3 implants (60, 240, 960 electrodes, same footprint), 2 models
  (scoreboard, axon map), 3 inputs (gray, edges, highlight).
  - Main run: rho = 150 µm, lambda = 500 µm (placeholders) → `RUN_v2.csv`, 1,080 rows.
  - Sweep: rho 150, 300, 450 µm × lambda 250, 750, 1500 µm (scoreboard ignores lambda) →
    `SWEEP_rho_lambda_v2.csv`, 6,480 rows.
- **Baseline:** the same contrast metrics measured on the input image *before* simulation
  (`BASELINE_v2.csv`, 180 rows), so that **survival = percept contrast / input contrast**.
  1 means all of the input's contrast is still there.

The main metric is `log_contrast` = |log(mean inside the mask / mean outside)|, which treats
darker and brighter features the same. "highlight" (everything but the feature blacked out)
is an idealized upper bound and is left out of the comparisons below.

## What it found

![Fig 1](results/run_v2/figures_v2/fig1_log_contrast_by_group_implant.png)

**Fig 1, contrast left in the percept.** With the edges input, curbs & crossings have the
least contrast left (group medians 0.06–0.12, against 0.19–0.39 for the other groups).
With the gray input the four groups overlap (medians 0.19–0.37).

**More electrodes help a little.** Going from 60 to 960 electrodes raises `log_contrast`
for 65–72% of photos, by a median of 14–20% (gray and edges).

![Fig 3](results/run_v2/figures_v2/fig3_group_ranking_across_sweep.png)

**Fig 3, rho and lambda.** Wider phosphenes (larger rho) lower contrast: at the medium
implant the median `log_contrast` falls from 0.26 to 0.17 as rho goes from 150 to 450 µm
(scoreboard). Larger lambda lowers it a little more for the axon map. Edge contrast barely
changes (medians 0.15–0.17). Across all 36 sweep settings, curbs & crossings rank last with
the edges input in 36 of 36, and stairs rank first in 34 of 36.

![Fig 4](results/run_v2/figures_v2/fig4_survival_by_group.png)

**Fig 4, survival (percept / input).** The baseline changes the picture:

- **Curbs & crossings start with little contrast in the edges input** (baseline median 0.12,
  against 0.34–0.46 for the other groups). Much of their low percept score is already in
  the input.
- **With the gray input, curbs & crossings keep about all of their contrast** (survival
  0.95–1.15) and **landmarks lose the most** (0.47–0.69). That order holds in all 36 sweep
  settings (curbs first 36/36, landmarks last 36/36).
- **With the edges input, curbs & crossings are no longer clearly worst.** With the axon map
  model they keep about half (0.47–0.53), the lowest median at every implant, but their 95%
  intervals overlap the other groups'. In the sweep they rank last in 27 of 36 settings.
  Stairs rank first in 33 of 36.

## What's solid and what's uncertain

**Fairly solid**
- The data checks: every photo present, no missing metric values, expected row counts.
- Larger rho lowers whole-feature contrast.
- With the gray input, landmarks keep the least of their contrast and curbs & crossings the
  most, in every sweep setting.

**Uncertain**
- Only 15 photos per group; most group differences have overlapping 95% intervals.
- **Mask source is mixed up with group:** all 15 curb masks were drawn by Claude and 10 of
  15 landmark masks are Open Images outlines, so mask method and group can't be separated.
- **Survival can exceed 1:** 28–29% of rows for `log_contrast` and 39–46% for edge contrast.
  In the edges input, 36% of curb rows switch between darker and brighter than their
  surroundings (column `direction_flipped`); the log metrics hide that.
- Very small baselines inflate survival (largest 29.4, landmarks_17, baseline 0.008), so
  medians are used throughout.
- One curb photo (curbs_crossings_16) is an outlier in the gray input (`log_contrast`
  1.17–1.35, against curb group medians of 0.27–0.37): its thin mask lies in deep shadow
  with bright sky outside it.
- rho/lambda in the main run, the 1.0 dva edge band, the SSIM blur and the anti-aliasing
  step are placeholders.
- "Survival" compares the percept with the input image only; it says nothing yet about
  what a person would actually see.

## What changed from the practice run

The practice run's code and data are tagged
[`practice-run-v1`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/practice-run-v1).
Its results were a pipeline check and were not committed.

| | Practice run | Run v2 |
|---|---|---|
| Scenes | 10 practice scenes, 15 masks | 60 Open Images photos, 15 per group, one mask each |
| Groups | opening, edge, obstacle | openings, curbs & crossings, stairs, landmarks (obstacles dropped) |
| rho / lambda | fixed placeholders | main run at placeholders plus a 3 × 3 sweep |
| Baseline | none (contrast left only) | input-image baseline and survival |

## How to rerun

```bash
git checkout run-v2
source .venv/bin/activate
pip install -r requirements.txt
pytest                      # all tests should pass
python -m src.run           # results/RUN_v2.csv
python -m src.sweep         # results/SWEEP_rho_lambda_v2.csv (about 1 hour)
python -m src.baseline      # results/BASELINE_v2.csv
python -m src.survival      # results/SURVIVAL_*_v2.csv and figures_v2/fig4
```

The scripts write to `results/`; the copies in `results/run_v2/` were made by hand from
those outputs. Figures 1–3 were made with a one-off plotting script that is not yet in the
repository.
