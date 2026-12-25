# Decisions log: run v3 follow-up (overnight, 2026-12-25)

*Note (added later on 2026-12-25): the pages named below were moved on `main` — RESULTS_v2/v3
to `docs/results/`, RELEASE_NOTES_v2/v3 to `docs/releases/`, RUNS_COMPARISON.md to `docs/`.
The names below are as they were when each decision was made.*

Decisions made while working without check-ins. Each one lists the options, what I picked
and why, judged against the research question (which settings keep navigation features
detectable) and the conventions in METRICS.md, RESULTS_v2.md and RESULTS_v3.md.

**Stops / unresolved errors:** none.

## Task 1: Fig 4 clipped curb intervals

**D1. How to stop clipping.**
Options: (a) extend the y axis to fit every interval; (b) keep the old axis and mark clipped
ends; (c) both: extend up to a cap, then mark anything above it.
Picked (c). In run v3 the largest upper end is 1.54 (axon map, edges, 240 el., curbs), so the
axis now goes to 1.6 and nothing is clipped. Hiding the interval would hide that the curb
results are the least certain, which matters to the "which features stay detectable" question.
The cap (3.0) stops one extreme photo set in a future run from squashing the whole figure;
any end above it is clipped with an arrow and its value printed, and the footer says so.
Tested in `tests/test_survival.py`.

**D2. Regenerate fig 4 only.** Options: rerun `src.survival.main` (rewrites all SURVIVAL_*
CSVs) or call `survival.figure` on the existing `SURVIVAL_summary_v3.csv`. Picked the second:
the numbers stay byte-identical; only the picture changes. The copy in
`results/run_v3/figures_v3/` was updated.

**D3. Run v2's fig 4 has the same clipping (largest end 1.69)** but `results/run_v2/` is frozen,
so it is left as published.

**D4.** Removed the "Fig 4 intervals run past the top" line from RESULTS_v3.md limitations,
since it is fixed.

## Task 2: lighting/weather as pipeline step 6

**D5. Where the step's outputs are defined.** Options: hard-code the CSV name in
`src/lighting_weather.py` (as before) or add it to `output_paths` in `src/outputs.py`. Picked
`output_paths` (key `lighting_weather`), so the frozen-run check, the pipeline's skip rule
and future tags all see it in one place, like every other output.

**D6. Step outputs = table + fig 5.** The step counts as done only if both exist; if either is
missing it reruns. It runs after `figures` (step 5) because it only needs SURVIVAL_RUN, and
appending keeps steps 1-5 numbered as before. Same skip-if-done, run-everything-after and
`--force` rules as the other steps (no special cases).

**D7. Checked on the real v3 results:** `python -m src.pipeline` skipped all 6 steps and left
every v3 CSV and figure byte-identical (md5 before/after).

**D8.** README and RESULTS_v3.md "Reproduce" now say one command does everything, instead of
listing `python -m src.lighting_weather` separately.

## Task 6 (figure part, done before task 3): fig 6

**D9. Order.** Options: (a) make fig 6 before task 3 freezes `results/run_v3/`; (b) freeze first
and write fig 6 somewhere else (e.g. `results/figures_compare/`); (c) add an exception to the
freeze rule for fig 6. Picked (a), the order the brief suggested: the figure belongs next to the
other run-v3 figures, and (c) would weaken the freeze. The rest of task 6 (the
RUNS_COMPARISON.md page) is committed later, after task 3.

**D10. What fig 6 shows.** Options: re-plot every v2/v3 figure side by side, or one compact
figure of the numbers the findings rest on. Picked the compact one: (A) median contrast vs rho
(scoreboard, 240 el., gray + edges pooled; the "wider phosphenes" finding), (B, C) each group's
survival with gray and edge input (axon map, 240 el.; the same setting as fig 0, which the
group findings quote). Runs are told apart by fill and line style (v2 hollow/dashed, v3
filled/solid), not only colour; group colours and markers match figs 0-4.

**D11. Source of fig 6's numbers.** Only the committed CSVs in `results/run_v2/` (read only)
and `results/run_v3/`. All plotted values match RESULTS_v2.md and RESULTS_v3.md (e.g. curbs,
edge input: 0.48 in v2, 0.80 in v3). Script `src/figures_compare.py`, tests
`tests/test_figures_compare.py` (including that it refuses to write into run_v2).

## Task 3: freeze run v3, next tag v4

**D12. How far the freeze reaches.** Options: (a) protect only `results/run_v3/`; (b) do
exactly what run v2 has: the folder, any file named `*_v3`, and any project folder named
`*_v3`. Picked (b), as the brief said "the same way run_v2 is". This also freezes the working
copies `results/*_v3.csv` and `results/figures_v3/` (untracked), so a later run can never
quietly overwrite the files run v3 was published from.

**D13. Tag v4.** `RUN_TAG = "v4"`; with no flags, `python -m src.pipeline` now writes
`results/*_v4.csv` and `results/figures_v4/`. Asking the pipeline for tag v2 or v3 stops in
setup before any step runs (tested).

**D14. Fig 6's script after the freeze.** Its default output moved to
`results/runs_compared/fig6_runs_compared.png` (a folder name that is not `*_v3`, so allowed);
the published copy in `results/run_v3/figures_v3/` is frozen. Tested both.

**D15. Docstrings** that said "currently v3" now say v4, and the frozen-run lists in
`src/run.py`, `src/pipeline.py` and `src/figures_v2.py` include run v3. `src/figures_v2.py`
shows how to remake the v3 figures elsewhere (`--tag v3 --data results/run_v3 --out ...`).

**D16. Tests updated** for the new tag (`tests/test_outputs.py`, `tests/test_sweep.py`), plus new
tests: run_v3 folder/files/folders refused, every v4 output allowed and every v3 output
refused, pipeline refuses tags v2 and v3 before running, default config is v4.

## Task 4: tests and run v2 integrity check

**D17. What "unchanged" is measured against.** Options: the commit that first saved run v2
(90bf689), the `run-v2` branch, or the state before tonight's work (0578196). Checked all three:
- vs `run-v2` branch: `results/run_v2/` identical.
- vs 0578196: `results/run_v2/`, `RESULTS_v2.md`, `RELEASE_NOTES_v2.md` and
  `results/practice_run_v1/` identical; all 11 run v2 files have the same git blob hashes, and
  the files on disk match them.
- vs 90bf689: differs only by the earlier commit cc95809 (before tonight), which added
  `fig0_headline.png` and polished RESULTS_v2.md. Nothing tonight touched them.

pytest: 343 passed (3 warnings, all pre-existing library warnings).
Task 4 changes no code, so its commit only records this check.

## Task 5: "What these results could mean" in RESULTS_v3.md

**D18. Placement.** Options: replace the existing "What this means for someone with an
implant" section, or add a new section. Added a new section right after the lighting/weather
results and kept the implant-user section, which answers a different question (practical use
rather than what the data suggest).

**D19. Wording.** Every point says "seems / may / could / probably", opens with the placeholder
caveat, and pairs each claim with the numbers behind it from RESULTS_v2.md / RESULTS_v3.md.
The only number not already in RESULTS_v3.md (62–69% per model and input for the electrode
gain) comes from `results/run_v3/RUN_v3.csv` (axon map edges 62%, axon map gray 64%,
scoreboard edges 67%, scoreboard gray 69%).

## Task 6: RUNS_COMPARISON.md

**D20. Practice run numbers.** Options: leave the practice run out of the findings table, or
show its numbers marked "context only". Picked the second, using only the two numbers
RESULTS_v2.md already gives (median contrast 0.27 / 0.32; 72% electrode gain) plus counts
from `results/practice_run_v1/` (270 rows, 15 masks, 2 masks over half the footprint). Its
groups (opening / edge / obstacle) differ from later runs, so no group findings are compared.

**D21. Values not recorded anywhere** are written as "not recorded" rather than estimated:
practice-run time and practice mask sources. Run v2's time is the "about 1 hour" sweep from
RESULTS_v2.md; run v3's is the "about 2.5 hours" in RESULTS_v3.md.

**D22. Status labels.** "Held" = same direction and similar size; "Weaker" = same direction
but fewer settings or a group changed place in the headline setting; "No longer holds" =
reversed or gone; "New" = first measured in v3. "Gray input: landmarks keep the least" is
"Held, but weaker" (lowest in both headline settings, but 27/36 instead of 36/36 settings).

**D23. Newer model in the v4 checklist.** Before naming one, I checked the installed
pulse2percept (0.11.0): `BiphasicAxonMapModel` and `BiphasicScoreboardModel` exist in
`pulse2percept.models.retina`. Listed only as a candidate to check; no code uses them.

**D24. "Frame size"** in the checklist is tied to the 0.7–42% mask range and the 15 thin curb
masks with no highlight edge-band value; the suggestion is a minimum mask size or similar
framing, not a change to existing data.

**D25. Links.** README Runs section (top line) and RESULTS_v3.md (just above "What changed from
v2") both link RUNS_COMPARISON.md.

## Task 7: docs/beyeler_v3_prep.md

**D26. Kept local.** Added `docs/beyeler_v3_prep.md` to `.gitignore` (confirmed with
`git check-ignore`); only the `.gitignore` change is committed.

**D27. Which 3 figures.** Options considered: fig 0 (v3 headline), fig 2 (rho effect),
fig 4 (all implants), fig 5 (lighting/weather), fig 6 (v2 vs v3). Picked fig 6 (it holds the
rho effect *and* the curb reversal, the two points most worth discussing), fig 0 (the
current headline), and fig 5 (it leads into the survival-as-a-ratio and sample-size
questions). Fig 2 is left out because fig 6A shows the same rho trend for both runs.

**D28. Questions** focus on decisions only the mentor can make (parameters, the main measure,
mask method, sample size, model choice), not on things I can check myself.

## Task 8: RELEASE_NOTES_v3.md

**D29. Links.** Like the v2 notes, images and pages link to the tag
(`run-v3-120photos`) on GitHub rather than to a branch, so the release keeps showing these
files even if the branch moves on. They will only work once the tag is pushed (not done).

**D30. Content.** Same layout as RELEASE_NOTES_v2.md (status, summary, headline figure, key
findings, one more figure, links). The findings are labelled held / weaker / no longer holds /
new, matching RUNS_COMPARISON.md, and fig 6 replaces fig 4 as the second figure because the
release's main news is what changed from v2. Not published.

## Task 9: final check

Full pytest after the last commit: **343 passed** (3 warnings, all from libraries and present
before tonight). `data/`, `results/run_v2/`, `results/practice_run_v1/`, RESULTS_v2.md and
RELEASE_NOTES_v2.md have no changes since 0578196. Nothing pushed, tagged or released.

**D31. Not pushed, despite the standing "push each step" habit**, because tonight's brief said
not to push, tag or release.

## Part 1 (follow-up): survival at every rho and lambda (fig 7)

**D32. Data source.** Only `results/run_v3/SURVIVAL_SWEEP_v3.csv` (frozen, read only); no
simulation rerun. Bootstrap = `src.survival.bootstrap_median` (5000 resamples, seed 0), the
same as every other interval in run v3.

**D33. Output folder.** `results/run_v3_by_rho/` with `survival_by_rho.csv` and
`fig7_survival_by_rho.png`. No change to `src/outputs.py` was needed: the folder name does not
end in `_v3` and is not inside `results/run_v3/`. Tested that the new folder is allowed and that
`results/run_v3/`, its figures folder, the source CSV and a `*_v3` file name inside the new
folder are all refused. Checksums of `results/run_v3/` were identical before and after.

**D34. Table scope.** Every group × input × model × implant × rho × lambda (288 rows), so other
settings can be read without rerunning; the figure and the written answers use the requested
setting (axon map, 240 el.). `n_photos` counts photos; `n_values` counts finite survival values
(the same here, 30). `median_log_contrast` is the contrast left in the percept.

**D35. Comparison with the headline.** The headline uses lambda = 500 µm, which is not on the
sweep grid (250, 750, 1500), so the comparison is with the rho = 150 rows at the neighbouring
lambdas and with `SURVIVAL_summary_v3.csv` (the main run), stated as such.

**D36. "Rank" = median survival, highest first, per input × rho × lambda** (`rankings()` in the
script). Ties did not occur at two decimals in the cases quoted.

**D37. Figure layout.** 3 rows (lambda) × 2 columns (gray, edges), shared y axis grown to the
largest interval end (1.8), groups offset slightly along rho so intervals don't overlap.
Footer gives the placeholder setting and that lambda = 500 is off-grid. Group colours and
markers match figs 0-6.

**D38. Where it is written up.** RESULTS_v3.md (new section before "What these results could
mean"), RUNS_COMPARISON.md (placeholder checklist item and the landmarks paragraph),
RELEASE_NOTES_v3.md (one bullet), beyeler prep (summary, Q1, fig 7 replaces fig 5 in the
top 3; fig 5 kept as a spare), because fig 7 shows most directly why the rho question to
the mentor matters.
