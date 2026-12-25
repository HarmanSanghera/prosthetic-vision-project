# What Survives? A Simulated Prosthetic Vision Project

## Research question

How do **implant resolution**, **perceptual model** and **image preprocessing** affect whether
navigation-critical features (doorways, curb edges, steps) remain detectable in simulated
retinal-implant vision?

Simulations use [pulse2percept](https://github.com/pulse2percept/pulse2percept) (installed
version pinned in `requirements.txt`).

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

## Folder layout

```
data/
  scenes/     input images: 120 Open Images photos, 30 per group (openings, stairs,
              curbs/crossings, landmarks), in two batches of 60
  masks/      binary masks marking the feature in each scene (same filename as the scene)
  reference_conditions/  gray/edges/highlight versions shipped with the photos, for checking
              only (the pipeline makes its own)
  photo_credits.csv      author, license and source page for every photo, plus batch,
                         lighting, weather and how its mask was made
  practice_v1/           scenes, masks and categories from the practice run
  excluded/              masks and scenes removed from the analysis (kept, not deleted)
notebooks/    exploration and analysis notebooks
src/          reusable pipeline code (simulation + metrics)
tests/        pytest checks for src/
results/      generated figures and tables
```

Any file whose name contains `SYNTHETIC` / `synthetic` was generated in code for testing and is
**not** real data.

## Runs

How the runs compare, what held and what changed, and the run v4 checklist:
[`RUNS_COMPARISON.md`](RUNS_COMPARISON.md).

- **Run v3 (120 photos):** results and summary in [`RESULTS_v3.md`](RESULTS_v3.md), data in
  [`results/run_v3/`](results/run_v3/), on the `run-v3` branch. Adds lighting and weather
  (fig 5). To rerun: `python -m src.pipeline` (run, sweep, baseline, survival, figures 0–4,
  lighting/weather and fig 5; finished steps are skipped, so rerunning after an
  interruption picks up where it stopped; `--force` redoes everything). Run v3 is now
  frozen like run v2.
- **Next run (v4):** `python -m src.pipeline` now writes `results/*_v4.csv` and
  `results/figures_v4/`. Frozen earlier runs (`results/run_v2/`, `results/run_v3/`,
  `results/practice_run_v1/`, any `*_v2` or `*_v3` file or folder) are never written to.
- **Run v2 (60 photos):** results and summary in [`RESULTS_v2.md`](RESULTS_v2.md), data in
  [`results/run_v2/`](results/run_v2/), on the `run-v2` branch.
- **Practice run:** the code and 10 practice scenes are tagged `practice-run-v1`; its
  pipeline-check results are in [`results/practice_run_v1/`](results/practice_run_v1/).

## Project log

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

The 120 photos in `data/scenes/` come from [Open Images V7](https://storage.googleapis.com/openimages/web/index.html)
and are licensed CC BY 2.0. Each photo's author, Flickr page and image ID are listed in
[`data/photo_credits.csv`](data/photo_credits.csv).
