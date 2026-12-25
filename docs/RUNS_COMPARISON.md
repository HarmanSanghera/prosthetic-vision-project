# What survives? Comparing the practice run, run v2 and run v3

**Status:** exploratory. The model parameters and methods are still under review with my
mentor, so none of these numbers are final findings. The practice run was a pipeline check
and is shown for **context only, not findings**.

**Summary.** I've run the same question three times with more and better photos each time:
10 practice photos, then 60 Open Images photos (run v2), then 120 (run v3). One pattern held
every time it was tested: wider phosphenes cost contrast. Landmarks kept the smallest share of
their contrast with plain gray input in both real runs. The curb results did not hold up.
When the photo set doubled, the new curb photos started with almost three times as much
edge contrast, and "edge input hurts curbs most" stopped being true. The lesson for the next
run: with 15–30 photos per group, which photos are picked can move a result as much as what
the feature is.

![Fig 6: run v2 vs run v3](../results/run_v3/figures_v3/fig6_runs_compared.png)

*How to read it: (A) contrast left in the percept as phosphenes widen; the two runs fall
almost together. (B, C) Each group has two rows: upper = run v2 (hollow), lower = run v3
(filled). Landmarks stay lowest with gray input; the curb rows move most, and with edge input
curbs jump from 0.48 to 0.80.*

## What each run had

| | Practice run | Run v2 | Run v3 |
|---|---|---|---|
| Purpose | Pipeline check (crashes, alignment) | First real run | Doubled photo set, adds lighting/weather |
| Photos | 10 practice photos | 60 Open Images V7 (CC BY 2.0) | 120 Open Images V7 (CC BY 2.0), two batches of 60 |
| Groups | opening, edge, obstacle | openings, curbs & crossings, stairs, landmarks (15 each) | same four groups (30 each) |
| Masks | 15 masks; 2 over half the footprint (door_01 51%, staircase_04 61%) | 60 masks, 0.7–42% of the frame, none over half | 120 masks, 0.7–42% of the frame, none over half |
| Mask sources | not recorded in the results files | Claude-drawn 30, Open Images box 18, outline 10, outline + Claude 2 | Claude-drawn 53, Open Images box 40, outline 24, outline + Claude 3 |
| Curb masks | – | 15 of 15 drawn by Claude | 30 of 30 drawn by Claude |
| Implants / models / inputs | 60, 240, 960 el.; scoreboard, axon map; gray, edges, highlight | same | same |
| rho / lambda | 150 / 500 µm only | 150 / 500 µm, plus a 3 × 3 sweep (rho 150, 300, 450; lambda 250, 750, 1500) | same as v2 (placeholders) |
| Metrics | log, Michelson, edge-band contrast, SSIM | plus input baseline and survival | same as v2 |
| Lighting / weather tags | no | no | yes (plus batch) |
| Rows | 270 (15 masks × 18) | main 1,080, sweep 6,480 | main 2,160, sweep 12,960 |
| Run time | not recorded | sweep about 1 hour | about 2.5 hours for all steps |
| Code changes going in | pipeline, metrics, all-scene check, SSIM blur check | new groups, Open Images photos, rho/lambda sweep, mask fixes, baseline and survival | one-command pipeline that resumes after a stop, frozen-run guards, batch/lighting/weather columns, lighting/weather analysis (fig 5), comparison figure (fig 6) |
| Where the results are | tag `practice-run-v1`; [`results/practice_run_v1/`](../results/practice_run_v1/) | tag `run-v2-60photos`, branch `run-v2`; [`results/run_v2/`](../results/run_v2/), [RESULTS_v2.md](results/RESULTS_v2.md) | branch `run-v3` (tag `run-v3-120photos` not yet made); [`results/run_v3/`](../results/run_v3/), [RESULTS_v3.md](results/RESULTS_v3.md) |

What stayed the same between v2 and v3: implants, models, preprocessing, metrics, the rho/lambda
grid and every placeholder. For the 60 photos the two runs share, every main-run and sweep
row matches exactly, except curbs_crossings_16, which was re-cropped. So every difference
below comes from the 60 new photos, not from code changes.

## What changed and what held

All v2/v3 numbers use the same settings as RESULTS_v2.md / RESULTS_v3.md: rho from the
scoreboard model at 240 electrodes, group survival from the axon map model at 240 electrodes,
and "settings" meaning the 36 sweep settings (12 rho/lambda pairs × 3 implants). Intervals
are 95% bootstrap intervals.

| Finding | Practice (context only) | Run v2 (60 photos) | Run v3 (120 photos) | Status |
|---|---|---|---|---|
| Wider phosphenes lower contrast (rho 150 → 450 µm) | not swept | 0.26 → 0.17 | 0.26 → 0.19 | **Held** |
| Median contrast left, axon map, 240 el. (gray / edges) | 0.27 / 0.32 | 0.24 / 0.21 | 0.24 / 0.23 | **Held** (similar) |
| More electrodes help (photos with more contrast at 960 than at 60 el.) | 72% | 68% | 66% | **Held** |
| Gray input: landmarks keep the least | – | 0.61 [0.44–0.80]; lowest in 36 of 36 settings | 0.69 [0.58–0.81]; lowest in 27 of 36 | **Held**, but weaker |
| Gray input: curbs & crossings keep the most | – | 1.04 [0.79–1.56]; highest in 36 of 36 | 0.79 [0.58–1.08]; highest in 31 of 36, but stairs (0.86) top the headline setting | **Weaker** |
| Gray input: full group order the same in every setting | – | 36 of 36 | 23 of 36 | **Weaker** |
| Edge input: curbs & crossings keep the smallest share | – | 0.48 [0.29–1.15]; lowest in 27 of 36 | 0.80 [0.47–1.54]; lowest in 2 of 36 | **No longer holds** |
| Edge input: curbs start with little edge contrast | – | 0.12 vs 0.34–0.46 | 0.28 vs 0.30–0.42 (batch 1: 0.12, batch 2: 0.34) | **No longer holds** |
| Edge input: curbs have the least contrast left in the percept | – | lowest in 36 of 36 | lowest in 34 of 36 (0.16 vs 0.22–0.33) | **Held** |
| Survival above 1 (gray + edges rows) | – | 28% | 30% | **Held** (still a caveat) |
| Edge-input curb rows flipping darker ↔ brighter | – | 36% | 22% | **Weaker** |
| Night photos keep a larger share of gray contrast (1.06 vs 0.74 for day), only because they start with less (0.16 vs 0.31) | – | – | n = 11 night, 88 day | **New** |
| Lighting makes no clear difference with edge input; weather shows no clear pattern | – | – | all intervals overlap | **New** |

## What the comparisons mean

- **Held: anything that is about the simulation itself rather than the photo set.** The rho
  effect falls almost on the same line in both runs (Fig 6A) and in both photo batches
  (batch 1: 0.27 → 0.18, batch 2: 0.25 → 0.20), because wider phosphenes blur every image
  the same way. The electrode gain (68% → 66%) and overall contrast levels (0.24 gray in both
  runs) barely moved either. These are the findings I trust most. They still depend on the
  placeholder parameters.
- **Changed: anything that depends on how a group's photos look.** The curb photos in batch
  2 start with almost three times the edge contrast of batch 1 (0.34 vs 0.12). Survival is a
  ratio to that starting contrast, so v2's "edge input hurts curbs most" turned out to
  describe the first 15 curb photos, not curbs in general. With gray input the new curbs
  also kept less (batch 2: 0.66 vs batch 1: 1.04), which is why curbs lost the top spot in
  the headline setting.
- **Partly held: landmarks keep the least with gray input.** They were lowest in both runs
  (0.61, 0.69) and in 27 of 36 settings in v3, but no longer in every setting. Openings are
  lowest in the other 9. At the axon map's 9 rho/lambda pairs (fig 7) landmarks are lowest in
  8, and the gap widens as rho grows. It's a tendency worth testing, not a settled result.
- **What did not change is still a confound.** Every curb mask in both runs was drawn by
  Claude, and most landmark masks come from Open Images outlines. Some "curb" or "landmark"
  effects may come from how the masks were drawn rather than from the feature.
- **How much to trust each finding:** rho effect and electrode gain are fairly solid (held
  across runs and batches). Landmarks-lowest is a tendency (held, but weaker). Any curb
  ranking is unsettled (changed between batches). Lighting/weather results are descriptive
  only (small, unbalanced cells; new in v3).

## How to improve the next runs: run v4 checklist

Each item is tied to a weakness the comparison showed.

- [ ] **Settle rho/lambda with my mentor** before the run. *Weakness:* every headline
  survival and group number is at placeholder rho = 150 µm, lambda = 500 µm, and rho moves
  contrast more than any other setting (0.26 → 0.19). Fig 7 (run v3, axon map, 240 el.)
  shows how much the headline depends on that choice. With gray input, landmarks keep 0.45–0.72
  at rho 150 but 0.23–0.25 at rho 450, and openings 0.50–0.77 vs 0.24–0.28, while curbs stay
  at 0.76–1.04. The gray ranking holds in 6 of 9 rho/lambda pairs (landmarks lowest in 8 of 9),
  but the edge ranking takes six different orders in 9 pairs. Rho = 150 µm is the most
  favourable case for openings and landmarks, so the headline numbers are a best case for them.
- [ ] **One mask method for all groups**, or each method used across every group, plus an
  independent review of each mask. *Weakness:* curbs are 30/30 Claude-drawn and landmarks
  24/30 Open Images outlines, so mask method and group are mixed up.
- [ ] **Record each curb photo's subtype** (e.g. painted crossing vs plain curb edge) and
  check it before the run. *Weakness:* the two curb batches start with very different edge
  contrast (0.12 vs 0.34), and that alone flipped a v2 finding.
- [ ] **Balance lighting and weather across groups.** *Weakness:* 88 of 120 photos are
  daytime; 7 of 9 indoor photos are stairs; night has 1 landmark.
- [ ] **More photos where groups are small:** dusk (12), night (11), indoor (9), fog (9),
  rain (10). Aim for enough per lighting level *within* each group to compare like with like.
- [ ] **More photos per group overall, or a re-sampling check.** *Weakness:* group orderings
  changed when 15 photos per group became 30. Checking whether rankings stay the same on random
  halves of the photos would show how stable they are before writing them up.
- [ ] **Report survival together with the contrast left in the percept, or set a minimum
  input contrast.** *Weakness:* night survival (1.06) looked best while night percept
  contrast (0.15) was worst; 30% of rows have survival above 1.
- [ ] **Check frame and mask size.** *Weakness:* masks range from 0.7% to 42% of the frame,
  and 15 thin curb masks have no edge-band value with highlight input. A minimum mask size,
  or framing so features fill a similar share, would make groups more comparable.
- [ ] **Try a newer model as a check.** The installed pulse2percept 0.11.0 includes
  `BiphasicAxonMapModel` and `BiphasicScoreboardModel` (in `pulse2percept.models.retina`), not
  yet checked for this pipeline. *Weakness:* both current models are simple spatial models,
  so it's unknown whether the patterns depend on the model.
- [ ] **Decide the findings and how to judge them before the run** (as METRICS.md did for
  metrics), and record the run time. *Weakness:* the practice run time was never recorded,
  and v2's orderings were only judged after seeing them.

## What it could mean for the project

The research question asks how implant resolution, perceptual model and preprocessing
affect whether navigation features stay detectable. The three runs together *suggest* an
answer in layers, all exploratory and at placeholder settings:

- **Phosphene spread may matter most**, since its effect is the one that held in every
  comparison.
- **Resolution helps most photos but not all** (about two thirds gain from 60 to 960
  electrodes), so more electrodes alone may not rescue every scene.
- **Which preprocessing works best may depend more on the individual scene than on the
  feature type.** The edge-vs-gray story for curbs reversed with new photos. A per-scene
  measure (how much edge contrast a scene starts with) may predict better than the group
  label.
- **Landmarks and low-light scenes look like the hard cases**, but both need balanced,
  larger photo sets before saying so with confidence.

None of this has been tested with implant users; it is a simulation of image contrast only.

## Reproduce

```bash
python -m src.pipeline            # a full run with the current tag (now v4)
python -m src.figures_compare     # fig 6 from the committed v2 and v3 CSVs
                                  # (writes results/runs_compared/; the published copy
                                  #  in results/run_v3/ is frozen)
```

All numbers come from the committed CSVs in [`results/run_v2/`](../results/run_v2/),
[`results/run_v3/`](../results/run_v3/) and [`results/practice_run_v1/`](../results/practice_run_v1/),
and from [RESULTS_v2.md](results/RESULTS_v2.md) and [RESULTS_v3.md](results/RESULTS_v3.md).
