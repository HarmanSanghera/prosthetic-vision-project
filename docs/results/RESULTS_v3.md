# What survives? Run v3: 120 photos

**Status:** exploratory. The model parameters and methods are still under review with my
mentor, so these numbers are not final findings.

**Summary.** I doubled the photo set to 120 (30 per group) and reran the same simulation.
Wider phosphenes still cost contrast, and landmarks still keep the smallest share of their
contrast with plain gray input. Two v2 patterns got weaker or disappeared once the new photos
were added: with gray input, curbs & crossings no longer clearly keep the most; and with edge
input, curbs & crossings are no longer the group that loses the largest share, because the
new curb photos start with much more edge contrast than the first 15. Curbs still end up
with the least edge contrast in the percept. Run v3 also records lighting and weather. Night
photos seem to keep more of their contrast, but only because they start with very little.

![Headline: share of contrast kept by group, gray vs edge input](../../results/run_v3/figures_v3/fig0_headline.png)

*How to read it: each dot is the median share of a photo's contrast that survives (1 = all
kept, dotted line); lines are 95% intervals. With gray input, landmarks keep the least (0.69)
and stairs the most (0.86). With edge input the four groups are close (0.78–0.87), and curbs
& crossings have a very wide interval (0.47–1.54).*

For a side-by-side comparison with the practice run and run v2, a
"held / weaker / no longer holds / new" table for each finding and the run v4 checklist, see
[RUNS_COMPARISON.md](../RUNS_COMPARISON.md) (fig 6).

## What changed from v2

- **60 new photos (batch 2), 15 per group**, from Open Images V7 (CC BY 2.0). Run v3 has 120
  photos: 30 openings, 30 curbs & crossings, 30 stairs, 30 landmarks.
- **curbs_crossings_16 was re-cropped**, so its numbers differ from v2.
- **Lighting and weather recorded for every photo** (in `data/photo_credits.csv` and on
  every results row), along with the batch.
- **Code and settings are unchanged otherwise:** same implants, models, conditions, metrics,
  rho/lambda sweep and placeholders. Check: for the 60 batch-1 photos, every v3 row in the
  main run and the sweep matches v2 exactly, except curbs_crossings_16.
- **One command runs everything** (`python -m src.pipeline`), including the new
  lighting/weather breakdown (`src/lighting_weather.py`, fig 5) as step 6.

## Key findings: do the v2 findings still hold?

| v2 finding | Run v2 (60 photos) | Run v3 (120 photos) | Still holds? |
|---|---|---|---|
| Wider phosphenes lower contrast (scoreboard, 240 el., rho 150 → 450 µm) | 0.26 → 0.17 | 0.26 → 0.19 | **Yes** |
| Gray input: curbs & crossings keep the most, landmarks the least (36 sweep settings) | both in 36 of 36 | curbs most in 31, landmarks least in 27, both in 23 | **Partly** |
| Edge input: curbs & crossings keep the smallest share (36 sweep settings) | 27 of 36 | 2 of 36 | **No** |
| Edge input: curbs & crossings have the least contrast left in the percept (36 settings) | 36 of 36 | 34 of 36 | **Yes** |
| More electrodes help a little (photos with more contrast at 960 than at 60 el.) | 68% | 66% (315 of 480) | **Yes** |

- **Wider phosphenes lower contrast (solid).** Median contrast falls from 0.26 to 0.19 as
  rho grows from 150 to 450 µm (scoreboard model, 240 electrodes, gray and edge input pooled).
  It falls in both batches: batch 1 from 0.27 to 0.18, batch 2 from 0.25 to 0.20.
- **With gray input, landmarks still keep the least (fairly solid); "curbs keep the most"
  is weaker (tendency).** Landmarks have the lowest survival in 27 of 36 sweep settings,
  and openings in the other 9. Curbs & crossings are highest in 31 of 36, stairs in the
  other 5. In the headline setting (axon map, 240 electrodes), stairs come first (0.86,
  interval 0.78–1.01), then curbs & crossings (0.79, 0.58–1.08), openings (0.76, 0.63–0.84)
  and landmarks (0.69, 0.58–0.81). The new curb photos keep less than the old ones (batch 2:
  0.66, interval 0.27–1.04; batch 1: 1.04, 0.79–1.56).
- **With edge input, the v2 result that "curbs & crossings look worst" was mostly about
  their weak starting contrast, and the new photos do not share it.** Median edge-input
  contrast for curbs is 0.12 in batch 1 but 0.34 in batch 2 (0.28 overall; other groups
  0.30–0.42). With all 30 photos, curbs keep 0.80 of their edge contrast (0.47–1.54), about
  the same as the other groups (0.78–0.87). They have the lowest survival in only 2 of 36
  settings, and the highest in 26. They still have the least contrast left in the percept
  (0.16 vs 0.22–0.33, axon map, 240 electrodes; lowest in 34 of 36 settings).
- **More electrodes help a little (tendency).** 66% of photo × model × input combinations
  have more contrast at 960 than at 60 electrodes (68% in v2).

## New: lighting and weather

![Fig 5](../../results/run_v3/figures_v3/fig5_survival_by_lighting_weather.png)

*Fig 5. Share of contrast kept by lighting (top) and weather (bottom), axon map, 240
electrodes. n = number of photos; hollow dots have fewer than 10.*

Survival of log contrast, axon map, 240 electrodes, median [95% interval], with how many
photos of each group are in each cell:

| Lighting | Gray input | Edge input | Photos | Openings / Curbs / Stairs / Landmarks |
|---|---|---|---|---|
| Day | 0.74 [0.68–0.80] | 0.84 [0.77–0.89] | 88 | 27 / 20 / 18 / 23 |
| Dusk | 0.77 [0.39–1.08] | 0.78 [0.26–1.43] | 12 | 1 / 5 / 2 / 4 |
| Night | 1.06 [0.61–1.26] | 0.88 [0.45–1.32] | 11 | 2 / 5 / 3 / 1 |
| Indoor | 0.89 [0.80–1.03] | 0.84 [0.56–0.92] | 9 | 0 / 0 / 7 / 2 |

| Weather | Gray input | Edge input | Photos | Openings / Curbs / Stairs / Landmarks |
|---|---|---|---|---|
| Sunny | 0.68 [0.44–0.83] | 0.80 [0.57–1.16] | 25 | 7 / 8 / 5 / 5 |
| Clear | 0.78 [0.59–0.94] | 0.79 [0.45–0.94] | 25 | 11 / 8 / 2 / 4 |
| Overcast | 0.85 [0.61–1.56] | 0.83 [0.46–1.13] | 14 | 2 / 6 / 4 / 2 |
| Fog | 0.83 [0.45–1.56] | 0.79 [0.55–1.03] | 9 | 1 / 1 / 2 / 5 |
| Rain | 0.78 [0.36–1.04] | 0.88 [0.58–1.97] | 10 | 0 / 5 / 1 / 4 |
| Snow | 0.76 [0.68–0.89] | 0.90 [0.74–1.06] | 28 | 9 / 2 / 9 / 8 |
| Indoor | 0.89 [0.80–1.03] | 0.84 [0.56–0.92] | 9 | 0 / 0 / 7 / 2 |

- **88 of the 120 photos are daytime.** Dusk (12), night (11) and indoor (9) are small
  groups, and so are fog (9), rain (10) and indoor (9). Lighting is also mixed up with feature
  group: 7 of the 9 indoor photos are stairs, and night has only 1 landmark.
- **Night photos keep the largest share of their gray contrast (1.06 vs 0.74 for day;
  tendency, small n).** The scoreboard model shows the same (1.16 vs 0.80). This does **not**
  mean features are easier to see at night: night photos start with about half the input
  contrast of day photos (0.16 vs 0.31, gray), and they also have less contrast left in the
  percept (0.15 vs 0.22). The high ratio comes from a small denominator.
- **With edge input, lighting makes no clear difference** (0.78–0.88; all intervals
  overlap).
- **Weather shows no clear pattern.** All intervals overlap. Sunny photos have the lowest
  gray survival (0.68), but the interval (0.44–0.83) overlaps most other weather types.

Full table (both models, all implants): [`results/run_v3/SURVIVAL_by_lighting_weather_v3.csv`](../../results/run_v3/SURVIVAL_by_lighting_weather_v3.csv).

## Survival at each rho and lambda

The headline numbers use one placeholder setting (rho = 150 µm, lambda = 500 µm). The sweep
already holds survival at 3 rho × 3 lambda values, so fig 7 shows it for every pair. No
simulation was rerun.

![Fig 7](../../results/run_v3_by_rho/fig7_survival_by_rho.png)

*Fig 7. Survival vs rho, one line per group; gray input left, edge input right; one row per
lambda. Axon map, 240 electrodes, 30 photos per point. A photo's input contrast does not
depend on rho, so within a group survival moves exactly with the contrast left in the
percept.*

Median survival, axon map, 240 electrodes, at rho 150 → 300 → 450 µm (range over the three
lambda values in brackets):

| Group | Gray input | Edge input |
|---|---|---|
| Openings | 0.50–0.77 → 0.44–0.54 → 0.24–0.28 | 0.67–0.83 → 0.69–0.75 → 0.72–0.76 |
| Curbs & crossings | 0.76–0.87 → 0.87–1.04 → 0.80–0.85 | 0.77–1.20 → 0.73–0.98 → 0.78–0.79 |
| Stairs | 0.84–0.85 → 0.71–0.79 → 0.61–0.62 | 0.83–0.88 → 0.80–0.82 → 0.72–0.77 |
| Landmarks | 0.45–0.72 → 0.38–0.47 → 0.23–0.25 | 0.69–0.80 → 0.68–0.75 → 0.67–0.68 |

- **With gray input, survival depends strongly on rho for openings and landmarks** (e.g.
  landmarks 0.63 → 0.23 at lambda 750, interval at rho 450: 0.12–0.40), less for stairs
  (0.85 → 0.61), and **not for curbs & crossings** (0.76–1.04 throughout). Percept contrast
  tells the same story: landmarks drop from 0.17–0.23 to 0.06–0.09, while curbs stay at
  0.19–0.25.
- **With edge input, rho matters much less** (every group's median stays between 0.67 and
  1.20, and most move by less than 0.15).
- **Gray-input ranking across the 9 rho/lambda pairs:** landmarks are lowest in 8 of 9
  (openings in the other), and curbs & crossings are highest in 7 of 9. Stairs are highest only at
  rho 150 with lambda 250 or 750. The full order is the same in 6 of 9 pairs. The headline
  setting gives stairs > curbs > openings > landmarks (0.86, 0.79, 0.76, 0.69), matching
  rho 150 at lambda 250 and 750. At rho 300 and 450, curbs move to the top and the gap to
  landmarks grows (0.80–0.85 vs 0.23–0.25 at rho 450).
- **Edge-input ranking has no stable order:** six different orders in 9 pairs. Curbs are
  highest in 6 and stairs in 3, and landmarks are lowest in 6. This fits the headline
  setting, where the four groups are close (0.78–0.87). Curbs still have the least edge
  contrast left in the percept in all 9 pairs (0.12–0.17).
- **What this changes:** the headline rho = 150 µm is the most favourable rho for openings
  and landmarks. At wider spread, landmarks keep about a quarter of their gray contrast, not
  0.69. Which group "keeps the most" with gray input depends on rho.

Table (all models, implants and settings):
[`results/run_v3_by_rho/survival_by_rho.csv`](../../results/run_v3_by_rho/survival_by_rho.csv);
script `src/survival_by_rho.py`.

## What these results could mean

These are exploratory results from a contrast-only simulation with placeholder settings
(rho = 150 µm and lambda = 500 µm in the main run; PLACEHOLDER: confirm with mentor). They
suggest where to look next. They do not show what an implant user would see.

- **Wider phosphene spread seems to cost contrast consistently.** Contrast fell as rho grew
  in both runs (0.26 → 0.17 in v2, 0.26 → 0.19 in v3) and in both photo batches. This is the
  most stable pattern so far. If it holds with fitted parameters, phosphene spread may matter
  as much as electrode count for keeping features detectable.
- **Group rankings moved when the photos doubled, so photo choice may matter about as much as
  feature type.** The full gray-input ordering held in 36 of 36 settings in v2 but 23 of 36 in
  v3. With edge input, curbs went from keeping the smallest share (0.48) to an ordinary
  share (0.80). That change came from the new curb photos, which start with more edge
  contrast (0.34 vs 0.12). With 15–30 photos per group, a group's result may say as much
  about which photos were picked as about the feature itself.
- **More electrodes probably help most photos, but not all.** 66% of photo × model × input
  combinations had more contrast at 960 than at 60 electrodes (62–69% depending on model and
  input). That leaves about a third with no gain. Resolution alone may not be enough for every
  scene.
- **Landmarks may be the features most at risk with plain gray input.** They kept the
  smallest share in both runs (0.61 in v2, 0.69 in v3, axon map, 240 electrodes) and were
  lowest in 27 of 36 sweep settings in v3. This could make them a good target for
  preprocessing beyond plain gray.
- **Night "survival" looks high only because night photos start with little contrast.**
  Night photos kept 1.06 of their gray contrast against 0.74 for day, but they start with
  about half the input contrast (0.16 vs 0.31) and end with less in the percept (0.15 vs
  0.22). Low-light scenes may be the hardest case, and survival on its own can hide that, so
  it should be read together with the contrast left in the percept.

## Methods at a glance

| | |
|---|---|
| Photos | 120 from Open Images V7 (CC BY 2.0), two batches of 60, one mask each, 0.7–42% of the frame |
| Groups | Openings, Curbs & crossings, Stairs, Landmarks (30 each, 15 per batch) |
| Lighting / weather | day 88, dusk 12, night 11, indoor 9 / snow 28, sunny 25, clear 25, overcast 14, rain 10, fog 9, indoor 9 |
| Implants | 60, 240, 960 electrodes, same footprint |
| Models | Scoreboard; axon map |
| Conditions | Gray, Edges, Highlight (idealized upper bound, left out of comparisons) |
| rho / lambda | Main run 150 / 500 µm (placeholders); sweep rho 150, 300, 450 × lambda 250, 750, 1500 µm |
| Metrics | log contrast inside vs outside the mask; edge-band contrast; survival = percept ÷ input |
| Rows | main run 2,160 (120 × 18); sweep 12,960 (120 × 108); baseline 360 (120 × 3) |

## Run v2 vs Run v3

| | Run v2 | Run v3 |
|---|---|---|
| Photos | 60 (15 per group) | 120 (30 per group) |
| Lighting / weather recorded | no | yes |
| Median contrast, axon map, 240 el. (gray / edges) | 0.24 / 0.21 | 0.24 / 0.23 |
| Photos with more contrast at 960 than 60 el. | 68% | 66% |
| Rows with survival > 1 (gray + edges, main run) | 28% | 30% |
| Edge-input curb rows that flip darker ↔ brighter | 36% | 22% |
| Curb masks drawn by Claude | 15 of 15 | 30 of 30 |

## Figures

![Fig 4](../../results/run_v3/figures_v3/fig4_survival_by_group.png)

*Fig 4. Survival for every implant and both models. With gray input, landmarks are lowest or
near-lowest at 240 and 960 electrodes; at 60 electrodes, openings and landmarks are both low.
With edge input, the groups overlap more than in v2.*

![Fig 1](../../results/run_v3/figures_v3/fig1_log_contrast_by_group_implant.png)

*Fig 1. Contrast left in the percept, before comparing with the input. With edge input,
curbs & crossings still sit lowest.*

![Fig 2](../../results/run_v3/figures_v3/fig2_rho_lambda_effect.png)

*Fig 2. Effect of rho and lambda (medium implant, gray + edges pooled).*

![Fig 3](../../results/run_v3/figures_v3/fig3_group_ranking_across_sweep.png)

*Fig 3. Each dot is one of the 12 rho/lambda settings (medium implant).*

## What this means for someone with an implant

If these patterns hold up, wider phosphenes are bad for every kind of feature, and
landmarks lose the most with plain gray input. The v2 suggestion that edge enhancement does
little for curbs was driven by the first 15 curb photos. With 30 photos, curbs keep about
as much of their edge contrast as other features, but still end up the faintest feature in
the percept. Low-light scenes start with little contrast and also end with little. This is a
simulation of image contrast only; it has not been tested with implant users.

## Limitations

- **Group results depend on which photos are in the set.** The two curb batches differ a lot
  (edge input contrast 0.12 vs 0.34), so 30 photos per group is still not enough to settle
  the curb results.
- **Mask method is still mixed up with group.** All 30 curb masks were drawn by Claude; 24 of
  30 landmark masks come from Open Images outlines.
- **Lighting and weather are not balanced.** 88 of 120 photos are daytime, several cells
  have 9–12 photos, and lighting is mixed up with group (7 of 9 indoor photos are stairs).
  The lighting and weather comparisons are descriptive, not controlled.
- **Survival is a ratio**, so photos with little input contrast (e.g. night) can show large
  survival. 30% of gray/edge rows have survival above 1, and 22% of edge-input curb rows switch
  between darker and brighter than their surroundings.
- **rho/lambda, edge-band width and anti-aliasing are placeholders**
  (PLACEHOLDER: confirm with mentor).

## Open questions

- Why do the batch-2 curb photos have so much more edge contrast than batch 1? Is it a
  difference in the photos themselves (e.g. painted crossings vs plain curbs), or in how the
  masks were drawn?
- Should survival be reported only for photos above a minimum input contrast, so
  low-contrast scenes (night) don't inflate the ratio?
- Is a balanced subset by lighting (or more dusk/night/indoor photos) worth collecting
  before drawing any lighting conclusions?
- Which rho/lambda values should replace the placeholders?
- Should `results/run_v3/` be frozen in `src/outputs.py` the way run v2 is, once these results
  are accepted?

## Reproduce

```bash
python -m src.pipeline    # run, sweep, baseline, survival, figures 0-4, lighting/weather + fig 5 (~2.5 h)
```

All numbers come from the CSVs in [`results/run_v3/`](../../results/run_v3/).
