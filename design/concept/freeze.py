#!/usr/bin/env python3
"""Index a committed concept's proof files and write the artifact checksum list."""
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]).resolve()
sha = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
(OUT/"concept-commit.txt").write_text(f"{sha}\n")

must_exist = (
    "hero.png", "hero-default.png", "cycles-plugin.png", "static-face.png",
    "streamline-broadcast.blend", "checks/plate-coverage.tsv",
    "checks/completeness-empty.log", "checks/completeness-without-refresh.log",
    "checks/completeness-filled.log", "checks/live-inventory.log",
    "checks/caption-clearance.tsv", "checks/dot-centering.tsv", "checks/audit.log",
    "checks/scene-elements.tsv", "checks/standalone-footer-source.log",
    "checks/completeness-without-ultra-dismiss.log", "checks/fixture-and-rib.tsv",
    "checks/conditional-centres.tsv", "checks/ultra-dismiss-action.log",
    "conditional-bank-labelled.png", "conditional-bank-default.png",
    "source-layout/ultra-first-use.json", "plates/ultra-first-use.png",
    "default/ultra-first-use-compact.png",
)
for relative in must_exist:
    assert (OUT/relative).stat().st_size, relative

files = [p for p in sorted(OUT.iterdir()) if p.is_file() and
         p.suffix in {".png",".blend",".txt"}]
for folder in ("checks","native-art","source-layout","plates","default","crops"):
    files += [p for p in (OUT/folder).rglob("*") if p.is_file()]
files = sorted(files)
with (OUT/"evidence-index.tsv").open("w") as index:
    print("path\twidth_px\theight_px\tbytes",file=index)
    for p in files:
        if p.suffix == ".png":
            with Image.open(p) as image:
                width,height = image.size
        else:
            width,height = "",""
        print(p.relative_to(OUT),width,height,p.stat().st_size,sep="\t",file=index)
files.append(OUT/"evidence-index.tsv")
with (OUT/"concept.sha256").open("w") as manifest:
    for p in sorted(files):
        with p.open("rb") as stream:
            digest = file_digest(stream,"sha256").hexdigest()
        print(f"{digest}  {p.relative_to(OUT)}",file=manifest)
print(f"{sha} · {len(files)} indexed proof files")
