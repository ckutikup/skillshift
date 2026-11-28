"""Bind pipeline selectors to immutable development calibration artifacts."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from .__main__ import calibration_provenance
from .io import validate_dev
from .selectors import get_selector


ROOT = Path(__file__).resolve().parents[1]


def calibrated_selector(method, threshold, calibration, calibration_sha256, task_manifest):
    """Factory for selection.load_selector; config hashes include artifact identity."""
    if method not in ("semantic_dedup", "source_behavior"):
        raise ValueError("Calibration is only used by semantic selectors")
    artifact_path = ROOT / calibration
    manifest_path = ROOT / task_manifest

    def checked_artifact():
        raw = artifact_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != calibration_sha256:
            raise ValueError("Calibration artifact checksum mismatch")
        artifact = json.loads(raw)
        if artifact.get("status") != "development_pair_calibrated":
            raise ValueError("Calibration has no informative threshold")
        if type(threshold) not in (int, float) or artifact.get("threshold") != threshold:
            raise ValueError("Configured threshold differs from calibration")
        if artifact.get("manifest_sha256") != hashlib.sha256(manifest_path.read_bytes()).hexdigest():
            raise ValueError("Calibration manifest checksum mismatch")
        return artifact

    checked_artifact()
    selector = get_selector(method, threshold)

    def select(records, budget):
        # Recheck at execution as files may change after the factory is loaded.
        artifact = checked_artifact()
        validate_dev(records, json.loads(manifest_path.read_text()))
        args = SimpleNamespace(threshold=None, calibration=str(artifact_path))
        provenance = calibration_provenance(args, records, manifest_path)
        result = selector.select(records)
        result.metadata.update(provenance)
        result.metadata["label_source"] = artifact.get("label_source", "unspecified")
        return result

    return select
