# Data and feedback pools

## Tasks

We use the 120-task version of SpreadsheetBench Verified: 60 development, 30 validation and 30 test tasks. Tasks from the same source family never cross splits. Feedback comes only from development tasks. The validation split drives the gate, and the test split is scored only for the final comparison. `datasets/120/README.md` describes the manifests, exclusions and family files.

## Attempt records

`attempts/records.jsonl` holds one original attempt per development task: 60 records, 15 successes and 45 failures. The schema is in `skillshift/schema.py`. Each record has a nonempty `task_id`, `source_family`, `summary`, `feedback_source` and `env_version`, an `outcome` of `success` or `failure`, a `token_count`, and an `error_category` for failures. `trajectory_sha256` identifies the trajectory itself.

The `summary` is a fixed template built from the outcome, error category, task type, turn count, tool events, imported modules and a normalized evaluator reason. It leaves out identifiers, paths, cell references, quoted values and numbers, so attempts that behaved the same way get the same text. Each record also carries a 384-dimensional embedding of its summary (`docs/selectors.md`). `attempts/provenance.json` records the input hashes.

The raw trajectories that the records point to (`attempts/raw/`) are not in git. The update pipeline reads them when it builds feedback.

Check any records or pool file with:

```sh
python3 scripts/validate_attempts.py attempts/records.jsonl pools/grid/C0.jsonl pools/grid/C1_50.jsonl pools/grid/C3.jsonl
```

## How a pool is built

`scripts/build_pools.py` takes original development attempts and adds exact copies. No new model attempts are made. A pool keeps all N originals and adds K = N·r / (1 − r) copies, where r is the share of copies in the final pool. Copies keep the success to failure ratio of the originals, and the build fails rather than rounding when the counts are not whole numbers. Within each outcome, copies are taken round-robin in record ID order from the tasks the recipe names.

Every occurrence keeps the original fields and adds `pool_record_id`, `original_record_id` and `is_copy`. Loaders keep copies as separate rows. The builder writes one JSONL file per pool, `pool_stats.csv` (totals, copies, outcome counts, family counts, largest family share and HHI) and `manifest.json` with the recipe and SHA-256 hashes of the inputs. Records from non-development tasks, or with a family that disagrees with the task manifest, are rejected.

## The three pools

| Pool | Records | Successes | Failures | Copies | What repeats |
|---|---:|---:|---:|---:|---|
| C0 | 60 | 15 | 45 | 0 | Nothing |
| C1_50 | 120 | 30 | 90 | 60 | Four tasks, 15 copies each |
| C3 | 120 | 30 | 90 | 60 | 57 tasks, one or two copies each |

C1_50 tests repetition from a few sources. It copies one successful task (`524-31`) and three failed tasks (`54274`, `49667`, `49945`). They were picked by sorting SHA-256(`skillshift-c1-pilot-v1:` + task ID) within each outcome, so the choice is reproducible and uses no validation or test outcomes. Each of the four appears 16 times.

C3 tests the opposite case, the same kind of failure across many sources. It adds 45 failure copies across the 42 development tasks labelled `wrong_values`, one per task plus a second copy for the first three in record ID order, and one copy of each of the 15 successes. `wrong_values` is a coarse observed label, not evidence of a shared root cause.

Both pools end up with the same mix: 87 `wrong_values` occurrences, 3 execution errors and 30 successes. What differs is how the copies are spread, over 4 tasks in C1_50 and 57 in C3. The copied tasks are not the same either, so C1_50 against C3 is not a pure single-variable comparison.

## Rebuilding the pools

The grid recipe is `config/pools.grid.json`. The pilot used C0 and C1_50 built from `config/pools.pilot.json`. The output directory must be new:

```sh
python3 scripts/build_pools.py --input attempts/records.jsonl --config config/pools.grid.json \
  --task-manifest datasets/120/task_manifest.json --output-dir pools/grid_rebuilt
```

`pools/grid/validation.json` records each pool's composition and how many records each selector keeps. `pools/grid/SHA256SUMS.json` covers the inputs and outputs.
