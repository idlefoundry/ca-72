"""Verify the Stage 1 review files and their exported pixel coverage."""
from collections import defaultdict
import csv
from pathlib import Path
import struct
import sys

from artwork import CONTROLS, PRIMARY, SURFACES, page_controls

out = Path(sys.argv[1])
expected = {
    f"{page.replace('_','-')}.png": {c["id"] for c in page_controls(page)}
    for page in SURFACES - PRIMARY
}
main = {c["id"] for c in page_controls("main")}
expected.update({
    "hero.png": main,
    "hero-angled.png": main,
    "keys-ortho.png": expected["keys.png"],
    "keys-travel.png": {f"key.{i}" for i in range(14,20)},
})

observed = defaultdict(set)
with (out / "visibility.tsv").open(newline="") as file:
    for record in csv.DictReader(file, delimiter="\t"):
        name, target = record["image"], record["target"]
        assert target not in observed[name], (name,target,"duplicate pixel witness")
        assert int(record["pixels"]) >= 4, (name,target,"invisible pixel witness")
        observed[name].add(target)
assert expected.keys() == observed.keys(), expected.keys() ^ observed.keys()
for name, targets in expected.items():
    assert targets == observed[name], (name, targets ^ observed[name])
assert set.union(*observed.values()) == {c["id"] for c in CONTROLS}

for name in {*expected, "quality.png", "layout-proof.png"}:
    data = (out / name).read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n") and data[-8:-4] == b"IEND", name
    size = (3840, 1340 if name=="layout-proof.png" else 1512)
    assert struct.unpack(">II",data[16:24]) == size, (name,size)
assert (out / "pneumatic-works.blend").stat().st_size > 0
print(f"{len(expected)+1} native 4K Cycles views, an outlined raster proof, "
      f"and {len(CONTROLS)} distinct targets with verified pixels")
