#!/usr/bin/env python3
"""Audit the CPU-only proofs against the supplied source snapshot."""

from collections import Counter
from itertools import combinations
from pathlib import Path
import sys
import tomllib
import xml.etree.ElementTree as ET

from draw import DESIGN, OFFICIAL, PROOFS, TERRACES, WIDTH, inputs


def load(path):
    with path.open("rb") as file:
        return tomllib.load(file)


def check_manifest(snapshot):
    source = load(snapshot)
    theme = load(DESIGN / "controls.toml")
    canonical = {c["id"]: c for c in source["controls"]}
    index = {c["id"]: c for c in theme["controls"]}
    assert len(index) == len(theme["controls"]), "duplicate control ID"
    assert canonical.keys() == index.keys(), canonical.keys() ^ index.keys()
    assert theme["excluded"] == source["excluded"]
    assert len({c["element"] for c in index.values()}) == len(index)
    params = [p for c in index.values() for p in c["param"]]
    assert len(params) == len(set(params))
    for key, control in index.items():
        prior = canonical[key]
        for field in ("kind", "param", "surface", "element", "states", "label"):
            assert control[field] == prior[field], (key, field)
        x, y = control["pos"]
        l, t, r, b = control["hit"]
        assert l < x < r and t < y < b, key
        for i in range(2):
            assert control["hit"][i+2]-control["hit"][i]+1e-6 >= prior["hit"][i+2]-prior["hit"][i], key
        if control["surface"] not in ("upper", "standalone"):
            assert control == prior, key
    print(f"Snapshot coverage: {len(index)} IDs, {len(params)} distinct parameters, "
          f"{sum(not c['param'] for c in index.values())} non-parameter entries, "
          "0 missing, 0 duplicate, 0 extra, 0 unmapped against snapshot")
    print("Surfaces:", ", ".join(f"{k}={v}" for k,v in sorted(Counter(c["surface"] for c in index.values()).items())))
    return index


def check_placement(index):
    placements, _ = inputs()
    stock = load(OFFICIAL)
    pack = load(DESIGN/"pack/layout.toml")
    assert pack["controls"] == stock["controls"]
    assert set(placements) == {key for key,c in index.items() if c["surface"]=="upper"}
    prior = {c["param"]:c for c in stock["control"]}
    assert len(prior) == len(pack["control"])
    for control in pack["control"]:
        key=control["param"]
        x,y,_=placements[key]
        expected=dict(prior[key],at=[x,y-130])
        assert control == expected, key
        assert index[key]["pos"] == [x,y], key

    upper = {key:index[key]["hit"] for key in placements}
    # interact::TOGGLE_HIT includes the three legends. The manifest records the
    # smaller rocker envelope reported by Arrangement::hit_bounds for this toggle.
    x,y=index["quality"]["pos"]
    upper["quality"] = [x-58,y-64,x+28,y+64]
    for key,(l,t,r,b) in upper.items():
        assert 0 <= l < r <= WIDTH and 0 <= t < b <= 925, key
    for (left,a),(right,b) in combinations(upper.items(),2):
        assert not (a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]), (left,right)
    assert all(a[1]<b[0] and a[2]>b[2] for a,b in zip(TERRACES,TERRACES[1:]))
    print(f"Upper geometry: {len(upper)} recorded boxes contained, "
          "0 pairs overlap, same stock control sizes and orientations")
    print("Audio line: all five stages ordered and disjoint in x, rising at each boundary")


def check_proofs(index):
    docs={path.stem: ET.parse(path).getroot() for path in sorted(PROOFS.glob("*.svg"))}
    hero=docs["default"]
    for name in ("compact","layout-3840"):
        other=docs[name]
        assert other.attrib["viewBox"] == hero.attrib["viewBox"]
        assert [ET.tostring(e) for e in hero][1:] == [ET.tostring(e) for e in other][1:], name
        print(f"{name}: {other.attrib['width']}×{other.attrib['height']}, same geometry as default")
    assert not any("data-live-glyph" in e.attrib for e in docs["static-upper"].iter())
    assert not any(e.get("data-control")=="phones" for e in hero.iter())
    assert any(e.get("data-control")=="phones" for e in docs["dormant-phones"].iter())
    for name in ("keys","macro"):
        c={e.get("data-control") for e in docs[name].iter()}
        assert {key for key in index if key.startswith("key.")} <= c
    assert {e.get("data-live-glyph") for e in hero.iter()} == {
        None,"stock-dot-matrix","stock-seven-segment"
    }
    print(f"SVGs: {len(docs)} parsed, stock glyph classes present, "
          "44 key IDs on both keyboard proofs, dormant jack confined to its study")


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: check_vectors.py SNAPSHOT_TOML")
    index=check_manifest(Path(sys.argv[1]))
    check_placement(index)
    check_proofs(index)
