#!/usr/bin/env python3
"""Materialize specification-only QA inputs; exclude every implementation artifact."""
import csv, hashlib, shutil, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2:
    raise SystemExit("usage: qa-spec-bundle.py <new output directory>")
out = Path(sys.argv[1]).resolve()
if out.exists():
    raise SystemExit("output directory must be new; never overwrite an existing QA bundle")
if out.is_relative_to(root):
    raise SystemExit("output must be separate from the implementation source")
out.mkdir(parents=True)
shutil.copytree(root / "docs/srs", out / "srs")
shutil.copy2(root / "docs/SRS-SOURCE.txt", out / "SRS-SOURCE.txt")
refs = out / "references"; refs.mkdir()
for source, name in [
    ("docs/evidence/storefront/864-4562-reference.png", "catalog-mobile-864-4562.png"),
    ("frontend/tests/references/header-desktop.png", "header-desktop.png"),
    ("frontend/tests/references/header-mobile.png", "header-mobile.png"),
]:
    shutil.copy2(root / source, refs / name)
keys = ["module", "use_case", "kind", "frame", "node_id", "width", "height"]
with (root / "docs/figma-coverage.csv").open(newline="") as f, (out / "FIGMA-FRAMES.csv").open("w", newline="") as g:
    rows = list(csv.DictReader(f))
    assert len(rows) == 517
    writer = csv.DictWriter(g, fieldnames=keys + ["full_screen_reference"]); writer.writeheader()
    for row in rows:
        record = {k: row[k] for k in keys}
        record["full_screen_reference"] = "references/catalog-mobile-864-4562.png" if row["node_id"] == "864:4562" else "unavailable"
        writer.writerow(record)
assert sum(p.is_file() for p in (out / "srs").rglob("*")) == 75
(out / "README.md").write_text("""# Independent QA specification-only bundle

Use actual candidate browser UI and HTTP, the original SRS, and the metadata-derived Figma frame inventory. No implementation code, developer tests, screenshots or coverage outcomes are included. QA must not read those files or access the database/cache. The runtime coordinator supplies synthetic credentials.

SRS: source commit 924e743193d7d2b0eb4e9253d05fc4c4542243db. Figma page 514:557; 517 named target frames. One full-screen raster is available: mobile catalog 864:4562 (390×2220 design, 180×1024 scaled raster). Two header component raster references are available, not full screens. The other 516 full-screen target exports are unavailable; mark exact visual comparison blocked. Raw Figma XML was lost in the VM reset; only metadata-derived inventory is recovered.

Independently derive behavior from SRS/Figma. Retain build SHA, fixture assumption, viewport, browser, repro, expected/actual and sanitized evidence for each defect. Do not claim exact visual acceptance without canonical raster evidence.
""", encoding="utf-8")
files = sorted(p for p in out.rglob("*") if p.is_file())
(out / "SPEC-MANIFEST.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out).as_posix()}\n" for p in files))
print(f"QA reference-only bundle: {len(files)} files, 75 SRS, 517 frames, 1 full-screen + 2 component rasters")
