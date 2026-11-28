# Selector calibration and comparison artifacts

These are reproducible **exploratory, model-assisted** development results for tasks 17–18, not held-out task-success results. See [the results note](../../docs/SELECTOR_CALIBRATION_RESULTS.md) for interpretation and limitations.

## Contents

- `embedded.jsonl`: 60 original development attempts with 384-dimensional vectors. There are 60 independent source attempts, not 120 newly collected attempts.
- `pools/`: C0 has 60 records; C1_50 and C3 each have 120 records (60 originals plus 60 copies). Copies inherit the original embedding. The published C3 construction is unchanged.
- `pair_judgments.csv`: all 307 model-assisted judgments and reasons. `pairs.jsonl` contains 194 usable labels (46 positive, 148 negative); 113 unclear judgments are excluded, not converted into negatives.
- `calibration.json`, `threshold_scores.csv`: scores for thresholds 0.00–1.00, step 0.01. Both semantic methods use **0.89**; ties follow precision then higher threshold. In-sample precision **0.28125**, recall **0.97826**, F1 **0.43689**. This weak precision is a material limitation.
- `*_comparison.csv`: kept record IDs, weights, groups and provenance for all five methods on each pool. `comparison_summary.csv` is the compact count/weight table. `*_METHOD.json` files preserve full selector outputs.
- `config.yaml`: runnable override of the shared config. Its two semantic entries bind the numeric threshold to the artifact checksum, model and manifest using `skillshift.calibration:calibrated_selector`. Shared defaults are unchanged.
- `embedding.json`, `requirements-embeddings.txt`, `task_manifest.json`, `pool_config.json`: pinned input configuration. `SHA256SUMS.json` checks this artifact set; `verify_results.py` reproduces the calibration and selection outputs without model calls.

## Reproduce and inspect

Run from the repository root with the core requirements installed. Real embedding generation additionally uses `requirements-embeddings.txt`; verification can reuse the saved vectors.

```sh
python3 artifacts/selectors/verify_results.py
python3 scripts/run_grid.py --pool-dir artifacts/selectors/pools --records artifacts/selectors/embedded.jsonl --config artifacts/selectors/config.yaml --out results/grid --check
```

Both commands were verified without NVIDIA calls. The grid check returned no selector/pool errors, 0 completed of 45 configured runs and 303 historical ledger calls. It does not check that raw trajectories, workbooks, provider credentials or an approved call allowance are available. Do not treat it as authorization to run the grid.

To re-embed original attempts or rebuild pools, choose fresh output paths:

```sh
python3 -m skillshift embed --input attempts/records.jsonl --model sentence-transformers/all-MiniLM-L6-v2 --revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 --cache .model-cache --output attempts/embedded_reproduced.jsonl
python3 scripts/build_pools.py --input artifacts/selectors/embedded.jsonl --config artifacts/selectors/pool_config.json --task-manifest artifacts/selectors/task_manifest.json --output-dir pools/reproduced
```

Floating-point vectors can vary with hardware/library versions; selection reproduction here uses the checked-in vectors. Input source SHA256 is `8e5ef6e4c0a6e6a303c867a2264f3f31ef70778b603c4c7fa7a2037e47e09f00`; manifest/model/label hashes are recorded in the calibration. Old unembedded pool manifests must not be used with these embedded records.

## Experimental limits

Equivalent labels mean matching observable symptoms at value-type granularity, not verified shared root causes. Labels have not received independent human review. The pair set represents distinct summaries within compatible partitions, rather than all occurrence pairs; in-sample pair F1 does not measure complete-link grouping quality or task success.

Source balancing and family × behavior assign identical occurrence weights in every supplied pool because each family has only one original behavior plus copies. Thus these data cannot demonstrate a distinct weighting benefit. C3 concentrates three different execution-error mechanisms; it is not established as a set of semantically equivalent failures. Revisit these limits before interpreting paid experiments; any changed C3 requires regenerated comparisons and checksums.

## Verification

Full suites: 151 tests discovered, 142 passed and 9 skipped in both tested Python environments. All 15 full selector outputs and all three CSV comparisons reproduce. Skipped integration checks and provider execution remain unverified. No model-update runs or NVIDIA credits were used to generate these artifacts.
