#!/usr/bin/env python3
"""Verify local HTTP delivery against the scientific manifest, not just file existence."""
import hashlib
import json
from urllib.request import urlopen

BASE = "http://127.0.0.1:18765/"
for relative in ("assets/manifest.json", "assets/donors/s-20-29/manifest.json", "assets/donors/s-20-28/manifest.json"):
    with urlopen(BASE+relative, timeout=30) as r:
        manifest = json.load(r)
    for level in manifest["levels"].values():
        for part in [*level["parts"], *level.get("originalParts", [])]:
            with urlopen(BASE+part["url"].removeprefix("./"), timeout=30) as r:
                assert not r.headers.get("Content-Encoding"), "Stored gzip must be opaque"
                data = r.read()
            assert len(data) == part["bytes"], part["url"]
            assert hashlib.sha256(data).hexdigest() == part["sha256"], part["url"]
    print("Verified both cleaned and original display levels over localhost:", manifest["specimen"])
with urlopen(BASE+"app.js", timeout=30) as r:
    assert "javascript" in r.headers.get("Content-Type", "")
with urlopen(BASE+"mirror-status.json", timeout=30) as r:
    inventory=json.load(r)
assert inventory["profile"] == "bounded-offline-local"
assert any(g["group"]=="three donor display volumes" and g["status"]=="included" for g in inventory["includedAndOmittedGroups"])
print("Local delivery verified")
