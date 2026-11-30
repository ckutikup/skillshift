"""Compare selectors on the test split, with bootstrap intervals over tasks and seeds.

Each bootstrap sample redraws the 30 test tasks and, for every pool and selector,
the three seeds, all with replacement. Every task is its own source family in the
120-task set, so redrawing tasks also redraws families.

Example:
  python3 scripts/grid_stats.py
"""
import argparse
import csv
import random
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POOLS = ("C0", "C1_50", "C3")
SELECTORS = ("unfiltered", "exact_dedup", "semantic_dedup", "source_balanced", "source_behavior")
SEEDS = (0, 1, 2)


def run_id(pool, selector, seed):
    return f"{pool}__{selector}__seed{seed}"


def load(report_dir):
    solved = defaultdict(dict)
    parent = {}
    with open(report_dir / "test_per_task.csv", newline="") as f:
        for row in csv.DictReader(f):
            solved[row["run_id"]][row["task_id"]] = int(row["child_solved"])
            parent[row["task_id"]] = int(row["parent_solved"])
    with open(report_dir / "grid_runs.csv", newline="") as f:
        tokens = {row["run_id"]: int(row["feedback_tokens"]) for row in csv.DictReader(f)}
    expected = {run_id(p, s, k) for p in POOLS for s in SELECTORS for k in SEEDS}
    if set(solved) != expected or any(len(tasks) != 30 for tasks in solved.values()):
        raise ValueError("test_per_task.csv must hold all 45 runs with 30 test tasks each")
    return solved, parent, tokens


def mean_score(solved, pool, selector, seeds, tasks):
    return statistics.mean(sum(solved[run_id(pool, selector, k)][t] for t in tasks) for k in seeds)


def interval(values):
    values = sorted(values)
    return values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report-dir", type=Path, default=ROOT / "results" / "grid_openrouter" / "report")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "analysis")
    parser.add_argument("--samples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    solved, parent, tokens = load(args.report_dir)
    tasks = sorted(parent)
    start = sum(parent.values())
    groups = [(p, s) for p in POOLS for s in SELECTORS]

    # Bootstrap the difference from unfiltered in each pool, and its average over pools.
    rng = random.Random(args.seed)
    diffs = defaultdict(list)
    for _ in range(args.samples):
        sample = [rng.choice(tasks) for _ in tasks]
        means = {g: mean_score(solved, *g, [rng.choice(SEEDS) for _ in SEEDS], sample) for g in groups}
        for selector in SELECTORS[1:]:
            per_pool = [means[(p, selector)] - means[(p, "unfiltered")] for p in POOLS]
            for pool, d in zip(POOLS, per_pool):
                diffs[(pool, selector)].append(d)
            diffs[("all", selector)].append(statistics.mean(per_pool))

    rows = []
    for pool in POOLS + ("all",):
        pools = POOLS if pool == "all" else (pool,)
        for selector in SELECTORS:
            ids = [run_id(p, selector, k) for p in pools for k in SEEDS]
            scores = [sum(solved[i].values()) for i in ids]
            row = {
                "pool": pool,
                "selector": selector,
                "runs": len(ids),
                "mean_test": round(statistics.mean(scores), 2),
                "sd_test": round(statistics.stdev(scores), 2),
                "diff_vs_unfiltered": "",
                "ci_low": "",
                "ci_high": "",
                "mean_gain": round(statistics.mean(scores) - start, 2),
                "mean_feedback_tokens": round(statistics.mean(tokens[i] for i in ids)),
                "gain_per_1k_tokens": round(statistics.mean(
                    (s - start) / tokens[i] * 1000 for s, i in zip(scores, ids)), 3),
            }
            if selector != "unfiltered":
                base = statistics.mean(sum(solved[run_id(p, "unfiltered", k)].values()) for p in pools for k in SEEDS)
                low, high = interval(diffs[(pool, selector)])
                row.update(diff_vs_unfiltered=round(statistics.mean(scores) - base, 2),
                           ci_low=round(low, 2), ci_high=round(high, 2))
            rows.append(row)

    # On C0 and C3, unfiltered and source_balanced sampled the same feedback in every seed.
    pairs = []
    for pool in ("C0", "C3"):
        for k in SEEDS:
            a, b = run_id(pool, "unfiltered", k), run_id(pool, "source_balanced", k)
            if tokens[a] != tokens[b]:
                raise ValueError(f"{a} and {b} used different feedback")
            score_a, score_b = sum(solved[a].values()), sum(solved[b].values())
            pairs.append({"pool": pool, "seed": k, "unfiltered_test": score_a,
                          "source_balanced_test": score_b, "gap": abs(score_a - score_b)})

    args.out.mkdir(parents=True, exist_ok=True)
    for name, table in (("selector_comparison.csv", rows), ("identical_feedback.csv", pairs)):
        with open(args.out / name, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(table)

    print(f"starting skill: {start}/30 on test")
    for r in rows:
        if r["diff_vs_unfiltered"] != "":
            print(f"{r['pool']:<6} {r['selector']:<16} {r['diff_vs_unfiltered']:+.2f} "
                  f"[{r['ci_low']:+.2f}, {r['ci_high']:+.2f}]")
    print("identical feedback gaps:", [p["gap"] for p in pairs])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
