# Run v2 (60 photos)

**Status:** exploratory. Model parameters and methods are still under review with my mentor;
these numbers are not final findings.

**Summary.** I simulated how 60 photos of doorways, curbs, stairs and landmarks (Open Images,
CC BY 2.0) would look through a retinal implant, for three implant sizes and two models, and
measured how much of each feature's contrast survives compared with the original photo.
Wider phosphenes cost contrast for every group. With plain gray input landmarks lose the most
and curbs & crossings the least; edge-detected input mainly hurts curbs & crossings, which
have little edge contrast to begin with.

![Headline: share of contrast kept by group](https://raw.githubusercontent.com/HarmanSanghera/prosthetic-vision-project/run-v2-60photos/results/run_v2/figures_v2/fig0_headline.png)

## Key findings

- **Wider phosphenes lower contrast (solid):** median contrast 0.26 → 0.17 as rho goes
  150 → 450 µm (scoreboard, 240 electrodes).
- **Gray input: landmarks keep the least, curbs & crossings the most (solid ordering):** the
  same order in 36 of 36 rho/lambda settings, though single-setting intervals overlap.
- **Edge input: curbs & crossings look worst, mostly because their input is weak
  (tendency):** input contrast 0.12 vs 0.34–0.46 for the other groups; they keep 0.48 of it
  (95% interval 0.29–1.15).
- **More electrodes help a little (tendency):** 68% of photos gain contrast from 60 to 960
  electrodes.

![Survival by group and implant](https://raw.githubusercontent.com/HarmanSanghera/prosthetic-vision-project/run-v2-60photos/results/run_v2/figures_v2/fig4_survival_by_group.png)

**Full results, methods, limitations and the comparison with the practice run:**
[RESULTS_v2.md](https://github.com/HarmanSanghera/prosthetic-vision-project/blob/run-v2-60photos/RESULTS_v2.md)
