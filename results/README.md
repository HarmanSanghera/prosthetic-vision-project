# results/

Data and figures from each run. Write-ups are in [`../docs/`](../docs/).

| Folder or file | What it is |
|---|---|
| [`run_v3/`](run_v3/) | Run v3 (120 photos): tables and figures 0-6. Frozen: never written to again |
| [`run_v3_by_rho/`](run_v3_by_rho/) | Survival at every rho/lambda from run v3's sweep (fig 7) |
| [`run_v2/`](run_v2/) | Run v2 (60 photos): tables and figures 0-4. Frozen |
| [`practice_run_v1/`](practice_run_v1/) | Practice-run pipeline checks (not findings). Frozen |
| `SYNTHETIC_*`, `benchmark_timings.csv` | Written by `notebooks/01_explore.ipynb` and `src/benchmark.py`; made with a synthetic test scene or as a timing check, not findings |

The pipeline (`python -m src.pipeline`) writes the current run's working files here
(`*_v4.csv`, `figures_v4/`); those are ignored by git and copied into `run_v4/` once checked.
