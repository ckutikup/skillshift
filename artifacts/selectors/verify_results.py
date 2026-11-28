"""Verify the published selector artifacts without model calls or artifact writes."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from skillshift.tuning import tune
from skillshift.io import read_jsonl, validate_dev
from skillshift.config import load_config
from skillshift.selection import load_selector
from skillshift.grid import pool_problems

folder = Path(__file__).resolve().parent
checks = json.loads((folder / 'SHA256SUMS.json').read_text())
for name, expected in checks.items():
    assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == expected, name
rows = read_jsonl(folder / 'embedded.jsonl')
manifest = json.loads((folder / 'task_manifest.json').read_text())
validate_dev(rows, manifest)
artifact = json.loads((folder / 'calibration.json').read_text())
result = tune(rows, read_jsonl(folder / 'pairs.jsonl'), [i / 100 for i in range(101)], manifest)
for key, value in result.items():
    assert artifact[key] == value, key
cfg = load_config(folder / 'config.yaml')
for name in ('C0', 'C1_50', 'C3'):
    pool_path = folder / 'pools' / (name + '.jsonl')
    assert not pool_problems(name, pool_path, folder / 'embedded.jsonl',
                             '0' if name == 'C0' else '1/2', folder / 'pools')
    pool = read_jsonl(pool_path)
    weights = {}
    for method in ('unfiltered', 'exact_dedup', 'semantic_dedup', 'source_balanced', 'source_behavior'):
        selected = load_selector(cfg['selectors'][method])(pool, 24000)
        stored = json.loads((folder / f'{name}_{method}.json').read_text())
        assert selected.to_dict() == stored, (name, method)
        weights[method] = {i.record['occurrence_id']: i.weight for i in selected.items}
    assert weights['source_balanced'] == weights['source_behavior']
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / 'comparison.csv'
        subprocess.run([sys.executable, '-m', 'skillshift', 'compare', '--input', str(pool_path),
                        '--output', str(output), '--task-manifest', str(folder / 'task_manifest.json'),
                        '--calibration', str(folder / 'calibration.json')], cwd=ROOT, check=True)
        assert output.read_bytes() == (folder / f'{name}_comparison.csv').read_bytes(), name
print('Verified all hashes, reproduced calibration and all 15 selector outputs, and matched all comparison tables.')
