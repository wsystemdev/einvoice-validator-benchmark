#!/usr/bin/env python3
"""Verify every file in corpus/manifest.json against its recorded SHA-256."""
import hashlib, json, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent / "corpus"
man = json.loads((root / "manifest.json").read_text())
bad = 0
for m in man:
    p = root / m["path"]
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != m["sha256"]:
        print("MISMATCH", m["id"]); bad += 1
print("%d files checked, %d mismatches" % (len(man), bad))
sys.exit(1 if bad else 0)
