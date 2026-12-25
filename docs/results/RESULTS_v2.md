# What survives? Run v2: 60 photos

**Status:** exploratory. The model parameters and methods are still under review with my
mentor, so these numbers are not final findings.

**Summary.** I simulated how 60 photos of doorways, curbs, stairs and landmarks would look
through a retinal implant and measured how much of each navigation feature's contrast is still there. Wider
phosphenes (larger rho) cost contrast for every group. Measured against the contrast each
photo started with, landmarks lose the most and curbs & crossings the least with plain gray
input, while edge-detected input mainly hurts curbs & crossings, which have little edge
contrast to begin with.

![Headline: share of contrast kept by group, gray vs edge input](../../results/run_v2/figures_v2/fig0_headline.png)

*How to read it: each dot is the median share of a photo's contrast that survives (1 = all
kept, dotted line); lines are 95% intervals. Curbs & crossings keep about all of it with gray
input (1.04) but under half with edge input (0.48, wide interval).*

## Key findings

- **Wider phosphenes lower contrast (solid).** Median contrast falls from 0.26 to 0.17 as rho
  grows from 150 to 450 µm (scoreboard model, 240 electrodes).
- **With gray input, landmarks keep the least and curbs & crossings the most (solid
  ordering).** That order holds in 36 of 36 sweep settings, although in most single
  settings the 95% intervals overlap.
- **With edge input, curbs & crossings look worst, but mostly because the edge image gives
  them little to start with (tendency).** Their input contrast is 0.12, against 0.34–0.46
  for the other groups; they keep 0.48 of it, with an interval of 0.29–1.15.
- **More electrodes help a little (tendency).** Going from 60 to 960 electrodes raises
  contrast for 68% of photos.

## Pipeline

```mermaid
flowchart LR
    A[Photo + mask] --> B[Gray]
    A --> C[Edges]
    A --> D[Highlight<br/>upper bound]
    B & C & D --> E[Implant<br/>60 / 240 / 960 electrodes]
    E --> F[Model<br/>scoreboard / axon map]
    F --> G[Simulated percept]
    G --> H[Contrast metrics]
    B & C --> I[Same metrics on<br/>the input image]
    H --> J[Survival =<br/>percept / input]
    I --> J
```

## Methods at a glance

| | |
|---|---|
| Photos | 60 from Open Images V7 (CC BY 2.0), one mask each, 0.7–42% of the frame |
| Groups | Openings, Curbs & crossings, Stairs, Landmarks (15 each) |
| Implants | 60, 240, 960 electrodes, same footprint |
| Models | Scoreboard; axon map |
| Conditions | Gray, Edges, Highlight (idealized upper bound, left out of comparisons) |
| rho / lambda | Main run 150 / 500 µm (placeholders); sweep rho 150, 300, 450 × lambda 250, 750, 1500 µm |
| Metrics | log contrast inside vs outside the mask; edge-band contrast; survival = percept ÷ input |

## Practice run vs Run v2

| | Practice run ([`practice-run-v1`](https://github.com/HarmanSanghera/prosthetic-vision-project/tree/practice-run-v1)) | Run v2 |
|---|---|---|
| Scenes | 10 practice photos, 15 masks | 60 Open Images photos, 60 masks |
| Groups | opening, edge, obstacle | openings, curbs & crossings, stairs, landmarks |
| Masks over half the footprint | 2 (door_01, staircase_04) | 0 |
| rho / lambda | 150 / 500 µm only | plus a 3 × 3 sweep |
| Median contrast, axon map, 240 el. (gray / edges; different scenes and groups, context only) | 0.27 / 0.32 | 0.24 / 0.21 |
| Photos with more contrast at 960 than 60 el. | 72% | 68% |
| Baseline and survival | no | yes |

## Figures

![Fig 4](../../results/run_v2/figures_v2/fig4_survival_by_group.png)

*Fig 4. Survival for every implant and both models; read across to see the implant effect.
In both gray panels, curbs & crossings are on top and landmarks at the bottom at every implant.*

![Fig 1](../../results/run_v2/figures_v2/fig1_log_contrast_by_group_implant.png)

*Fig 1. Contrast left in the percept, before comparing with the input. Curbs & crossings
sit lowest with edge input (0.06–0.12) in both models.*

![Fig 3](../../results/run_v2/figures_v2/fig3_group_ranking_across_sweep.png)

*Fig 3. Each dot is one of the 12 rho/lambda settings. Groups stay apart with edge input;
with gray input, openings and landmarks spread widely as rho changes.*

## What this means for someone with an implant

If these patterns hold up, the best way to process the camera image may depend on what the
person is looking for: edge enhancement kept stairs well but did little for curbs, while
landmarks lost the most contrast with plain gray input and wide phosphenes. This is a
simulation of image contrast only; it has not been tested with implant users.

## Limitations

- 15 photos per group; most group differences have overlapping intervals.
- Mask method is mixed up with group (all 15 curb masks were drawn by Claude).
- Survival can exceed 1 (28–29% of rows), and in edge input 36% of curb rows switch between
  darker and brighter than their surroundings.
- rho/lambda, edge-band width and anti-aliasing are placeholders.

## Next run

- Double the photos to 30 per group.
- Use rho/lambda settled with my mentor.
- Check masks: same method across groups and an independent review of each mask.

## Reproduce

```bash
python -m src.run && python -m src.sweep        # sweep takes about 1 hour
python -m src.baseline && python -m src.survival
python -m src.figures_v2 --data results --out results/figures_v2
```

All numbers come from the CSVs in [`results/run_v2/`](../../results/run_v2/).
