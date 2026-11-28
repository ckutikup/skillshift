# Embedded feedback pools

The current handoff uses the 60 embedded originals from `artifacts/selectors/embedded.jsonl`, published by the selector-calibration PR. The canonical input is `attempts/records.jsonl`. Original outcomes, feedback, task IDs and trajectory hashes are preserved; embeddings and model metadata are included. Input history is recorded in `attempts/provenance.json`.

C0 contains 60 originals (15 successes, 45 failures). C1_50 retains its established selection and contains 120 records (30 successes, 90 failures). C3 now targets all 42 development tasks labelled `wrong_values`, rather than three execution-error tasks. It adds 45 failure copies in record-ID order: one per task and a second for the first three. It also adds one copy of each of the 15 successes. C3 contains 120 records, including 87 wrong_values occurrences, three original execution errors and 30 successes.

The category is a coarse observed label, not evidence of a common root cause. No new model attempts are created. Differences in copy distribution mean C1_50 versus C3 is not a single-variable causal comparison.

## Reproduce and run checks

```sh
python3 scripts/build_pools.py --input attempts/records.jsonl --config config/pools.grid.json --task-manifest datasets/120/task_manifest.json --output-dir pools/grid_rebuilt
python3 scripts/validate_attempts.py attempts/records.jsonl pools/grid/C0.jsonl pools/grid/C1_50.jsonl pools/grid/C3.jsonl
python3 scripts/run_grid.py --pool-dir pools/grid --records attempts/records.jsonl --config config/grid.runtime.yaml --check
```

Use `config/grid.json`: 3 pools, 5 selectors and 3 seeds = 45 runs. The duplicate `grid.c3.json` is removed. `config/grid.runtime.yaml` binds both semantic methods to Pradeep's checksum-verified 0.89 calibration; generic `config/config.yaml` remains uncalibrated for reusable fixtures. Always pass the runtime config for this experiment.

The supplied allowance is 4,000 cumulative calls, including calls already in the cost ledger, not 4,000 additional calls. Only the execution owner should start a run after checking credits, credentials, raw trajectories and workbook installation. Use a fresh results directory for these new input hashes. No model calls were made to rebuild the pools.

## Evidence and limitations

`pools/grid/validation.json` records composition and selector counts for the revised pools. `pools/grid/SHA256SUMS.json` covers current inputs and outputs. Files under `artifacts/selectors/` remain Pradeep's reproducible historical calibration snapshot: their C3 outputs describe the previous execution-error pool, not this revised pool. Current comparison tables are under `artifacts/pool_handoff/`.

Calibration labels are model-assisted observable-symptom judgments, not independently human-reviewed ground truth. Threshold 0.89 is exploratory (in-sample precision 0.28125, recall 0.97826, F1 0.43689). Source balancing and source_behavior can have identical weights with one original per family plus copies; do not claim a distinct weighting benefit from these data. Raw trajectories and source workbooks are separate execution dependencies; an offline grid check does not verify their availability.
