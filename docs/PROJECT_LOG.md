# Project log: earlier entries

Entries moved here from the front page (README.md) to keep it short; the text is
unchanged apart from the heading level.
Newer entries are in the README's Project log. Questions listed here as open were later
answered: see "Mentor answers (2026-12-24)" in [`METRICS.md`](../METRICS.md).

## 2026-11-27: Practice run

Tag [`practice-run-v1`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/practice-run-v1).
10 practice photos and 15 masks run through the pipeline as a check, not for findings.
Details in the entries below.

## 2026-11-27: Metrics declared, pipeline check on all 10 scenes

Primary and secondary metrics are declared in `METRICS.md` (before the full run). The edge band
is now a fixed 1.0 dva (placeholder). `python -m src.check_all` ran every scene through all
18 conditions as a pipeline check (`results/CHECK_*`, not committed, not findings): no
crashes or NaN values. Two masks cover more than half the footprint (door_01, staircase_04).
`python -m src.check_ssim_blur` tests how the SSIM reference blur changes the implant order.

## 2026-11-26: Default grid step changed from 0.5° to 0.1°

The old 0.5° step was coarser than the 24×40 grid's electrode spacing (~125 µm ≈ 0.46°), so it
couldn't resolve individual phosphenes on the densest implant. 0.1° gives about 5 grid points
per spacing for about 18 s of estimated model time on the full run (see benchmark below).
Synthetic figures and CSV regenerated at 0.1°.

## 2026-11-26: Model timing benchmark

Benchmark (`python -m src.benchmark`, 960-electrode implant, cold builds, Apple M5): estimated
model time for 15 scenes × 18 conditions is about 2 s at step 0.5°, 5.5 s at 0.25°, 18 s at
0.1° and 73 s at 0.05°, excluding image loading and metrics (`results/benchmark_timings.csv`).

## 2026-11-26: Setup and pipeline skeleton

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
