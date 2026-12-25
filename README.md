# What Survives? A Simulated Prosthetic Vision Project

**Status:** Active research project; run v2 published, run v3 (120 photos) in progress.

**Contents:** [Research question](#research-question) ·
[Where things stand](#where-things-stand) · [Key findings so far](#key-findings-so-far) ·
[Limitations](#limitations) · [Open questions](#open-questions) ·
[Future goals](#future-goals) · [Setup](#setup) · [Project log](#project-log) ·
[Acknowledgments](#acknowledgments) · [Photo credits](#photo-credits)

## Research question

How do **implant resolution**, **perceptual model** and **image preprocessing** affect whether
navigation-critical features (openings, curbs & crossings, stairs, landmarks) remain
detectable in simulated retinal-implant vision?

Simulations use [pulse2percept](https://github.com/pulse2percept/pulse2percept) (installed
version pinned in `requirements.txt`).

## Where things stand

| Run | Photos | What it added | Where | Status |
|---|---|---|---|---|
| Practice run | 10 practice photos, 15 masks | Pipeline, metrics and checks | Tag [`practice-run-v1`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/practice-run-v1) | Done; pipeline checks, not findings |
| Run v2 | 60 Open Images photos, 15 per group | Four feature groups, rho/lambda sweep, input baseline and survival | Branch [`run-v2`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/run-v2), release [`run-v2-60photos`](https://github.com/HarmanSanghera/prosthetic-vision-project/releases/tag/run-v2-60photos), [`RESULTS_v2.md`](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v2/RESULTS_v2.md) | Published |
| Run v3 | 120 photos, 30 per group | Lighting and weather tags for every photo; one command for the whole run | Branch [`run-v3`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/run-v3) | Results pending |

**Which branch has which code:** the newest code lives on `run-v3`. This `main` branch holds
the practice-run code (the code at the `practice-run-v1` tag; only this README has changed
since); runs v2 and v3 have not been merged into it.

## Key findings so far

*From run v2 (60 photos, placeholder settings). Exploratory; numbers are under review with my
mentor.*

![Share of each photo's contrast that survives, by group, with gray and edge input](https://raw.githubusercontent.com/HarmanSanghera/prosthetic-vision-project/run-v2/results/run_v2/figures_v2/fig0_headline.png)

*Median share of each photo's input contrast left in the percept (1 = all kept), axon map
model, 240 electrodes; lines are 95% intervals.*

- **Wider phosphenes cost contrast:** median contrast falls from 0.26 to 0.17 as rho grows
  from 150 to 450 µm (scoreboard model, 240 electrodes).
- **With gray input, landmarks keep the least and curbs & crossings the most:** that order
  holds in 36 of 36 sweep settings.
- **With edge input, curbs & crossings start with little to lose:** their input contrast is
  0.12, the lowest of the four groups.

Full results, methods and figures:
[`RESULTS_v2.md`](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v2/RESULTS_v2.md)
on the `run-v2` branch.

## Limitations

Current as of runs v2 and v3:

- **Placeholder settings.** rho and lambda are placeholders until settled; the models are not
  fitted to any patient.
- **Contrast stands in for detectability.** Nothing here has been tested with people.
- **Still photos, one frame size.** No motion, and every implant shares the Argus II
  footprint.
- **Mask method is mixed up with group.** All curb & crossing masks were drawn by Claude, so
  group differences may partly be mask differences.
- **`highlight` is an upper bound.** It uses the true mask, which a real device would not have.
- **Survival can exceed 1.** The percept can show more contrast than the input, so medians are
  reported, not means.
- **Scoreboard ignores lambda.** Only the axon map model uses it.
- **Photo sample.** Open Images photos lean toward daytime, and the lighting and weather tags
  in run v3 are judged by eye.

## Open questions

- Which rho and lambda to settle on.
- Whether a newer model, such as pulse2percept's `BiphasicAxonMapModel` (Granley et al.,
  2021), changes the ranking of groups, and which pulse settings to use with it.
- How small the frame can get before features vanish.
- Edge band width and SSIM reference blur.
- How to separate mask method from group.

## Future goals

- Analyze run v3 by lighting and weather.
- Settle rho and lambda.
- Test frame size and newer models.
- Read on what implantees need ("Aligning visual prosthetic development with implantee
  needs", 2024) and on last-mile navigation.
- Later: a VR study with sighted participants, then work with implant users.
- A written-up project.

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

To reproduce a run, check out its branch (for example `git checkout run-v2`) and follow that
branch's README.

## Project log

### 2026-12-24: Run v3 set up (120 photos)

Branch [`run-v3`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/run-v3).
60 more Open Images photos bring each group to 30. Every photo is tagged with its lighting and
weather, and those tags are carried into every results row. One command
(`python -m src.pipeline`) now runs the whole pipeline and can pick up after an interruption.
Results pending.

### 2026-12-24: Run v2 (60 photos)

Branch [`run-v2`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/run-v2),
release [`run-v2-60photos`](https://github.com/HarmanSanghera/prosthetic-vision-project/releases/tag/run-v2-60photos).
Feature groups changed to openings, curbs & crossings, stairs and landmarks (obstacles
dropped). 60 Open Images photos, 15 per group, with masks drawn by Claude or taken from Open
Images boxes and outlines. Added a rho/lambda sweep (3 × 3), an input-image baseline and
survival (percept ÷ input). Placeholder settings throughout; see
[`RESULTS_v2.md`](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v2/RESULTS_v2.md).

### 2026-11-27: Practice run

Tag [`practice-run-v1`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/practice-run-v1)
(the code on this branch). 10 practice photos and 15 masks run through the pipeline as a check,
not for findings. Details in the entries below.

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

The photos for run v2 and run v3 come from
[Open Images V7](https://storage.googleapis.com/openimages/web/index.html) and are licensed
CC BY 2.0. Each run's credits (author, Flickr page and image ID for every photo) are in
`data/photo_credits.csv` on that run's branch:
[`run-v2`](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v2/data/photo_credits.csv),
[`run-v3`](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v3/data/photo_credits.csv).
