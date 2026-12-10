"""Fetch the public UCI German Credit archive for offline model development.

This script is for reproducible research only. It does not run in the web server.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import urllib.request
import zipfile

URL = "https://archive.ics.uci.edu/static/public/144/statlog+german+credit+data.zip"
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ARCHIVE = RAW / "statlog-german-credit.zip"

RAW.mkdir(parents=True, exist_ok=True)
urllib.request.urlretrieve(URL, ARCHIVE)
with zipfile.ZipFile(ARCHIVE) as archive:
    archive.extractall(RAW)
sha256 = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
provenance = {
    "source": URL,
    "dataset": "Statlog (German Credit Data)",
    "retrieved_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    "archive_sha256": sha256,
    "files": sorted(p.name for p in RAW.iterdir() if p.is_file()),
}
(RAW / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
print(json.dumps(provenance, indent=2))
