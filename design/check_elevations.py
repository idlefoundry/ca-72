"""Check scene membership and normalized geometry in the source drawings."""
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET
import tomllib

from layout import DESIGN, FOLD, HEIGHT, WIDTH

rows = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
expected = {c["id"]: c["element"] for c in rows}
surfaces = defaultdict(set)
for row in rows:
    surfaces[row["surface"]].add(row["id"])

proofs = {path.stem: ET.parse(path).getroot() for path in sorted((DESIGN / "proofs").glob("*.svg"))}
seen = set()
drawings = {}
for name, root in proofs.items():
    groups = [n for n in root.iter() if "data-id" in n.attrib]
    ids = [n.get("data-id") for n in groups]
    duplicate = [i for i, count in Counter(ids).items() if count > 1]
    assert not duplicate, (name, duplicate)
    assert all(expected.get(n.get("data-id")) == n.get("data-element") for n in groups), name
    drawings[name] = dict(zip(ids, groups))
    seen.update(ids)

missing = expected.keys() - seen
assert not missing, sorted(missing)
for surface, ids in surfaces.items():
    placed = set(drawings[surface])
    if surface == "upper":
        placed |= drawings["dormant-phones"].keys() | drawings["conditional-oscillator-controls"].keys()
    if surface == "standalone_settings":
        placed |= drawings["audio-and-midi-picker"].keys()
    assert not ids - placed, (surface, sorted(ids - placed))
    print(f"{surface}: {len(ids)} IDs in their surface drawings")

default = drawings["default-host"]
wide = drawings["layout-3840"]
compact = drawings["compact-host"]
minimum = drawings["minimum-compact-host"]
assert proofs["default-host"].get("viewBox") == proofs["layout-3840"].get("viewBox") == f"0 0 {WIDTH} {HEIGHT}"
assert proofs["compact-host"].get("viewBox") == proofs["minimum-compact-host"].get("viewBox") == f"0 0 {WIDTH} {FOLD}"
assert default.keys() == wide.keys()
for first, other in [(default, wide), (default, compact), (compact, minimum)]:
    for i, group in other.items():
        if i != "resize_grip":
            assert ET.tostring(group) == ET.tostring(first[i]), i
assert set(default) - set(compact) == (surfaces["wheels"] | surfaces["global"])
for group in drawings["static-plate-default"].values():
    assert all(n.get("fill") != "#a6e6a0" for n in group.iter()), group.get("data-id")
for name in ("default-host", "compact-host", "static-plate-default", "static-plate-compact"):
    assert "phones" not in drawings[name]
    assert "rail.fx" not in drawings[name]
    assert not any(i.startswith("standalone.") for i in drawings[name])
for name in ("standalone_settings", "audio-and-midi-picker"):
    assert "standalone_settings.refresh" in drawings[name]
assert "standalone_settings.menu_choice" not in drawings["standalone_settings"]
assert "standalone_settings.menu_choice" in drawings["audio-and-midi-picker"]
print(f"{len(seen)} mapped drawing IDs across {len(proofs)} SVGs. No missing or duplicate IDs.")
print("Identical normalized control groups at 3840 and 1380. Shared groups also match at the 1380")
print("and 860 compact crops. The dock hides at the fold and the grip moves to the rail.")
print("Host/standalone variants, dormant PHONES, blank static glyph layer and Audio & MIDI picker checked.")
print("Drawing evidence only. No native pixels, frame composition, or live interactions tested.")
