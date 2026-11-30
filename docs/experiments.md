# Experiments

## Model and endpoint

GLM-5.3-Flash (`z-ai/glm-5.3-flash`) is both the target agent and SkillOpt's optimizer, with reasoning effort set to low. It is called through an OpenAI-compatible endpoint. Development attempts and the pilot used NVIDIA's hosted endpoint (`config/config.yaml`). The grid uses the same model through OpenRouter (`config/grid.openrouter.yaml`), because the free NVIDIA tier rate-limited long runs. That config differs from `config/grid.runtime.yaml` only in the endpoint, the key variable, OpenRouter's `:nitro` routing suffix and 8 parallel workers instead of 2.

Each model request times out after 180 seconds (`model.request_timeout_s` overrides it).

## Collecting development attempts

```sh
python3 scripts/collect_dev_attempts.py --check
python3 scripts/collect_dev_attempts.py --call-limit 75
```

The target attempts each of the 60 development tasks once with the starting skill, in chunks of `executor.workers`. Evaluated attempts go to `attempts/raw/dev_original/results.jsonl` and re-running skips them, so no completed call is repeated. If a model call still fails after SkillOpt's retries, the task is left out and collection stops instead of recording a fake failure. Other infrastructure failures, such as a harness timeout, go to `infra_failures.jsonl` and are retried. Collection is complete when the evaluated task IDs match the 60 development IDs exactly once.

```sh
python3 scripts/prepare_records.py
python3 scripts/validate_attempts.py attempts/records.jsonl
```

This builds `attempts/records.jsonl` with the behavior summaries (`docs/data_and_pools.md`) and writes it only if it is schema-valid, covers exactly the 60 development tasks and can be read by the selectors.

## One update run

`skillshift/update.py` runs one combination of pool, selector and seed:

1. The selector keeps and weights records from the pool (`docs/selectors.md`).
2. Weighted sampling fills the 24,000-token feedback budget.
3. SkillOpt reflects on the sampled trajectories in minibatches of 8, merges the proposed patches and ranks them, applying at most 4 edits to the starting skill.
4. The child skill is scored on the 30 validation tasks. The gate accepts it if it solves at least 1 more task than the parent.
5. If the child is accepted, the parent and child are both scored on the 30 test tasks. These scores go to a separate `sealed/` folder and are not read until the whole grid is complete.

A task counts as solved only if every test case matches the reference workbook. Parent scores are cached and shared across runs. If SkillOpt skips an optimizer call that failed after its retries, the run fails instead of building an edit from incomplete feedback.

## Pilot

Six validation-only runs (C0 and C1_50, each with `unfiltered`, `exact_dedup` and `source_balanced`, seed 0) checked the pipeline before the grid:

```sh
python3 scripts/run_pilot.py --pool-dir pools/pilot --check
python3 scripts/run_pilot.py --pool-dir pools/pilot --call-limit 350
python3 scripts/pilot_report.py
```

The results table, cost summary and usage chart are in `results/pilot/report/`.

## Grid

`config/grid.json` lists 3 pools, 5 selectors and 3 seeds, which gives 45 runs, ordered by seed.

```sh
GRID_ARGS=(--pool-dir pools/grid --records attempts/records.jsonl --config config/grid.openrouter.yaml \
  --spec config/grid.json --out results/grid_openrouter --cost-csv results/cost_openrouter.csv)
python3 scripts/run_grid.py "${GRID_ARGS[@]}" --check
python3 scripts/run_grid.py "${GRID_ARGS[@]}" --call-limit 4000 --retry-partial
python3 scripts/run_grid.py "${GRID_ARGS[@]}" --export
```

`--check` makes no model calls. It checks the pools against the records, loads every selector, and checks every saved run: the pool hash and config hash it was made with, its per-task validation results against the gate counts, and its sealed test file. Any problem blocks running and exporting.

The runner skips completed runs, so re-running the same command resumes. A run left without `run.json` is reported as partial, and `--retry-partial` moves it aside and runs it again. The runner stops at the first failed run, and before any run whose estimated calls would pass `--call-limit`. Only one runner should use an output directory at a time.

`--export` writes `report/grid_runs.csv` and `report/val_per_task.csv` under the output directory. `report/test_per_task.csv` is written only when all 45 runs are complete and valid. A run that the gate rejects, or that produced no edit, keeps the parent skill, so its test score is the parent's.

## Cost ledger

Every collection chunk and update run adds one row to the ledger (`results/cost.csv` for collection and the pilot, `results/cost_openrouter.csv` for the grid), including failed and interrupted attempts. Rows are keyed by `event_id`, so nothing is counted twice. Provider usage comes from SkillOpt's token tracker, which records only calls that returned a response.
