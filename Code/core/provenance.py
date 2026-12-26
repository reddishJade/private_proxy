"""Stable fingerprints and source records for rule-build audits.

Hashes refer to the parsed or projected rules (not the HTTP response bytes).
This deliberately keeps transport and endpoint attribution separate.
"""
import hashlib
import json
from pathlib import Path


def fingerprint(rules):
    values = sorted(set(rules))
    raw = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {"count": len(values), "sha256": hashlib.sha256(raw).hexdigest()}


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    tmp.replace(path)
