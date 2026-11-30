"""Draft CA-72 Grid Mimic Board manifest, source comparison and layout."""
from collections import Counter
from itertools import combinations
import json
import re
from pathlib import Path
import tomllib

DESIGN = Path(__file__).resolve().parent
ROOT = DESIGN.parent
PANEL = ROOT / "crates/ca72-panel"
PLUGIN = ROOT / "crates/ca72-plugin"
INPUT = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml"
WIDTH, HEIGHT, FOLD = 3108, 1775, 1041
DEFAULT, COMPACT = 1380, 860
AUDIO_ROWS = (
    "output_device", "output_channels", "external_input", "input_channels",
    "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo",
)

UPPER = {
    "osc1_range": (220, 185), "osc1_waveform": (540, 185),
    "osc1_volume": (790, 185), "osc1_on": (980, 185),
    "osc2_range": (220, 335), "osc2_frequency": (388, 335), "osc2_waveform": (540, 335),
    "osc2_volume": (790, 335), "osc2_on": (980, 335),
    "osc3_range": (220, 485), "osc3_frequency": (388, 485), "osc3_waveform": (540, 485),
    "osc3_volume": (790, 485), "osc3_on": (980, 485),
    "osc1_shape_mod": (650, 251), "osc2_shape_mod": (650, 401), "osc3_shape_mod": (650, 551),
    "osc2_timed": (76, 398), "osc3_timed": (76, 548),
    "osc3_control": (380, 698), "noise_type": (565, 635),
    "noise_volume": (790, 635), "noise_on": (980, 635),
    "ext_volume": (790, 785), "ext_on": (980, 785),
    "feedback": (585, 803), "overload": (242, 859),
    "cutoff": (1280, 335), "emphasis": (1475, 335), "filter_poles": (1670, 335),
    "filter_mode": (1280, 510), "contour_amount": (1475, 510), "filter_mod": (1670, 510),
    "filter_attack": (1280, 679), "filter_decay": (1475, 679), "filter_sustain": (1670, 679),
    "keyboard_control_1": (1375, 820), "keyboard_control_2": (1570, 820),
    "loudness_attack": (1850, 528), "loudness_decay": (2040, 528), "loudness_sustain": (2230, 528),
    "a440": (2200, 195), "volume": (2630, 335), "main_output": (2865, 335),
    "quality": (2490, 192), "quality_indicator": (2640, 192), "power": (2838, 198),
    "power_lamp": (2960, 198), "tune": (1940, 782), "glide": (2160, 782),
    "mod_mix": (2450, 782), "osc_mod": (2710, 782), "phones": (2970, 745),
}
SHORT = {
    "filter_mode": "MODE", "filter_poles": "POLES", "cutoff": "CUTOFF",
    "contour_amount": "CONTOUR", "filter_mod": "FILTER MOD",
    "keyboard_control_1": "KEYBOARD 1", "keyboard_control_2": "KEYBOARD 2",
    "main_output": "MAIN OUTPUT", "volume": "VOLUME", "overload": "OVERLOAD",
    "loudness_attack": "ATTACK", "loudness_decay": "DECAY", "loudness_sustain": "SUSTAIN",
    "filter_attack": "ATTACK", "filter_decay": "DECAY", "filter_sustain": "SUSTAIN",
    "mod_mix": "MODULATION MIX", "osc_mod": "OSCILLATOR MOD", "quality_indicator": "STATUS",
    "quality": "QUALITY", "power": "POWER", "power_lamp": "PILOT",
    "feedback": "FEEDBACK", "ext_volume": "LEVEL", "noise_volume": "LEVEL",
    "ext_on": "ON", "noise_on": "ON", "noise_type": "WHITE / PINK",
    "osc3_control": "OSC 3 CTRL", "rail.settings": "SET",
    "octave_up": "+", "octave_down": "−",
    **{f"osc{i}_{key}": label for i in (1, 2, 3) for key, label in {
        "range": "RANGE", "frequency": "FREQ", "waveform": "WAVEFORM",
        "volume": "LEVEL", "on": "ON", "timed": "TIMED", "shape_mod": "MOD",
    }.items()},
}


def size(box):
    return box[2] - box[0], box[3] - box[1]


def around(x, y, w, h):
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def refresh():
    text = (PLUGIN / "src/standalone_settings.rs").read_text()
    values = {name: float(re.search(rf"const {name}: f64 = ([\d.]+);", text)[1])
              for name in ("X", "Y", "HEIGHT")}
    assert "const BUTTON_Y: f64 = Y + HEIGHT - 125.0;" in text
    assert "const ROWS: usize = 9;" in text
    assert '(X + 45.0, 285.0, "REFRESH", true)' in text and 'height="75"' in text
    assert "(BUTTON_Y..BUTTON_Y + 75.0).contains(&y)" in text
    branch = text.split("if (X + 45.0..X + 330.0).contains(&x) {")[1].split("}")[0]
    assert "self.local_error = self.app.refresh().err()" in branch
    assert re.search(r"f if f == ROWS => \{\s*self.local_error = self.app.refresh\(\).err\(\)", text)
    x, y = values["X"] + 45, values["Y"] + values["HEIGHT"] - 125
    return [x, y, x + 285, y + 75]


def audio_bounds():
    """Current modal's stock source boxes, including a sample open picker."""
    text = (PLUGIN / "src/standalone_settings.rs").read_text()
    names = ("X", "Y", "WIDTH", "HEIGHT", "ROW_Y", "ROW_H")
    x, y, w, h, row_y, row_h = [
        float(re.search(rf"const {name}: f64 = ([\d.]+);", text)[1]) for name in names
    ]
    assert "if x >= VALUE_X - 30.0" in text
    assert "Key::Enter => match self.focus" in text
    assert "X + WIDTH - 710.0..X + WIDTH - 405.0" in text
    assert "X + WIDTH - 365.0..X + WIDTH - 50.0" in text
    result = {key: [x, row_y+i*row_h, x+w, row_y+(i+1)*row_h]
              for i, key in enumerate(AUDIO_ROWS)}
    button_y = y + h - 125
    result.update(
        cancel=[x+w-710, button_y, x+w-405, button_y+75],
        apply_done=[x+w-365, button_y, x+w-50, button_y+75],
        audio_backend=[x+40, y+124, x+w-40, y+182],
        tempo_source=[x+50, 1230, x+w-50, 1288],
        error=[x+50, 1293, x+w-50, 1349],
        menu_choice=[x+535, row_y+row_h, x+w-10, row_y+row_h+64],
        refresh=refresh(),
    )
    return {f"standalone_settings.{key}": v for key, v in result.items()}


def host_rail():
    source = (PANEL / "src/strip.rs").read_text()
    stock = source.split("const KEYS:")[1].split("\n];")[0]
    keys = {"Keyboard": "keys", "Mpe": "exp"}
    result = {
        f"rail.{keys.get(name, name.lower())}": around(float(x), 980, float(w) + 8, 74)
        for x, w, name in re.findall(r"\(([\d.]+), ([\d.]+), BarTarget::(\w+)\)", stock)
    }
    assert len(result) == 12
    assert "1682.0, 50.0" in source and "KEY_H: f64 = 62.0" in source
    result["rail.name"] = [262, 943, 1944, 1017]
    return result


def place(rows):
    settings = audio_bounds()
    for c in rows:
        i, s = c["id"], c["surface"]
        x, y = c["pos"]
        l, t, r, b = c["hit"]
        if s == "upper":
            cx, cy = UPPER[i]
            if i == "overload":
                c["pos"], c["hit"] = [cx, cy], around(cx, cy, 116, 68)
                continue
            if i == "phones":
                c["pos"], c["hit"] = [cx, cy], around(cx, cy, 68, 68)
                continue
            if i == "quality":
                assert "[-58.0, -64.0, 28.0, 64.0]" in (PANEL / "src/interact.rs").read_text()
                c["pos"], c["hit"] = [cx, cy], [cx - 58, cy - 64, cx + 28, cy + 64]
                continue
        elif s == "standalone":
            cx, cy = {"standalone.tempo": (166.5, 62), "standalone.typing": (354, 62),
                      "standalone.midi": (454, 62), "standalone.panic": (554, 62)}[i]
            c["pos"] = [cx, cy]
            c["hit"] = around(cx, cy, *((261, 82) if i.endswith(".tempo") else (94, 74)))
            continue
        elif s == "rail":
            c["hit"] = [l - 4, y - 37, r + 4, y + 37] if i != "rail.name" else [l, y - 37, r, y + 37]
            continue
        elif s == "macro":
            n = int(i[5]) - 1
            cx = 350 + n * 480
            cy = 1195 if i.endswith(".name") else 1520 if i.endswith(".jack") else 1350
        elif s == "standalone_settings":
            c["hit"] = settings[i]
            l, t, r, b = c["hit"]
            c["pos"] = [(l + r) / 2, (t + b) / 2]
            continue
        else:
            continue
        dx, dy = cx - x, cy - y
        c["pos"] = [cx, cy]
        c["hit"] = [l + dx, t + dy, r + dx, b + dy]


def manifest_text(data):
    def value(v):
        if isinstance(v, list):
            return "[" + ", ".join(value(n) for n in v) + "]"
        return json.dumps(v, ensure_ascii=False)

    lines = ["# Grid Mimic Board draft. Coordinates are face-space units.", "[excluded]"]
    lines.extend(f"{k} = {value(v)}" for k, v in data["excluded"].items())
    for c in data["controls"]:
        lines.extend(("", "[[controls]]"))
        lines.extend(f"{k} = {value(v)}" for k, v in c.items())
    return "\n".join(lines) + "\n"


def source_params():
    text = (PLUGIN / "src/params.rs").read_text()
    main = text.split("pub struct Ca72Params {")[1].split("\n}")[0]
    ids = re.findall(r'#\[id = "([^"]+)"\]', main)
    nested = (PLUGIN / "src/lfo.rs").read_text()
    fields = r'#\[nested\(id_prefix = "([^"]+)"[^\]]*\)\]\s*pub\s+\w+:\s*(?:crate::lfo::)?(\w+)'
    for prefix, name in re.findall(fields, main):
        block = nested.split(f"pub struct {name} {{")[1].split("\n}")[0]
        ids += [f"{prefix}_{i}" for i in re.findall(r'#\[id = "([^"]+)"\]', block)]
    assert len(set(ids)) == len(ids), ids
    return set(ids)


def source_panel_ids():
    text = (PANEL / "src/controls.rs").read_text()
    block = text.split("pub const CONTROLS: [Control; 117] = [")[1].split("\n];")[0]
    constructors = re.findall(r'(?:knob|big|switch|selector|rocker|key)\(\s*"([a-z0-9_]+)"', block)
    literals = re.findall(r'param: "([a-z0-9_]+)"', block)
    parts = text.split("pub const LFO_PARTS: [&str; 10] = [")[1].split("];")[0]
    names = re.findall(r'"([a-z_]+)"', parts)
    columns = [f"lfo{int(i)+1}_{names[int(k)]}"
               for i, k in re.findall(r"LFO_COLUMNS\[(\d)\]\[(\d)\]", block)]
    ids = constructors + literals + columns
    assert len(set(ids)) == len(ids) == 117
    return set(ids)


def write_pack():
    official = (PANEL / "packs/official/layout.toml").read_text()
    chunks = re.split(r"(?m)^\[\[control\]\]\n", official)
    header = """# Source-compatible coordinates. The preview paint is in design/proofs.
format = 1
controls = 8

[fixtures]
power = [2838, 68]
lamp = [2960, 68]
overload = [242, 729]
ultra = [2640, 62]
plate = [2811, -109]
screws = [[32, -98, 7], [3076, -98, 7], [32, 760, 7], [3076, 760, 7]]
"""
    body = []
    for chunk in chunks[1:]:
        entry = re.match(r'param = "([^"]+)"\nat = \[[^\]]+\]', chunk)
        if not entry or entry[1] not in UPPER:
            raise ValueError(chunk[:120])
        end = re.split(r"(?m)^#|^\[(?!\[control\]\])", chunk[entry.end():])[0]
        x, y = UPPER[entry[1]]
        body.append(f'\n[[control]]\nparam = "{entry[1]}"\nat = [{x}, {y - 130}]' + end.rstrip() + "\n")
    assert set(re.findall(r'param = "(.*?)"', "".join(body))) == (
        set(UPPER) - {"power", "power_lamp", "overload", "quality_indicator", "phones"}
    )
    (DESIGN / "pack/layout.toml").write_text(header + "".join(body))


def intersections(rows):
    for a, b in combinations(rows, 2):
        l, t, r, bot = a["hit"]
        ll, tt, rr, bb = b["hit"]
        if min(r, rr) - max(l, ll) > 0.00001 and min(bot, bb) - max(t, tt) > 0.00001:
            yield f"{a['id']} × {b['id']}"


def run():
    data = tomllib.loads(INPUT.read_text())
    rows = data["controls"]
    original = {c["id"]: {**c} for c in rows}
    assert len(original) == len(rows)
    place(rows)
    box = refresh()
    rows.append(dict(id="standalone_settings.refresh", label="REFRESH", kind="button", param=[],
                     surface="standalone_settings", element="standalone_settings/refresh",
                     states=["released", "pressed", "focused", "refresh requested", "error"],
                     pos=[(box[0] + box[2]) / 2, (box[1] + box[3]) / 2], hit=box))
    rows.sort(key=lambda c: c["id"])
    seen = Counter(c["id"] for c in rows)
    elements = Counter(c["element"] for c in rows)
    params = Counter(p for c in rows for p in c["param"])
    assert all(v == 1 for bag in (seen, elements, params) for v in bag.values())
    source = source_params()
    available = params.keys() | data["excluded"].keys()
    assert source == available, (source - available, available - source)
    assert not (params.keys() & data["excluded"].keys())
    panel_ids = source_panel_ids()
    assert panel_ids <= seen.keys(), panel_ids - seen.keys()
    assert set(seen) - original.keys() == {"standalone_settings.refresh"}
    assert not original.keys() - seen.keys()
    for c in rows:
        l, t, r, b = c["hit"]
        x, y = c["pos"]
        assert 0 <= l < x < r <= WIDTH and 0 <= t < y < b <= HEIGHT, c
        if c["id"] in original:
            old = original[c["id"]]
            assert all(c[k] == old[k] for k in ("kind", "surface", "states", "param", "element"))
            if c["surface"] != "standalone_settings":
                assert all(a + 1e-8 >= b for a, b in zip(size(c["hit"]), size(old["hit"]))), c
    print(f"{len(rows)} targets, {len(params)} mapped parameter IDs, {len(source)} source declaration IDs, "
          f"{sum(not c['param'] for c in rows)} non-parameter placements")
    print(f"{len(panel_ids)} panel IDs read from declarations, including LFO_COLUMNS; Rust replay pending.")
    print("Snapshot: 449 carried, 1 added, zero missing/extra/duplicate/unmapped relative to union; 3 source exclusions")
    print(f"standalone_settings.refresh: actual half-open mouse box {box}, focus ROWS (9), Enter invokes refresh")
    print("Draft rectangles lie inside face. Lower action templates retain snapshot size except Audio & MIDI,")
    print("where stock source draw/press dimensions supersede the snapshot's placeholder rectangles.")
    for surface, count in sorted(Counter(c["surface"] for c in rows).items()):
        same_layer = [r for r in rows if r["surface"] == surface
                      and r["id"] != "standalone_settings.menu_choice"]
        overlaps = list(intersections(same_layer))
        print(f"{surface}: {count} targets, {len(overlaps)} rectangular intersections" +
              (f" ({'; '.join(overlaps)})" if surface != "keys" and overlaps else ""))
        if surface in ("upper", "rail", "macro", "standalone", "standalone_settings"):
            assert not overlaps, overlaps
    host = host_rail()
    assert set(host) == {c["id"] for c in rows if c["surface"] == "rail"} - {"rail.fx"}
    assert not list(intersections([{"id": key, "hit": bounds} for key, bounds in host.items()]))
    print(f"Host rail: {len(host)} stock-sized targets, no overlap; effects rail: {len(host)+1} targets.")
    (DESIGN / "controls.toml").write_text(manifest_text(data))
    exact_audio = audio_bounds()
    with (DESIGN / "placement-comparison.tsv").open("w") as out:
        print("surface\tid\tsource_basis\tsnapshot_rect\tsource_rect\tdraft_rect\tdefault_px\tcompact_px", file=out)
        for c in sorted(rows, key=lambda c: (c["surface"], c["id"])):
            i = c["id"]
            previous = original[i]["hit"] if i in original else []
            source_box = exact_audio.get(i, previous)
            basis = "standalone_settings.rs draw/press" if i in exact_audio else "frozen 449-row inventory"
            def coords(v):
                return ",".join(f"{n:.4f}" for n in v)
            print(c["surface"], i, basis, coords(previous), coords(source_box), coords(c["hit"]),
                  coords(n * DEFAULT / WIDTH for n in c["hit"]),
                  coords(n * COMPACT / WIDTH for n in c["hit"]), sep="\t", file=out)
    write_pack()
    (DESIGN / "host-rail.json").write_text(json.dumps(host, indent=2) + "\n")


if __name__ == "__main__":
    run()
