"""Stable rule-set fingerprints for build logs.

Hashes refer to cleaned or projected rules (not HTTP response bytes).
This deliberately keeps transport and endpoint attribution separate.
"""
import hashlib
import json


def fingerprint(rules):
    values = sorted(set(rules))
    raw = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {"count": len(values), "sha256": hashlib.sha256(raw).hexdigest()}
