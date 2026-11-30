"""Source comparison and coordinate plan for the flat CA-72 draft."""
from collections import Counter
from pathlib import Path
from math import cos, radians, sin
import json
import re
import tomllib

PANEL = Path("crates/ca72-panel/src")
PLUGIN = Path("crates/ca72-plugin/src")
OFFICIAL = PANEL.parent / "packs/official/layout.toml"
W, FULL, COMPACT = 3108, 1775, 1041
STAGES = [(34, 704, "OSCILLATORS"), (704, 1218, "MIXER"),
          (1218, 1890, "FILTER"), (1890, 2452, "AMPLIFIER"),
          (2452, 3074, "OUTPUT")]


def box(x, y, w, h):
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def size(r):
    return [r[2] - r[0], r[3] - r[1]]


def centered(c, x, y, w, h):
    c["pos"] = [x, y]
    c["hit"] = box(x, y, w, h)


def upper_centers():
    positions = {}
    for n, y in enumerate((264, 455, 646), 1):
        prefix = f"osc{n}_"
        positions.update({
            prefix + "range": (229, y + (8 if n == 1 else 0), "RANGE"),
            prefix + "waveform": (603, y, "WAVEFORM"),
            prefix + "shape_mod": (619, y + 79, "MOD"),
            prefix + "volume": (816, 221 + 128 * (n - 1), "LEVEL"),
            prefix + "on": (980, 221 + 128 * (n - 1), "ON"),
        })
        if n != 1:
            positions[prefix + "frequency"] = (415, y, "FREQ")
            positions[prefix + "timed"] = (245, y + 79, "TIMED")
    positions.update({
        "osc3_control": (82, 632, "TRACK"),
        "noise_volume": (816, 605, "NOISE LEVEL"),
        "noise_on": (980, 605, "ON"),
        "noise_type": (206, 804, "NOISE TYPE"),
        "ext_volume": (816, 733, "EXT LEVEL"),
        "ext_on": (980, 733, "ON"),
        "overload": (980, 820, "OVERLOAD"),
        "cutoff": (1335, 280, "CUTOFF"),
        "emphasis": (1554, 280, "EMPHASIS"),
        "contour_amount": (1773, 280, "CONTOUR"),
        "filter_mode": (1335, 463, "MODE"),
        "filter_poles": (1554, 463, "POLES"),
        "filter_mod": (1773, 414, "MOD"),
        "keyboard_control_1": (1733, 475, "KEY 1"),
        "keyboard_control_2": (1773, 527, "KEY 2"),
        "filter_attack": (1335, 747, "ATTACK"),
        "filter_decay": (1554, 747, "DECAY"),
        "filter_sustain": (1773, 747, "SUSTAIN"),
        "loudness_attack": (1998, 747, "ATTACK"),
        "loudness_decay": (2171, 747, "DECAY"),
        "loudness_sustain": (2344, 747, "SUSTAIN"),
        "a440": (2193, 458, "A-440"),
        "volume": (2605, 460, "VOLUME"),
        "main_output": (2845, 459, "MAIN ON"),
        "feedback": (2605, 747, "FEEDBACK"),
        "phones": (2920, 650, "PHONES"),
        "quality": (2760, 778, "QUALITY"),
        "quality_indicator": (2880, 778, ""),
        "power": (3003, 753, "POWER"),
        "power_lamp": (3003, 870, ""),
        "tune": (359, 812, "TUNE"),
        "glide": (497, 812, "GLIDE"),
        "mod_mix": (634, 812, "MOD MIX"),
        "osc_mod": (81, 804, "OSC MOD"),
    })
    # Place the two independent keyboard-control switches side by side clear of the trace.
    positions["keyboard_control_1"] = (1705, 487, "KEY 1")
    positions["keyboard_control_2"] = (1830, 487, "KEY 2")
    return positions


def selector_sites(c):
    values = ([-83.75, -50.25, -16.75, 16.75, 50.25, 83.75], 83)
    if c["id"] in ("filter_mode", "filter_poles"):
        values = (values[0][1:-1], 81)
    angles, radius = values
    x, y = c["pos"]
    return [(a, [x + radius * sin(radians(a)), y - radius * cos(radians(a))]) for a in angles]


def literal(rx, source):
    match = re.search(rx, source)
    assert match, rx
    return match[1]


def parameter_ids():
    """CPU-only check of pinned declaration forms. Runtime Params::param_map is a later gate."""
    params = (PLUGIN / "params.rs").read_text()
    lfo = (PLUGIN / "lfo.rs").read_text()
    body = params.split("pub struct Ca72Params {", 1)[1].split("\n}", 1)[0]
    ids = re.findall(r'#\[id = "([^"]+)"\]', body)
    for prefix, ty in re.findall(
        r'#\[nested\(id_prefix = "(\w+)",[^\n]+\)\]\s+pub \w+: (?:crate::lfo::|lfo::)?(\w+),',
        body,
    ):
        nested = lfo.split(f"pub struct {ty} {{", 1)[1].split("\n}", 1)[0]
        ids.extend(f"{prefix}_{name}" for name in re.findall(r'#\[id = "([^"]+)"\]', nested))
    assert body.count("#[nested(") == 12
    assert len(ids) == len(set(ids))
    return set(ids)


def panel_ids():
    code = (PANEL / "controls.rs").read_text()
    body = code.split("pub const CONTROLS:", 1)[1].split("\n];", 1)[0]
    size_declared = int(literal(r"\[Control; (\d+)\]", body))
    ids = re.findall(r'\b(?:knob|big|rocker|switch|selector|key|strip_knob|arp_knob|mpe_knob|macro_knob)\(\s*"([a-z0-9_]+)"', body)
    ids += re.findall(r'\bparam: "([a-z0-9_]+)"', body)
    cols = re.findall(r'"(lfo\d+_[a-z]+)"', code.split("const LFO_COLUMNS:", 1)[1].split("\n];")[0])
    assert len(cols) == 40
    ids += [cols[10 * int(col) + int(index)]
            for col, index in re.findall(r"LFO_COLUMNS\[(\d)\]\[(\d)\]", body)]
    assert len(ids) == len(set(ids)) == size_declared
    return set(ids)


def entry(id_, label, kind, surface, pos, hit, states):
    return dict(id=id_, label=label, draw_label=label, kind=kind, param=[],
                surface=surface, element=f"{surface}/{id_}", states=states,
                pos=pos, hit=hit, basis="source")


def add_source_entries(entries):
    settings = (PLUGIN / "standalone_settings.rs").read_text()
    assert "if (X + 45.0..X + 330.0).contains(&x)" in settings
    assert 'X + 45.0, 285.0, "REFRESH", true' in settings
    assert re.search(r'f if f == ROWS => \{\s+self.local_error = self.app.refresh\(\).err\(\);', settings)
    x, y, height = (float(literal(fr"const {k}: f64 = ([\d.]+);", settings))
                    for k in ("X", "Y", "HEIGHT"))
    top = y + height - 125
    entries.append(entry("standalone_settings.refresh", "REFRESH", "button", "standalone_settings",
                         [x + 45 + 285 / 2, top + 75 / 2], [x + 45, top, x + 330, top + 75],
                         ["released", "pressed", "focused", "refresh error"]))
    entries.append(entry("resize_grip.compact", "", "grip", "compact",
                         [W - 22, COMPACT - 22], [W - 44, COMPACT - 44, W, COMPACT],
                         ["idle", "hover", "drag", "host rejects resize"]))
    fixtures = tomllib.loads(OFFICIAL.read_text())["fixtures"]
    for i, (x, _, radius) in enumerate(fixtures["screws"], 1):
        entries.append(entry(f"fastener.{i}", "", "fastener", "fascia",
                             [x, 109], box(x, 109, 2 * radius, 2 * radius), ["static"]))
    for i, y in enumerate((264, 455, 646), 1):
        entries.append(entry(f"osc{i}.mod_orb", "", "lamp", "osc_mod_overlay",
                             [660, y + 79], box(660, y + 79, 22, 22),
                             ["hidden", "visible", "moving"]))
    # A route element is theme-specific, carries no parameter and has no pointer target.
    entries.append(entry("audio_trace", "", "display", "audio_route", [1554, 578],
                         [119, 215, 3034, 880], ["unlit", "activity sweep"]))


def audio_settings_bounds(c):
    # Source rows have eight device settings plus Tempo. Backend is status text.
    rows = ("output_device", "output_channels", "external_input", "input_channels",
            "sample_rate", "buffer_size", "midi_inputs", "midi_channel", "tempo")
    item = c["id"].split(".")[-1]
    if item in rows:
        top = 390 + 90 * rows.index(item)
        centered(c, (890 + 2740) / 2, top + 45, 1850, 90)
        c["basis"] = "source value activation"
    elif item in ("cancel", "apply_done"):
        centered(c, 2182.5 if item == "cancel" else 2532.5, 1547.5,
                 305 if item == "cancel" else 315, 75)
        c["basis"] = "official hit"
    elif item == "refresh":
        pass
    elif item == "audio_backend":
        centered(c, 660, 307, 540, 67)
        c["basis"] = "source status text"
    elif item == "tempo_source":
        centered(c, 2300, 288, 560, 47)
    elif item == "menu_choice":
        centered(c, 2081, 1225, 1200, 64)
    else:
        centered(c, 1550, 1370, 2190, 65)


def manifest(inventory):
    snapshot = tomllib.loads(inventory.read_text())
    entries = snapshot["controls"]
    baseline = {c["id"]: (c["surface"], c["pos"], c["hit"]) for c in entries}
    assert len(entries) == len(baseline)
    official = {row["param"]: row for row in tomllib.loads(OFFICIAL.read_text())["control"]}
    positions = upper_centers()
    assert set(positions) == {c["id"] for c in entries if c["surface"] == "upper"}
    for c in entries:
        id_, surface, kind = c["id"], c["surface"], c["kind"]
        c["draw_label"] = c["label"].upper()
        c["basis"] = "snapshot"
        # These snapshot rows describe contextual targets, not editor rectangles.
        if surface in CONTEXT:
            c["basis"] = "study placement"
        if surface == "upper":
            x, y, c["draw_label"] = positions[id_]
            w, h = size(c["hit"])
            if "size" in official.get(id_, {}) and kind == "switch":
                w, h = [z + 8 for z in official[id_]["size"]]
            if id_ == "noise_type":
                w, h = 52, 122
            if id_ in ("osc2_frequency", "osc3_frequency"):
                w = h = 146
            if id_ == "quality":
                c["hit"] = [x - 58, y - 64, x + 28, y + 64]
                c["pos"] = [x, y]
            elif id_.endswith("_timed") or id_.endswith("_shape_mod"):
                c["hit"] = [x - 36, y - 18, x + 69, y + 18]
                c["pos"] = [x, y]
            else:
                centered(c, x, y, w, h)
            c["basis"] = "official hit" if id_ != "phones" else "dormant"
            if kind == "selector":
                c["legend_hit"] = [box(*site, 36, 28) for _, site in selector_sites(c)]
        elif surface == "standalone":
            x = {"standalone.tempo": 380, "standalone.typing": 585,
                 "standalone.midi": 698, "standalone.panic": 811}[id_]
            centered(c, x, 61, *( (261, 82) if id_.endswith(".tempo") else (94, 74) ))
            c["basis"] = "official hit"
        elif surface == "rail":
            if id_ == "rail.name":
                c["hit"] = [262, 943, 1844, 1017]
                c["variants"] = {"host": [262, 943, 1944, 1017]}
            else:
                x, y = c["pos"]
                w, _ = size(c["hit"])
                centered(c, x, y, w + 8, 74)
                if id_.split(".")[-1] in ("prev", "next", "save", "panel", "global", "keys", "lfo", "arp"):
                    c["variants"] = {"host": [v + 100 if i % 2 == 0 else v for i, v in enumerate(c["hit"])]}
            c["basis"] = "official hit"
        elif id_ == "note_priority":
            x, y = c["pos"]
            c["hit"] = [x - 60, y - 44, x + 64, y + 48]
        elif kind == "wheel":
            centered(c, 116 if id_ == "pitch_wheel" else 252, 1600, 126, 276.5)
        elif surface == "macro" and kind == "jack":
            centered(c, c["pos"][0], c["pos"][1] + 9, *size(c["hit"]))
        elif kind == "tab" and surface == "global":
            centered(c, *c["pos"], 150, 68)
        c["element"] = f"{surface}/{id_}"
    add_source_entries(entries)
    for c in entries:
        if c["surface"] == "standalone_settings":
            audio_settings_bounds(c)
    source = parameter_ids()
    panel = panel_ids()
    mapped = Counter(p for c in entries for p in c["param"])
    excluded = set(snapshot["excluded"])
    ids = {c["id"] for c in entries}
    assert len(ids) == len(entries) == len({c["element"] for c in entries})
    assert all(c["element"] and c["states"] for c in entries)
    assert not (source - excluded - mapped.keys()), sorted(source - excluded - mapped.keys())
    assert not (mapped.keys() - source), sorted(mapped.keys() - source)
    assert not (excluded - source)
    assert not (excluded & mapped.keys())
    assert not [p for p in mapped if mapped[p] != 1]
    assert not (panel - ids), sorted(panel - ids)
    assert len([c for c in entries if c["kind"] in ("white_key", "black_key")]) == 44
    assert all(c["id"] in ids and c["surface"] == baseline[c["id"]][0]
               for c in entries if c["id"] in baseline)
    return dict(excluded=snapshot["excluded"], controls=entries), baseline, source, panel


CONTEXT = {
    "fx_browser", "parameter_menu", "lfo_menu", "midi_list", "modulation_overlay",
    "notices", "preset_edit", "preset_list", "presets", "settings", "settings_submenu",
    "standalone_settings",
}


def write_manifest(path, draft):
    lines = ["# CA-72 themed draft, drawing coordinates. Runtime geometry is pending.", "[excluded]"]
    for key, reason in draft["excluded"].items():
        lines.append(f"{key} = {json.dumps(reason, ensure_ascii=False)}")
    for control in sorted(draft["controls"], key=lambda c: (c["surface"], c["id"])):
        lines += ["", "[[controls]]"]
        for key, value in control.items():
            if key == "variants":
                lines.append(f'host_hit = {value["host"]}')
            else:
                lines.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
    path.write_text("\n".join(lines) + "\n")
