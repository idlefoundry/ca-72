"""Index local source and artwork receipts, keeping gaps visible in the full-build gate."""

from collections import defaultdict
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import tomllib

from PIL import Image, ImageChops


parser = argparse.ArgumentParser()
parser.add_argument("folder", type=Path)
parser.add_argument("--require-complete", action="store_true")
args = parser.parse_args()
out = args.folder
source = tomllib.loads(Path("design/controls.toml").read_text())["controls"]
by_id = {row["id"]: row for row in source}
by_element = {row["element"]: row["id"] for row in source}
assert len(by_id) == len(by_element) == len(source)

rows = {row["id"]: {
    "surface": row["surface"],
    "element": row["element"],
    "bindings": row["param"],
    "declared_states": row["states"],
    "evidence": [],
} for row in source}


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def passed(name):
    path = out / "checks" / f"{name}.log"
    return path.is_file() and "test result: ok. 1 passed" in path.read_text()


def record(ident, file, number, **fields):
    assert ident in rows, f"evidence references unknown source role {ident}"
    rows[ident]["evidence"].append({"receipt": str(file.relative_to(out)), "line": number, **fields})


def local_change(first, second, source, width):
    # Only fixed source geometry reaches this function. Contextual rows use the
    # live, source-owned bounds written by each Rust replay.
    box = tuple(round(n * width / 3108) for n in source["hit"])
    with Image.open(first) as a, Image.open(second) as b:
        assert a.width == b.width == width
        pixels = ImageChops.difference(a.convert("RGB").crop(box), b.convert("RGB").crop(box))
        return sum(pixels.convert("L").histogram()[3:])


scene = out / "checks/scene-states.tsv"
for number, row in enumerate(read(scene), 2):
    name = by_element[row["element"]]
    record(name, scene, number, kind="scene", model=row["model"],
           states=int(row["native_frames"]), asset=row["atlas_or_face"])

# This independently sized app window is a separate native surface.
error_receipt = out / "checks/startup-error.tsv"
if error_receipt.is_file():
    with error_receipt.open() as stream:
        actions = list(csv.reader(stream, delimiter="\t"))
    assert [row[0] for row in actions] == ["pointer", "Return", "Escape"]
    assert actions[0][4] == "inside dismissed, underside kept open"
    assert all(row[4] == "dismissed" for row in actions[1:])
    width, height = map(int, actions[0][1:3])
    bounds = list(map(int, actions[0][3].split(",")))
    image = out / "window/startup-error.png"
    with Image.open(image) as frame:
        assert frame.size == (width, height)
        scale = width / 720
        crop = frame.convert("RGB").crop(tuple(round(n * scale) for n in bounds))
        colors = crop.getcolors(maxcolors=crop.width * crop.height)
        assert colors is not None and len(colors) > 10, "native CLOSE pixels are absent"
    record("notices.standalone_error", error_receipt, 1, kind="fixed-native-window",
           pixels=[width, height], image=str(image.relative_to(out)), state="shown")
    for number, (key, _, _, _, result) in enumerate(actions, 1):
        record("notices.standalone_error_close", error_receipt, number, kind="fixed-native-window",
               bounds=bounds, action=key, outcome=result)

families = {
    "source-menus": "context",
    "audio-midi": "audio_midi",
    "presets-midi": "drawer",
    "fx": "fx",
    "lower": "lower",
    "rail": "rail",
    "notices": "notices",
    "effect-browser": "effect_browser",
}
widths = [1380, 3840]
metrics = {}
for width in widths:
    folder = out / "replay" / str(width)
    metrics[width] = {"caption_error_px": {}}
    for family, test in families.items():
        if not passed(test):
            continue
        path = folder / family / "witness.tsv"
        for number, item in enumerate(read(path), 2):
            ident = item["id"]
            if ident not in by_id:
                raise ValueError(f"unmapped runtime id {ident} in {path}:{number}")
            bounds = list(map(float, item["bounds"].split(",")))
            l, t, r, b = bounds
            assert 0 <= l < r <= 3108.01 and 0 <= t < b <= 1775.01, (ident, bounds)
            ink = int(item["ink_pixels"])
            outcome = item["outcome"]
            verified = bool(outcome) and not outcome.startswith("source row")
            record(ident, path, number, kind="runtime", width=width,
                   view=item["view"], state=item["state"], role=item["role"],
                   bounds=bounds, pixels=ink, outcome=outcome, action_verified=verified)
            if family == "source-menus" and item["ink_y"]:
                ymin, ymax = map(int, item["ink_y"].split(","))
                middle = (t + b) * 0.5 * width / 3108
                err = abs((ymin + ymax + 1) * 0.5 - middle)
                vals = metrics[width]["caption_error_px"]
                vals[ident] = round(max(err, vals.get(ident, 0)), 3)

    if passed("native-artwork"):
        path = folder / "hardware/poses.tsv"
        for number, item in enumerate(read(path), 2):
            count = int(item["center_pixels_changed"])
            assert 8 <= count <= 25
            record(by_element[item["element"]], path, number, kind="native-pose", width=width,
                   state=item["pose"], angle=item["angle"], pixels=count)
        path = folder / "hardware/velocity.tsv"
        samples = {int(row["source_lit_segments"]): int(row["changed_segments"]) for row in read(path)}
        assert samples == {i: i for i in range(11)}
        for n in range(1, 11):
            record(f"velocity_lamp.{n}", path, n + 2, kind="linear-meter", width=width,
                   state="binary off/on", source="velocity_lit", changed_segments=n)

    if passed("selector"):
        path = folder / "selectors/selectors.tsv"
        pose_hashes = defaultdict(set)
        for number, item in enumerate(read(path), 2):
            record(item["id"], path, number, kind="selector-gesture", width=width,
                   path=item["path"], detent=int(item["detent"]), binding=item["binding"],
                   observed=float(item["observed_normalized"]))
            if item["path"] == "legend click":
                pose = path.with_name(f"{item['id']}-{item['detent']}.png")
                digest = hashlib.sha256(pose.read_bytes()).hexdigest()
                assert digest not in pose_hashes[item["id"]], item
                pose_hashes[item["id"]].add(digest)
                record(item["id"], path, number, kind="selector-pixels", width=width,
                       state=item["detent"], image=str(pose.relative_to(out)), sha256=digest)

    if passed("native-interactions"):
        path = folder / "interactions.tsv"
        for number, item in enumerate(read(path), 2):
            ident = item["id"]
            result = item["observed"]
            if ident in rows and result not in ("", "[]", "host set False") and "hidden or disabled" not in result:
                record(ident, path, number, kind="editor-gesture", width=width,
                       path=item["action"], outcome=result)

        path = folder / "control-pixels.tsv"
        if path.is_file():
            for number, item in enumerate(read(path), 2):
                if int(item["changed_pixels"]) and float(item["before"]) != float(item["after"]):
                    record(item["id"], path, number, kind="control-pixels", width=width,
                           before=float(item["before"]), after=float(item["after"]),
                           binding=item["binding"], place=item["place"],
                           pixels=int(item["changed_pixels"]))
        for ident, first, second, state in [
            ("power_lamp", "power-off", "power-on", "off/on"),
            ("quality_indicator", "quality-lo", "quality-hi", "LO/HI"),
            ("quality_indicator", "quality-hi", "quality-ultra", "HI/ULTRA"),
            ("keyboard_range", "octave_down", "octave_up", "octave changed"),
            ("rail.macro", "keys", "rail-held", "released/held"),
            ("standalone.typing", "standalone", "standalone.typing", "off/active"),
            ("standalone.midi", "standalone", "standalone.midi", "off/active"),
            ("standalone.panic", "standalone", "standalone-panic-held", "released/held"),
        ]:
            old, new = folder / f"{first}.png", folder / f"{second}.png"
            delta = local_change(old, new, by_id[ident], width)
            if delta:
                record(ident, new, None, kind="local-frame-pair", width=width,
                       before=str(old.relative_to(out)), state=state, pixels=delta,
                       bounds=by_id[ident]["hit"])

    sockets = out / "checks/performance-sockets.tsv"
    if sockets.is_file() and passed("native-interactions"):
        for number, item in enumerate(read(sockets), 2):
            if int(item["width"]) == width:
                assert int(item["model_changed_pixels"]) > 0
                record(item["id"], sockets, number, kind="socket-render", width=width,
                       state=item["installed_state"], pixels=int(item["model_changed_pixels"]),
                       visible=item["visible_views"], masked_by_macro=True)

for width in widths:
    measured = lambda ev: ev["width"] == width and (
        ev["kind"] in {"native-pose", "socket-render", "linear-meter", "selector-pixels",
                       "control-pixels", "local-frame-pair"} or
        ev["kind"] == "runtime" and ev["pixels"] > 0
    )
    acted = lambda ev: ev["width"] == width and (
        ev["kind"] in {"editor-gesture", "selector-gesture"} or
        ev["kind"] == "runtime" and ev["action_verified"]
    )
    for ident, item in rows.items():
        ev = [record for record in item["evidence"] if "width" in record]
        item.setdefault("verification", {})[width] = {
            "local_pixels": any(map(measured, ev)),
            "runtime_outcome": any(map(acted, ev)),
        }

count = lambda table, field: sum(row["verification"][table][field] for row in rows.values())
summary = {
    "identities": len(rows),
    "mapped_host_parameters": len({p for row in source for p in row["param"]}),
    "non_parameter_identities": sum(not row["param"] for row in source),
    "named_scene_roles": sum(any(ev["kind"] == "scene" for ev in row["evidence"]) for row in rows.values()),
    "widths": {width: {
        "local_pixels": count(width, "local_pixels"),
        "asserted_runtime_outcome": count(width, "runtime_outcome"),
        "missing_local_pixels_by_surface": dict(sorted(
            (surface, sum(item["surface"] == surface and not item["verification"][width]["local_pixels"]
                          for item in rows.values()))
            for surface in {item["surface"] for item in rows.values()}
            if any(item["surface"] == surface and not item["verification"][width]["local_pixels"]
                   for item in rows.values())
        )),
        "menu_caption_max_error_px": max(metrics[width]["caption_error_px"].values(), default=None),
        "menu_caption_ids_over_1px": sorted(
            ident for ident, error in metrics[width]["caption_error_px"].items() if error > 1
        ),
    } for width in widths},
}
(out / "checks/runtime-artwork-index.json").write_text(json.dumps(rows, indent=2) + "\n")
(out / "checks/runtime-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
if args.require_complete and any(
    data["local_pixels"] < len(rows) for data in summary["widths"].values()
):
    sys.exit("Incomplete local pixel proof. See the per-identity index.")
