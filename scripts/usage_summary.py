"""Total API calls and tokens by phase: attempt collection, pilot and grid.

Example:
  python3 scripts/usage_summary.py
"""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("api_calls", "input_tokens", "output_tokens", "total_tokens")


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def summarize(phase, rows):
    out = {"phase": phase, "events": len(rows),
           "failed_or_partial": sum(r["status"] != "completed" for r in rows)}
    for field in FIELDS:
        out[field] = sum(int(r[field] or 0) for r in rows)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path, default=ROOT / "results" / "cost.csv",
                        help="collection and pilot ledger")
    parser.add_argument("--grid-ledger", type=Path, default=ROOT / "results" / "cost_openrouter.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "analysis" / "usage_summary.csv")
    args = parser.parse_args(argv)

    ledger = read_rows(args.ledger)
    grid = read_rows(args.grid_ledger)
    rows = [
        summarize("collection", [r for r in ledger if r["phase"] == "collection"]),
        summarize("pilot", [r for r in ledger if r["phase"] == "update"]),
        summarize("grid", grid),
    ]
    rows.append(summarize("total", ledger + grid))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(f"{r['phase']:<11} {r['api_calls']:>6,} calls {r['total_tokens']:>12,} tokens")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
