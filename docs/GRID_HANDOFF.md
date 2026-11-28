# Current grid handoff

## Merge order and current inputs

Merge selector-calibration PR #9 first, then the embedded-pool handoff PR. This branch includes PR #9's calibration implementation and artifacts. Until both changes reach main, use the complete `embedded-pool-handoff` branch rather than copying individual files.

Use these files together:

- Input: `attempts/records.jsonl` (60 embedded originals).
- Pools: `pools/grid/C0.jsonl`, `C1_50.jsonl`, `C3.jsonl`.
- Evidence: `pools/grid/manifest.json`, `pool_stats.csv`, `validation.json`, `SHA256SUMS.json`.
- Pool recipe: `config/pools.grid.json`.
- Experiment combinations: `config/grid.json` (45 runs).
- Runtime settings: `config/grid.runtime.yaml` (both semantic thresholds bound to the 0.89 calibration).
- Revised selector comparisons: `artifacts/pool_handoff/`.

Do not use the earlier ZIP, unembedded pools, or `artifacts/selectors/pools/` for this grid. The selector-artifact directory is retained as reproducible evidence for Pradeep's original calibration and earlier C3 design. Do not use default `config/config.yaml` for this run: it intentionally keeps generic semantic settings unset.

C3 now spreads 45 failure copies across 42 wrong_values tasks (one each, three get a second copy), plus one copy of each success. Counts remain C0=60 and C1_50=C3=120, with a 1:3 success/failure ratio.

## Before execution

On the execution machine, retain the original `attempts/raw/` trajectories at the relative paths recorded in the input. Ensure source workbooks are installed at the dataset location in the runtime config, SkillOpt and runtime dependencies are installed, and NVIDIA credentials/credits are available. Credentials must not be committed. The supplied allowance is 4,000 cumulative calls, including earlier usage; preserve the existing cost ledger rather than resetting it.

Run the no-call checks from the repository root:

```sh
python3 scripts/validate_attempts.py attempts/records.jsonl pools/grid/C0.jsonl pools/grid/C1_50.jsonl pools/grid/C3.jsonl
python3 scripts/run_grid.py --pool-dir pools/grid --records attempts/records.jsonl --config config/grid.runtime.yaml --spec config/grid.json --out results/grid_embedded_wrong_values --check
```

The offline check validates pools, selectors and saved-run compatibility; it does not prove credentials, credits, trajectory files or workbooks are available. Start this revised experiment in a fresh output directory. Reuse that same directory only to resume this exact configuration and input version.

After the execution prerequisites are confirmed, the runner command is:

```sh
python3 scripts/run_grid.py --pool-dir pools/grid --records attempts/records.jsonl --config config/grid.runtime.yaml --spec config/grid.json --out results/grid_embedded_wrong_values --call-limit 4000
```

The runner orders combinations by seed. A 4,000-call ceiling is not a guarantee that all 45 combinations will finish, nor confirmation of provider credits. No model calls have been made as part of this handoff.

## Interpretation

Both 0.89 thresholds are exploratory, based on model-assisted labels rather than independent human review. Semantic deduplication retains five representatives on each current pool. Source balancing and source_behavior assign identical occurrence weights on these data. Do not present calibration F1 or successful offline checks as improved task success or a demonstrated advantage of the proposed weighting method. Keep run results separate from selector-composition CSVs.
