"""v0.25.3: eigen JS/CSS in index.html laden met ?v=<versie uit version.json> (nginx cachet ze een week immutable)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_eigen_js_en_css_met_huidige_versie() -> None:
    versie = json.loads((ROOT / "version.json").read_text(encoding="utf-8"))["version"]
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    eigen = re.findall(r'(?:src|href)="((?:js|css)/[\w\-]+\.(?:js|css)[^"]*)"', html)
    assert eigen, "geen eigen scripts/stylesheets gevonden"
    fout = [e for e in eigen if not e.endswith(f"?v={versie}")]
    assert not fout, f"zonder ?v={versie}: {fout}"
