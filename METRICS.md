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
| `rho`, `axlambda` | 150 µm, 500 µm | all (model parameters) |

`band_width_dva="spacing"` (2 × each implant's electrode spacing) is available for comparison
but is not the declared setting.
