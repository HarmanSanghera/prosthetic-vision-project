# METRICS.md: which metrics answer the research question

**Declared 2026-11-27, before the full run.** At this point, metrics had been looked at for only
one real scene (outdoor_07, during pipeline development) plus the SYNTHETIC test scene. The
10-scene `results/CHECK_*` run is a pipeline check for crashes and misalignment, not a
basis for choosing metrics. Any change to this file after the full run must be dated and
explained here.

Every metric is computed for every implant × model × condition × feature. Only pixels over
the implant's electrode footprint are counted.

## Primary

- **`log_contrast`** = |log(mean inside the filled mask / mean outside it)|, same for all
  conditions.
  *Rationale:* a feature that is much darker than its surroundings (a dark car, a pole
  against the sky) stands out as much as one that is brighter, and the log scale treats a
  ratio of 0.5 and 2 the same, unlike the plain ratio.

## Secondary

- **`edge_band_log`** = |log(mean in a band around the mask's outline / mean everywhere
  else)|, band 1.0 dva wide for every implant.
  *Rationale:* edges (door frames, curb lips, step noses) are where navigation cues sit, and a
  fixed-width band scores them there without the band itself changing with implant
  resolution.
- **`ssim`**: structural similarity between the percept and the blurred original scene.
  *Rationale:* it asks how much of the whole scene's layout survives, not just one feature,
  which complements the feature-level contrast measures.

## Reported, not primary

- **`feature_contrast`** = mean inside / mean outside (plain ratio).
  *Rationale:* it was the metric in the original plan, so it is kept for continuity, but it
  is asymmetric (darker features score below 1 and look like failures).
- **`michelson`** = |inside − outside| / (inside + outside).
  *Rationale:* it is the standard bounded (0–1) contrast in vision science and is easy to
  compare with the literature, but it carries the same information as `log_contrast`.
- **`edge_band_contrast`**: the plain ratio behind `edge_band_log`, kept so the log can be
  checked.

## Conditions

- **`gray`** and **`edges`** are the preprocessing conditions being compared.
- **`highlight`** (scene × ground-truth mask) is an **idealized upper bound** ("what if a
  perfect detector found the feature"), not a competing condition. Everything outside the
  mask gets zero input, so its contrast is high largely by construction.

## Parameters these metrics depend on (PLACEHOLDER: confirm with mentor)

| Parameter | Value | Used by |
|---|---|---|
| `band_width_dva` | 1.0 dva (total width, half inside / half outside the outline) | `edge_band_*` |
| `blur_sigma_dva` | 1.0 dva | `ssim` |
| `rho`, `axlambda` | swept: `rho` 150, 300, 450 µm and `axlambda` 250, 750, 1500 µm. The grid brackets Beyeler et al. 2019's fitted `axlambda` range (500–1420 µm) and nearly brackets its `rho` range (144–437 µm); the lowest `rho` is 150 µm. See `src/sweep.py` and mentor answers below | all (model parameters) |

`band_width_dva="spacing"` (2 × each implant's electrode spacing) is available for comparison
but is not the declared setting.

## Open questions for mentor (added 2026-11-27)

All numbers below come from pipeline checks with placeholder parameters, not findings.

1. **SSIM ranks the 240-electrode implant above the 960-electrode one, depending on the
   reference blur.** outdoor_07, `gray` condition, SSIM at three reference blurs
   (`python -m src.check_ssim_blur`, `results/CHECK_ssim_blur_outdoor_07.csv`):

   | model | implant | blur 0.5° | blur 1° (default) | blur 2° |
   |---|---|---|---|---|
   | scoreboard | low (60) | 0.156 | 0.174 | 0.146 |
   | scoreboard | medium (240) | 0.896 | 0.923 | 0.725 |
   | scoreboard | high (960) | 0.917 | 0.827 | 0.619 |
   | axonmap | low (60) | 0.278 | 0.355 | 0.328 |
   | axonmap | medium (240) | 0.785 | 0.909 | 0.800 |
   | axonmap | high (960) | 0.774 | 0.840 | 0.727 |

   High beats medium only for scoreboard at 0.5°. The likely reason: SSIM rewards
   matching the reference's blur, so detail sharper than the reference counts as error.
   The best-matching blur is smaller for high than for medium (scoreboard 0.5° vs 0.75°,
   axonmap 0.75° vs 1.0°). That fits the data but is not proven. A flatter high-implant
   percept was checked and ruled out (similar std/mean). **Question:** is a fixed-blur SSIM
   a fair secondary metric across resolutions, and if so, which blur?
2. **Two masks cover more than half the implant footprint**: door_01 (51%) and
   staircase_04 (61%), flagged by `python -m src.check_all`. That leaves little "outside"
   area for the contrast ratios. **Question:** keep them, re-crop wider, or mask a
   smaller part (e.g. the door frame, or one step edge)?
3. **Model parameters** `rho = 150 µm`, `axlambda = 500 µm` are gallery values.
   `rho` is wider than the 960-electrode grid's spacing (125 µm), which pulse2percept warns
   about. **Question:** which values (or range) should the full run use?
4. **Edge band width** of 1.0 dva and **SSIM blur** of 1.0 dva: placeholders.
5. **Anti-aliasing** (blurring the image to the electrode spacing before sampling): without
   it, thin edges missed every electrode on the denser grids. **Question:** is this a fair
   model of the camera/processor?
6. **Obstacle category.** The research question names doorways, curbs and steps; the data
   also include obstacles (e.g. a chair, a stool, poles, a car, a trash can). **Question:** keep them
   as a third category, or as a separate analysis?

## Mentor answers (2026-12-24)

- **Q3, model parameters:** `rho` and `axlambda` become a main swept variable instead of
  fixed values. Range from Beyeler et al. 2019: `rho` 144–437 µm, `axlambda` 500–1420 µm.
- **Q6, feature categories:** focus on openings, curbs and crossings, stairs, and landmarks.
  Obstacles leave the main analysis because canes already handle them.
- **Q1, Q4, Q5, SSIM blur, band width, anti-aliasing:** Michael said SSIM blur (1.0 dva),
  edge band width (1.0 dva) and anti-aliasing stay as they are for now, to revisit after
  the `rho`/`axlambda` sweep.
- **Q2, mask size:** masks must cover less than half the implant footprint.
