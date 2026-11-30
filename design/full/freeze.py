"""Freeze the exact review tree and checksum the reproducible full-preview evidence."""

from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(sys.argv[1]).resolve()
ROOT = Path(__file__).resolve().parents[2]
state = subprocess.check_output(["git","status","--porcelain"],cwd=ROOT,text=True)
assert not state, state
commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
required = (
    "streamline-broadcast.blend", "checks/full-summary.json", "checks/source-replay.log",
    "checks/native-interactions.log", "checks/scene-bindings.tsv", "checks/sprite-states.tsv",
    "checks/neighbour-clearance.tsv", "pack/face.png", "pack/manifest.json", "pack/dial-backing.png",
    "pack/macro-face.png", "window/1380-keys.png", "window/3840-keys.png",
    "replay/1380/interactions.tsv", "replay/3840/interactions.tsv",
)
assert all((OUT/p).stat().st_size for p in required)
assert json.loads((OUT/"checks/full-summary.json").read_text())["ready_for_freeze"], (
    "per-ID scene, pixels, action or declared state witnesses are still incomplete"
)
assert 3<=len(list((OUT/"review-crops").glob("*.png")))<=6
assert "1 passed; 0 failed" in (OUT/"checks/native-interactions.log").read_text()
for width in (1380,3840):
    assert (OUT/f"checks/window-{width}-close.log").read_text().strip()=="preview_exit=0"
(OUT/"full-commit.txt").write_text(commit+"\n")
files = [p for p in OUT.iterdir() if p.is_file() and p.suffix in {".txt",".blend",".png"}]
for label in ("checks","native-art","source-layout","pack","plates","default","crops","review-crops","window","replay"):
    files.extend(p for p in (OUT/label).rglob("*") if p.is_file())
with (OUT/"full-evidence.tsv").open("w") as index:
    print("path\tbytes",file=index)
    for path in sorted(files):
        print(path.relative_to(OUT),path.stat().st_size,sep="\t",file=index)
files.append(OUT/"full-evidence.tsv")
with (OUT/"full.sha256").open("w") as manifest:
    for path in sorted(files):
        with path.open("rb") as stream:
            print(f"{file_digest(stream,'sha256').hexdigest()}  {path.relative_to(OUT)}",file=manifest)
print(commit,len(files),"checksummed files")
