# Feedback selectors

A selector takes the records in a feedback pool and decides which ones to keep and how much each one counts. It's the only part of an update run that changes between methods. After selection, the update pipeline samples records by weight into a fixed 24,000-token feedback budget, using seeded Efraimidis-Spirakis keys (`skillshift/sampling.py`). Records with weight 0 are never sampled.

## Methods

| Method | Rule |
|---|---|
| `unfiltered` | Keep every occurrence with weight 1 |
| `exact_dedup` | Group occurrences with the same `trajectory_sha256`, outcome, error category, feedback source and environment. Keep one per group, preferring an original over a copy |
| `semantic_dedup` | Group occurrences whose summary embeddings all have cosine similarity at or above the threshold (greedy complete-link, within the same outcome, error category, feedback source and environment). Keep the medoid of each group |
| `source_balanced` | Keep every occurrence. Weight 1 / (occurrences from that source family), so each family totals 1 |
| `source_behavior` | Keep every occurrence. Group by semantic behavior as in `semantic_dedup`, then weight 1 / (occurrences of that family in that group), so each family and behavior pair totals 1 |

Successes and failures always sit in separate groups. Semantic grouping sorts by partition, summary and occurrence ID and joins the first compatible group, so it is deterministic but depends on summary wording. It follows the idea of SemDeDup without reproducing it exactly.

## Interface

`get_selector(method, threshold)` in `skillshift.selectors` returns a selector. `Selector.select(records)` returns a `Selection` with the method, input count, kept items and metadata. Each item carries the record, its weight, a group ID, the member occurrence IDs and the source families in the group. Inputs are copied, never changed. Before selecting, `validate_dev(records, manifest)` from `skillshift.io` checks that every record is a development task and that families match the manifest.

The grid configs load the two semantic methods through `skillshift.calibration:calibrated_selector`, which checks the calibration file's checksum, embedding model, task manifest and threshold before selecting.

## Embeddings

Summaries are embedded locally with `sentence-transformers/all-MiniLM-L6-v2` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` (384 dimensions, normalized, inputs truncated at 256 word pieces). Originals are embedded before pooling, and copies inherit the original's vector. To recompute them (needs `requirements-embeddings.txt`):

```sh
python3 -m skillshift embed --input attempts/records.jsonl --model sentence-transformers/all-MiniLM-L6-v2 \
  --revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 --cache .model-cache --output attempts/embedded.jsonl
```

## Threshold calibration

Both semantic methods share one threshold, chosen on development data only. We judged 307 pairs of distinct summaries from compatible partitions as equivalent or different. Equivalent means the same observable symptom at value-type granularity, not a shared root cause. The labels were made with model assistance and were not independently reviewed by a person. 113 unclear pairs were dropped, leaving 194 usable labels (46 equivalent, 148 different).

We scored thresholds from 0.00 to 1.00 in steps of 0.01 and kept the one with the highest pair F1, breaking ties by precision and then by the higher threshold. That gave 0.89, with in-sample precision 0.281, recall 0.978 and F1 0.437 (45 true positives, 115 false positives, 1 false negative).

```sh
python3 -m skillshift tune --input artifacts/selectors/embedded.jsonl --pairs artifacts/selectors/pairs.jsonl \
  --task-manifest datasets/120/task_manifest.json --candidates $(seq -f %.2f 0 0.01 1) --output calibration.json
```

## Selector output on the grid pools

| Pool | Records | Unfiltered | Exact dedup | Semantic dedup | Source balanced (kept / total weight) | Source behavior (kept / total weight) |
|---|---:|---:|---:|---:|---:|---:|
| C0 | 60 | 60 | 60 | 5 | 60 / 60 | 60 / 60 |
| C1_50 | 120 | 120 | 60 | 5 | 120 / 60 | 120 / 60 |
| C3 | 120 | 120 | 60 | 5 | 120 / 60 | 120 / 60 |

## Limitations

The calibration is weak. Precision is low, so at 0.89 semantic dedup merges most records and keeps only 5 per pool. The F1 is in-sample on pair labels and says nothing about task success.

In the 120-task set every development task is its own source family, so source balancing works as per-task balancing. Each family also has a single original behavior plus copies, which gives `source_balanced` and `source_behavior` identical weights on all three pools. These pools can't show a separate benefit of weighting by behavior. That needs a pool where one family has attempts with different failure behaviors.

## Artifacts

`artifacts/selectors/` holds the embedded records, every pair judgment (`pair_judgments.csv`), the usable labels (`pairs.jsonl`), the calibration and its full threshold table, each method's output and a per-pool comparison. `verify_results.py` reruns the calibration and all selections from these files and checks them against the stored outputs and `SHA256SUMS.json`, without any model calls:

```sh
python3 artifacts/selectors/verify_results.py
```

The C3 pool inside `artifacts/selectors/pools/` is the execution-error version used while calibrating. Selector comparisons for the C3 pool used in the grid are in `artifacts/pool_handoff/`.
