"""Verify vector coverage and dimensions. This does not open a window or call Blender."""
from collections import Counter
from xml.etree import ElementTree
import tomllib

from grid_layout import COMPACT, DEFAULT, DESIGN, FOLD, HEIGHT, WIDTH

surfaces = tomllib.loads((DESIGN / "controls.toml").read_text())["controls"]
canonical = {row["id"] for row in surfaces}
seen = set()
proofs = sorted((DESIGN / "proofs").glob("*.svg"))
for path in proofs:
    root = ElementTree.parse(path).getroot()
    mapped = Counter(el.attrib["data-control"] for el in root.iter() if "data-control" in el.attrib)
    assert mapped.keys() <= canonical, (path, mapped.keys() - canonical)
    assert all(v == 1 for v in mapped.values()), (path, mapped)
    assert all(len(el) > 0 for el in root.iter() if "data-control" in el.attrib), path
    seen.update(mapped)
    _, _, w, h = map(int, root.attrib["viewBox"].split())
    pixel_w, pixel_h = int(root.attrib["width"]), int(root.attrib["height"])
    assert pixel_h == round(pixel_w * h / w), (path, root.attrib)
    if path.stem.startswith("static-plate"):
        assert not mapped, path
        assert not any(el.attrib.get("fill") == "#ff7028" for el in root.iter()), path
    if path.stem in {"default-host", "compact-host", "collapsed-host", "standalone"}:
        assert all(key in mapped for key in ("rail.global", "rail.keys", "rail.name"))
        assert ("rail.fx" in mapped) == (path.stem == "standalone"), path
        assert ("standalone.tempo" in mapped) == (path.stem == "standalone"), path
        assert h == (FOLD if path.stem == "collapsed-host" else HEIGHT), path
        assert w == WIDTH and pixel_w == (COMPACT if path.stem == "compact-host" else DEFAULT)
    assert ("phones" in mapped) == (path.stem == "dormant-phones"), path
    print(f"{path.name}: {pixel_w}×{pixel_h}, {len(mapped)} unique IDs")
assert seen == canonical, (canonical - seen, seen - canonical)
print(f"{len(proofs)} parseable draft proofs, all {len(canonical)} manifest IDs appear, including dormant PHONES.")
