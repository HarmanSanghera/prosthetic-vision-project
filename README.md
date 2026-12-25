# What Survives? A Simulated Prosthetic Vision Project

**Status:** Run v2: 60 photos, exploratory; numbers under review with my mentor.

**Contents:** [Research question](#research-question) ·
[Run v2 at a glance](#run-v2-at-a-glance) · [Setup](#setup) ·
[Folder layout](#folder-layout) · [Runs](#runs) · [Project log](#project-log) ·
[Acknowledgments](#acknowledgments) · [Photo credits](#photo-credits)

## Research question

How do **implant resolution**, **perceptual model** and **image preprocessing** affect whether
navigation-critical features (openings, curbs & crossings, stairs, landmarks) remain
detectable in simulated retinal-implant vision?

Simulations use [pulse2percept](https://github.com/pulse2percept/pulse2percept) (installed
version pinned in `requirements.txt`).

## Run v2 at a glance

![Share of each photo's contrast that survives, by group, with gray and edge input](results/run_v2/figures_v2/fig0_headline.png)

*Median share of each photo's input contrast left in the percept (1 = all kept), axon map
model, 240 electrodes; lines are 95% intervals.*

- **Wider phosphenes cost contrast:** median contrast falls from 0.26 to 0.17 as rho grows
  from 150 to 450 µm (scoreboard model, 240 electrodes).
- **With gray input, landmarks keep the least and curbs & crossings the most:** that order
  holds in 36 of 36 sweep settings.
- **With edge input, curbs & crossings start with little to lose:** their input contrast is
  0.12, the lowest of the four groups.

Full results, methods and limitations: [`RESULTS_v2.md`](RESULTS_v2.md). Release:
[Run v2 (60 photos)](https://github.com/HarmanSanghera/prosthetic-vision-project/releases/tag/run-v2-60photos).

## Setup

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the tests:

```bash
pytest
```

Open the notebooks:

```bash
jupyter notebook notebooks/
```

> **macOS note:** pulse2percept 0.11.0 switches matplotlib to the `TkAgg` backend on import, and
> Homebrew's Python has no Tk. In notebooks, import `pulse2percept` *before*
> `matplotlib.pyplot`, then run `%matplotlib inline` (see `notebooks/00_gallery_examples.ipynb`).

### Reproduce run v2

From the project root, with the virtualenv active:

```bash
python -m src.run          # main run          -> results/RUN_v2.csv
python -m src.sweep        # rho/lambda sweep  -> results/SWEEP_rho_lambda_v2.csv (about 1 hour)
python -m src.baseline     # input baseline    -> results/BASELINE_v2.csv
python -m src.survival     # survival          -> results/SURVIVAL_*_v2.csv and fig 4
python -m src.figures_v2 --data results --out results/figures_v2   # figs 0-3
```

These write to `results/` and leave the committed copies in `results/run_v2/` as they are.
Nothing is ever written into `results/practice_run_v1/`.

## Folder layout

```
data/
  scenes/                60 Open Images photos, 15 per group (openings, curbs & crossings,
                         stairs, landmarks)
  masks/                 one binary mask per scene, marking the feature (same filename)
  photo_credits.csv      author, license, source page and mask source for every photo
  feature_categories.csv the group of each mask
  practice_v1/           scenes, masks and categories from the practice run
  excluded/              masks and scenes removed from the analysis (kept, not deleted)
  reference_conditions/  gray/edges/highlight versions shipped with the photos, for checking
                         only (local only, not in git; the pipeline makes its own)
notebooks/               exploration and analysis notebooks
src/                     pipeline code (simulation, metrics, run, sweep, baseline, survival,
                         figures)
tests/                   pytest checks for src/
results/
  run_v2/                run v2 tables (RUN, SWEEP, BASELINE, SURVIVAL) and figures_v2/
  practice_run_v1/       pipeline-check results from the practice run (frozen)
METRICS.md               metrics declared before the full run, with mentor answers
RESULTS_v2.md            run v2 results page
RELEASE_NOTES_v2.md      notes for the run v2 release
```

Any file whose name contains `SYNTHETIC` / `synthetic` was generated in code for testing and is
**not** real data.

## Runs

| | Practice run | Run v2 |
|---|---|---|
| Scenes | 10 practice photos, 15 masks | 60 Open Images photos, 60 masks |
| Groups | opening, edge, obstacle | openings, curbs & crossings, stairs, landmarks |
| rho / lambda | 150 / 500 µm only | 150 / 500 µm, plus a 3 × 3 sweep |
| Input baseline and survival | no | yes |
| Results | [`results/practice_run_v1/`](results/practice_run_v1/) (pipeline checks, not findings) | [`results/run_v2/`](results/run_v2/), [`RESULTS_v2.md`](RESULTS_v2.md) |
| Tag | [`practice-run-v1`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/practice-run-v1) | [`run-v2-60photos`](https://github.com/HarmanSanghera/prosthetic-vision-project/releases/tag/run-v2-60photos) |

## Project log

### 2026-12-24: Run v2 results and release

**Built**
- Ran all 60 photos: `results/run_v2/RUN_v2.csv` (1080 rows: 3 implants × 2 models ×
  3 conditions per photo), `SWEEP_rho_lambda_v2.csv` (6480 rows), `BASELINE_v2.csv`
  (180 rows) and the survival tables.
- `src/figures_v2.py` makes figures 0–3; `src/survival.py` makes figure 4.
- [`RESULTS_v2.md`](RESULTS_v2.md) summarizes the run; the practice run's pipeline checks are
  kept in `results/practice_run_v1/`. Tagged `run-v2-60photos` and published as the release
  "Run v2 (60 photos)".

**Placeholders / open questions for mentor**
- rho / lambda: the main run uses 150 / 500 µm (placeholders), and the sweep grid
  (rho 150, 300, 450 × lambda 250, 750, 1500 µm) is a placeholder too until settled.
- Edge band width: a fixed 1.0 dva.
- SSIM reference blur: `blur_sigma_dva = 1.0`.
- Anti-aliasing: to the electrode spacing before simulation, and to the percept grid for the
  input baseline.
- Mask method is mixed up with group: all 15 curb & crossing masks were drawn by Claude.
- Survival can exceed 1 (28–29% of rows), so medians are reported, not means.

**Next run**
- 120 photos, 30 per group.
- Tag each photo with its lighting and weather.
- Use rho / lambda settled with my mentor.

### 2026-12-24: Input baseline and survival

`src/baseline.py` scores the input image with the same metrics, on the same percept grid,
before simulation; `src/survival.py` divides the percept value by that baseline (1 = all of
the input's contrast kept). The input is blurred to the grid scale first so thin edges don't
alias. `highlight` has no contrast outside the feature in its input, so its whole-feature
survival is left undefined.

### 2026-12-24: 60 Open Images photos with masks

Replaced the practice photos with 60 Open Images V7 photos (CC BY 2.0), 15 per group, each
with one mask covering 0.7–42% of the frame. Mask sources (recorded per photo in
`data/photo_credits.csv` and in every results row): 30 drawn by Claude, 18 Open Images boxes,
10 Open Images outlines, 2 Open Images outlines finished by Claude. Several masks were fixed
and stairs_01 re-cropped after review. The practice data moved to `data/practice_v1/`.

### 2026-12-24: rho / lambda sweep

`src/sweep.py` runs every photo at rho 150, 300, 450 µm × lambda 250, 750, 1500 µm. The
scoreboard model has no lambda, so it runs once per rho: 12 settings and 108 rows per photo.
Every results row records the rho, lambda and grid step of the model actually built.

### 2026-12-24: Feature groups changed, obstacles dropped

Mentor answers recorded in `METRICS.md`. The groups are now openings, curbs & crossings,
stairs and landmarks (buses, trains and sign panels). Obstacles left the main analysis because
canes already handle them; their masks and scenes are kept in `data/excluded/`.

### 2026-11-27: Metrics declared, pipeline check on all 10 scenes

Primary and secondary metrics are declared in `METRICS.md` (before the full run). The edge band
is now a fixed 1.0 dva (placeholder). `python -m src.check_all` ran every scene through all
18 conditions as a pipeline check (`results/CHECK_*`, not committed, not findings): no
crashes or NaN values. Two masks cover more than half the footprint (door_01, staircase_04).
`python -m src.check_ssim_blur` tests how the SSIM reference blur changes the implant order.

### 2026-11-26: Default grid step changed from 0.5° to 0.1°

The old 0.5° step was coarser than the 24×40 grid's electrode spacing (~125 µm ≈ 0.46°), so it
couldn't resolve individual phosphenes on the densest implant. 0.1° gives about 5 grid points
per spacing for about 18 s of estimated model time on the full run (see benchmark below).
Synthetic figures and CSV regenerated at 0.1°.

### 2026-11-26: Model timing benchmark

Benchmark (`python -m src.benchmark`, 960-electrode implant, cold builds, Apple M5): estimated
model time for 15 scenes × 18 conditions is about 2 s at step 0.5°, 5.5 s at 0.25°, 18 s at
0.1° and 73 s at 0.05°, excluding image loading and metrics (`results/benchmark_timings.csv`).

### 2026-11-26: Setup and pipeline skeleton

**Built**
- Python 3.12 environment with pulse2percept 0.11.0 (pinned in `requirements.txt`).
- `notebooks/00_gallery_examples.ipynb`: three pulse2percept gallery examples (ImageStimulus,
  AxonMapModel, custom electrode array), adapted from v0.10.0 to the 0.11.0 API.
- `src/simulate.py`: three implants with the same footprint (Argus II 6×10; 12×20 and 24×40
  custom grids covering 5.175 × 2.875 mm ≈ ±9.5 × ±5.3 dva), Scoreboard and AxonMap models,
  three preprocessing conditions (gray / edges / highlight), and anti-aliasing to the
  electrode spacing before sampling.
- `src/metrics.py`: `feature_contrast` and `ssim_score`. Masks are mapped onto the percept
  grid through the model's own retinal coordinates.
- `tests/`: 17 pytest checks, including a mask-alignment cross-check against pulse2percept's
  own output.
- `notebooks/01_explore.ipynb`: 3 × 2 × 3 run on a **synthetic** door scene only. Outputs are
  in `results/SYNTHETIC_*`. These are pipeline checks, not findings.

**Placeholders / open questions for mentor**
- `rho = 150 µm`, `axlambda = 500 µm`: illustrative gallery values, not patient-fitted.
  `rho` is larger than the 24×40 grid's spacing (about 125 µm), which pulse2percept flags.
- SSIM reference blur `blur_sigma_dva = 1.0`.
- Anti-aliasing before sampling (without it, thin edges vanished on the denser grids).
- Scoring `edges` with a filled mask vs. a boundary-band mask.
- `highlight` uses the ground-truth mask, so it is an upper bound, not a realistic condition.

**Next**
- Photograph real doorways, curb edges and steps (crop to 9 : 5 ≈ 1.8 : 1 to match the
  implant footprint); draw a same-size binary mask for each.

## Acknowledgments

This project uses pulse2percept, an open-source (BSD 3-Clause) simulation framework for bionic
vision. The notebook `notebooks/00_gallery_examples.ipynb` adapts examples from the
pulse2percept gallery, credited inline.

> M. Beyeler, G. M. Boynton, I. Fine, A. Rokem (2017). pulse2percept: A Python-based
> simulation framework for bionic vision. *Proceedings of the 16th Python in Science
> Conference (SciPy)*, pp. 81–88. doi:[10.25080/shinma-7f4c6e7-00c](https://doi.org/10.25080/shinma-7f4c6e7-00c)

## Photo credits

The 60 photos in `data/scenes/` come from [Open Images V7](https://storage.googleapis.com/openimages/web/index.html)
and are licensed CC BY 2.0. Each photo's author, Flickr page and image ID are listed in
[`data/photo_credits.csv`](data/photo_credits.csv).
