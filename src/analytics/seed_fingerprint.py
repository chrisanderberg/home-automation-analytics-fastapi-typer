"""Canonical seed manifest fingerprint shared by offline clients and the service."""
import hashlib
import json
from typing import Any


def manifest_fingerprint(manifest: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
