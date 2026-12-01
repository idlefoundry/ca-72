"""Check placement coverage and click clearances in the concept plates."""
from itertools import combinations

from artwork import CONTROLS, HEIGHT, PRIMARY, SURFACES, WIDTH, page_controls

KEYS = {"white_key", "black_key"}


def targets(control):
    yield control["hit"]
    x,y = control["pos"]
    for dx,dy in control.get("detents", ()):
        yield [x+dx-18,y+dy-14,x+dx+18,y+dy+14]


def overlap(a,b):
    return min(a[2],b[2]) > max(a[0],b[0]) and min(a[3],b[3]) > max(a[1],b[1])


seen = set()
for page in ("main", *sorted(SURFACES-PRIMARY)):
    controls = list(page_controls(page))
    for c in controls:
        assert c["id"] not in seen, c["id"]
        seen.add(c["id"])
        for l,t,r,b in targets(c):
            assert 0 <= l < r <= WIDTH and 0 <= t < b <= HEIGHT, (page,c["id"],(l,t,r,b))
    for a,b in combinations(controls,2):
        # The source keyboard uses notched polygons and black-key priority.
        if {a["kind"],b["kind"]} <= KEYS:
            continue
        # An assignment ring surrounds its control. It has no rectangular click region.
        if {a["kind"],b["kind"]}=={"ring","knob"} and a["pos"]==b["pos"]:
            continue
        if "preset_list.row" in {a["id"],b["id"]}:
            continue
        assert not any(overlap(x,y) for x in targets(a) for y in targets(b)), (page,a["id"],b["id"])

assert seen == {c["id"] for c in CONTROLS}, {c["id"] for c in CONTROLS}-seen
print(f"{len(seen)} concept placements verified, with all click targets in bounds")
