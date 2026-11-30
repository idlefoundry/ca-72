#!/usr/bin/env python3
"""Build the Brass Orrery source manifest and arrangement from verified inputs."""
import argparse
from copy import deepcopy
from collections import Counter
import itertools
import json
from pathlib import Path
import re
import subprocess
import tomllib

BASE = "f331211ce11287a8e90c4cb59b9ad7a7250ec340"
STOCK = "ca-72-stock-455"
PASSIVE_JACKS = {"glide_jack", "decay_jack"}
ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design"
TOP = 130


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True)


def load(path):
    return tomllib.loads(path.read_text())


def stock_inventory():
    directory = Path.home() / "plugin-ui-themes/inputs/inventories"
    subprocess.run(
        ["sha256sum", "-c", directory / f"{STOCK}.sha256"],
        cwd=Path.home(), check=True,
    )
    return load(directory / f"{STOCK}.toml")


def mapping(stock):
    base = tomllib.loads(git("show", f"{BASE}:design/controls.toml"))
    inherited = {entry["id"]: entry for entry in base["controls"]}
    notice_id = "notices.ultra_first_use_dismiss"
    prior_notice = inherited.pop("notices.ultra_notice_dismiss")
    notice = next(entry for entry in stock["controls"] if entry["id"] == notice_id)
    assert (notice["pos"], notice["hit"]) == (prior_notice["pos"], prior_notice["hit"])
    inherited[notice_id] = notice
    positions = load(DESIGN / "orrery/placement.toml")["upper"]
    assert positions.keys() == {e["id"] for e in stock["controls"] if e["surface"] == "upper"}
    assert inherited.keys() | PASSIVE_JACKS == {e["id"] for e in stock["controls"]}
    assert base["excluded"] == stock["excluded"]
    for entry in stock["controls"]:
        key = entry["id"]
        if key in PASSIVE_JACKS:
            assert entry["surface"] == "wheels" and entry["states"] == ["inactive"]
            continue
        prior = inherited[key]
        for field in ("param", "label", "kind", "surface", "states", "element"):
            assert entry[field] == prior[field], (key, field)
        if entry["surface"] == "upper":
            source_x, source_y = prior["pos"]
            x, y = positions[key]
            entry["pos"] = [float(x), float(y)]
            delta = [x - source_x, y - source_y] * 2
            entry["hit"] = [a + b for a, b in zip(prior["hit"], delta, strict=True)]
        elif entry["surface"] == "standalone":
            entry["pos"] = prior["pos"]
            entry["hit"] = prior["hit"]
        else:
            assert entry == prior, key
    return stock


def pack_layout(positions):
    source = git("show", f"{BASE}:design/pack/layout.toml")
    header = """# Brass Orrery upper panel, in CA-72 drawing units.
# The source art and hit geometry share these arrangement coordinates.
format = 1
controls = 8

[fixtures]
"""
    for fixture, key in (
        ("power", "power"), ("lamp", "power_lamp"), ("overload", "overload"),
        ("ultra", "quality_indicator"), ("phones", "phones"),
    ):
        x, y = positions[key]
        values = [x, y - TOP] + ([34] if fixture == "phones" else [])
        header += f"{fixture} = {values}\n"
    # Retaining the approved plate offset keeps the mirrored standalone corner in bounds.
    header += "plate = [455.0, -106.0]\nscrews = [[29.0, -65.0, 7.0], [3079.0, -65.0, 7.0]]\n"
    controls = source[source.index("[[control]]"):source.index("[[line]]")].strip()
    pattern = r'(param = "([^"]+)"\nat = )\[[^\n]+\]'
    controls, count = re.subn(
        pattern, lambda match: match[1] + str(
            [positions[match[2]][0], positions[match[2]][1] - TOP]
        ), controls,
    )
    assert count + 5 == len(positions)
    legends = []
    for entry in load(DESIGN / "orrery/legends.toml")["legend"]:
        x, y, size = entry["at"]
        if y >= TOP:
            legends.append(f'[[text]]\ntext = {json.dumps(entry["text"])}\n'
                           f'at = [{x}, {y - TOP}]\nsize = {size}\n')
    return header + "\n" + controls + "\n\n" + "\n".join(legends)


def encode(manifest):
    lines = ["[excluded]"]
    lines.extend(f"{key} = {json.dumps(value)}" for key, value in manifest["excluded"].items())
    for row in manifest["controls"]:
        lines.extend(("", "[[controls]]"))
        lines.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in row.items())
    return "\n".join(lines) + "\n"


def verify(manifest, stock):
    rows = manifest["controls"]
    assert len(rows) == 455
    for field in ("id", "element", "param"):
        values = [p for row in rows for p in (row[field] if field == "param" else [row[field]])]
        duplicates = [key for key, count in Counter(values).items() if count > 1]
        assert not duplicates, (field, duplicates)
    for row, original in zip(rows, stock["controls"], strict=True):
        assert row["states"] and row["element"]
        x, y = row["pos"]
        left, top, right, bottom = row["hit"]
        l0, t0, r0, b0 = original["hit"]
        assert left < x < right and top < y < bottom, row["id"]
        assert right - left >= r0 - l0 - 1e-6, row["id"]
        assert bottom - top >= b0 - t0 - 1e-6, row["id"]
    upper = [row for row in rows if row["surface"] == "upper"]
    for row in upper:
        left, top, right, bottom = row["hit"]
        assert 0 < left < right < 3108 and TOP < top < bottom < 925, row["id"]
    clashes = []
    for a, b in itertools.combinations(upper, 2):
        l, t, r, d = a["hit"]
        l2, t2, r2, d2 = b["hit"]
        if max(l, l2) < min(r, r2) and max(t, t2) < min(d, d2):
            clashes.append((a["id"], b["id"]))
    assert not clashes, clashes
    print(f"{len(rows)} placements, {sum(len(row['param']) for row in rows)} parameter IDs, "
          f"{sum(not row['param'] for row in rows)} parameter-free placements, "
          f"{len(manifest['excluded'])} exclusions")
    counts = Counter(row["surface"] for row in rows)
    print(f"{len(counts)} surfaces:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print("Verified stock parity, unique ids/objects/parameters, hit sizes and upper bounding boxes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update the checked-in manifest and layout")
    args = parser.parse_args()
    stock = stock_inventory()
    manifest = mapping(deepcopy(stock))
    verify(manifest, stock)
    layout = pack_layout(load(DESIGN / "orrery/placement.toml")["upper"])
    for path, content in ((DESIGN / "controls.toml", encode(manifest)),
                          (DESIGN / "pack/layout.toml", layout)):
        if args.write:
            path.write_text(content)
        else:
            assert path.read_text() == content, path
    print("Exact checkout:", git("rev-parse", "HEAD").strip())


if __name__ == "__main__":
    main()
