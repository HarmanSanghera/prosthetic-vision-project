# Run v3 (120 photos)

**Status:** exploratory. Model parameters and methods are still under review with my mentor;
these numbers are not final findings.

**Summary.** I doubled the photo set to 120 Open Images photos (CC BY 2.0) of openings, curbs
& crossings, stairs and landmarks (30 each) and reran the same simulation, now also recording
each photo's lighting and weather. Wider phosphenes still cost contrast for every group, and
landmarks still keep the least with plain gray input. The v2 result that edge input hurts
curbs & crossings most did not hold: the new curb photos start with much more edge
contrast. Night photos only look like they keep more of their contrast, because they start
with very little.

![Headline: share of contrast kept by group](https://raw.githubusercontent.com/HarmanSanghera/prosthetic-vision-project/run-v3-120photos/results/run_v3/figures_v3/fig0_headline.png)

## Key findings

- **Wider phosphenes lower contrast (held from v2):** median contrast 0.26 → 0.19 as rho goes
  150 → 450 µm (scoreboard, 240 electrodes; v2: 0.26 → 0.17).
- **Gray input: landmarks keep the least (held, weaker):** 0.69 (95% interval 0.58–0.81),
  lowest in 27 of 36 rho/lambda settings (v2: 36 of 36).
- **Edge input: curbs & crossings no longer keep the smallest share (no longer holds):** they
  keep 0.80 (0.47–1.54; v2: 0.48). The new curb photos start with more edge contrast (0.34
  vs 0.12 for the first batch). Curbs still have the least edge contrast left in the
  percept (lowest in 34 of 36 settings).
- **More electrodes help a little (held):** 66% of cases gain contrast from 60 to 960
  electrodes (v2: 68%).
- **Survival at every rho and lambda (new, fig 7):** with gray input, landmarks and openings
  lose much more at wider spread (landmarks 0.45–0.72 at rho 150 vs 0.23–0.25 at rho 450;
  axon map, 240 el.), while curbs stay at 0.76–1.04. Landmarks are lowest in 8 of 9 rho/lambda
  pairs; with edge input the group order changes from pair to pair.
- **Lighting and weather (new):** night photos keep 1.06 of their gray contrast vs 0.74 for
  day, only because they start with less (0.16 vs 0.31). Weather shows no clear pattern.
  Small, unbalanced groups (88 of 120 photos are daytime).

![Run v2 vs run v3](https://raw.githubusercontent.com/HarmanSanghera/prosthetic-vision-project/run-v3-120photos/results/run_v3/figures_v3/fig6_runs_compared.png)

**What changed between runs, what held, and the run v4 checklist:**
[RUNS_COMPARISON.md](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v3-120photos/RUNS_COMPARISON.md)

**Full results, methods, limitations and open questions:**
[RESULTS_v3.md](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v3-120photos/RESULTS_v3.md)
