# Development selector calibration and comparisons

The current 60 development attempts were embedded with the pinned MiniLM model. A 0.00–1.00 threshold grid in increments of 0.01 selected **0.89** for both semantic selectors, using the existing maximum pair-F1 objective (ties: precision, then higher threshold).

Labels are model-assisted judgments of observable symptoms: 46 equivalent, 148 different; 113 unclear pairs were excluded. They are not independently human-reviewed labels or proof of shared failure causes. The sample contains distinct-summary pairs within compatible partitions, not all occurrence pairs.

In-sample results: precision **0.28125**, recall **0.97826**, F1 **0.43689** (45 TP, 115 FP, 1 FN). This is weak calibration and should be treated as exploratory. It does not establish held-out task improvement.

| Pool | Input | Unfiltered kept | Exact kept | Semantic kept | Source balance kept / total weight | Family × behavior kept / total weight |
|---|---:|---:|---:|---:|---:|---:|
| C0 | 60 | 60 | 60 | 5 | 60 / 60 | 60 / 60 |
| C1_50 | 120 | 120 | 60 | 5 | 120 / 60 | 120 / 60 |
| C3 | 120 | 120 | 60 | 5 | 120 / 60 | 120 / 60 |

The two weighting methods produce identical occurrence weights because every source family has one original attempt plus copies. These inputs cannot demonstrate the proposed weighting method's distinct benefit. C3 is the published execution-error construction; no C3 redesign was made here.

## Handoff

`artifacts/selectors/` contains the 60 embedded originals, rebuilt pools and manifests, label judgments, calibration grid/artifact, per-record comparison CSVs, complete selector JSONs, checksums, a verification script and a runtime config with both threshold entries. Its README explains reproduction. The selector factory verifies the calibration checksum, manifest, model, threshold and dev membership; a copied numeric threshold alone does not carry those checks.

The no-call grid check reported no selector or pool problems (0 of 45 runs completed). This does not establish provider access, available budget, raw trajectories, extracted workbook availability or full update execution. Existing default config, original pools and previous results are unchanged.

## Validation

All 15 selector outputs and three comparison tables reproduce from the supplied inputs. Both tested Python environments discovered 151 tests: 142 passed and 9 skipped. No NVIDIA model calls were made. Team acceptance of the label definition, weak calibration, current C3 and weighting limitation remains separate from completing these local deliverables.
