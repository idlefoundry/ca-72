"""Check the Pocket Instrument manifest and vector drawings against the pinned inventory."""

import hashlib
import json
from pathlib import Path
import sys
import tomllib
from xml.sax.saxutils import escape


DESIGN = Path(__file__).resolve().parent
INVENTORY = Path.home() / "plugin-ui-themes/inputs/inventories/ca-72.toml"
INVENTORY_HASH = "939e2ffdd0b2f8f2f03bf6dd0ba8b6da6346010f4a365c479f83e1a8e465e35f"
LAYOUT = tomllib.loads((DESIGN / "layout.toml").read_text())

ANCHORS = {
    "fx_browser": "active FX slot / fx::list_rect and list_hit",
    "lfo_menu": "active LFO column and menu / Editing::context_menu",
    "midi_list": "preset LIST glass / drawer_hit MIDI targets",
    "modulation_overlay": "live source and target / ModRenderer and Editing::context_menu",
    "notices": "notice or modal / notes, whats_new or standalone_error",
    "parameter_menu": "active parameter / Editing::context_menu",
    "preset_edit": "active edit form / drawer_hit",
    "preset_list": "visible preset, tag or status row / drawer_hit",
    "settings": "SETTINGS rail key / open_settings_menu and Menu::extent",
    "settings_submenu": "active settings or control menu / Menu::extent",
    "standalone_settings": "live modal, row or menu / standalone_settings::Dialog",
}

# The snapshot records the effects rail. The plugin removes the FX key and
# gives its 100 units to the preset name, moving the intervening keys.
PLUGIN_RAIL_SHIFT = {
    "rail.prev", "rail.next", "rail.save", "rail.panel",
    "rail.global", "rail.keys", "rail.lfo", "rail.arp",
}


def bounds(x, y, width, height):
    return [x - width / 2, y - height / 2, x + width / 2, y + height / 2]


def placements():
    data = INVENTORY.read_bytes()
    assert hashlib.sha256(data).hexdigest() == INVENTORY_HASH, INVENTORY
    inventory = tomllib.loads(data.decode())
    rows = inventory["controls"]
    assert {r["id"] for r in rows if r["surface"] == "upper"} == LAYOUT["upper"].keys()
    assert {r["id"] for r in rows if r["surface"] == "standalone"} == LAYOUT["standalone"].keys()
    result = {}
    for row in rows:
        item = dict(row)
        key, surface = row["id"], row["surface"]
        if surface in ANCHORS:
            del item["pos"], item["hit"]
            item["anchor"] = ANCHORS[surface]
        elif surface == "upper":
            x, y, caption = LAYOUT["upper"][key]
            ox, oy = row["pos"]
            l, t, r, b = row["hit"]
            item["pos"] = [x, y]
            item["hit"] = [l - ox + x, t - oy + y, r - ox + x, b - oy + y]
            item["caption"] = caption
        elif surface == "standalone":
            x, y, w, h = LAYOUT["standalone"][key]
            item["pos"], item["hit"] = [x, y], bounds(x, y, w, h)
        elif surface == "rail":
            x, y = row["pos"]
            w = row["hit"][2] - row["hit"][0]
            item["hit"] = bounds(x, y, w if key == "rail.name" else w + 8, 74)
            if key in PLUGIN_RAIL_SHIFT:
                item["plugin_pos"] = [x + 100, y]
                item["plugin_hit"] = bounds(x + 100, y, w + 8, 74)
            if key == "rail.name":
                item["plugin_pos"] = [x + 50, y]
                item["plugin_hit"] = bounds(x + 50, y, w + 100, 74)
        if key == "quality":
            x, y = item["pos"]
            item["hit"] = [x - 58, y - 64, x + 28, y + 64]
        if key in {"pitch_wheel", "mod_wheel"}:
            x, y = item["pos"]
            item["hit"] = bounds(x, y, 72 * 1.75, 158 * 1.75)
        if key == "note_priority":
            x, y = item["pos"]
            item["hit"] = [x - 60, y - 44, x + 64, y + 48]
        if key == "resize_grip":
            w, y = LAYOUT["width"], LAYOUT["compact_bottom"]
            item["compact_pos"] = [w - 22, y - 22]
            item["compact_hit"] = [w - 44, y - 44, w, y]
        if key == "presets.search":
            item["hit"] = [63, 1092, 750, 1139]
        if key == "standalone_settings.tempo_source":
            item["anchor"] = "tempo context in TEMPO row / standalone_settings::Dialog"
        assert key not in result and item["element"] and item["states"], key
        if "hit" in item:
            x, y = item["pos"]
            l, t, r, b = item["hit"]
            assert 0 <= l <= x <= r <= LAYOUT["width"], key
            assert 0 <= t <= y <= b <= LAYOUT["expanded_bottom"], key
            assert r - l + 1e-6 >= row["hit"][2] - row["hit"][0], key
            assert b - t + 1e-6 >= row["hit"][3] - row["hit"][1], key
        result[key] = item
    # This button is in Dialog::press and Dialog::svg at origin/main, but
    # missing from the synchronized snapshot.
    result["standalone_settings.refresh"] = {
        "id": "standalone_settings.refresh", "label": "REFRESH", "kind": "button",
        "param": [], "surface": "standalone_settings", "element": "standalone_settings/refresh",
        "states": ["released", "pressed", "focused"],
        "pos": [547.5, 1547.5], "hit": [405, 1510, 690, 1585],
    }
    params = [p for row in result.values() for p in row["param"]]
    elements = {r["element"] for r in result.values()}
    assert len(elements) == len(rows) + 1 == 450
    assert len(params) == len(set(params)) == 155
    assert not set(params) & inventory["excluded"].keys()
    upper = [r for r in result.values() if r["surface"] in {"upper", "standalone"}]
    for i, a in enumerate(upper):
        l, t, r, b = a["hit"]
        assert b <= LAYOUT["upper_bottom"], a["id"]
        for other in upper[i + 1:]:
            x, y, u, v = other["hit"]
            assert r <= x or u <= l or b <= y or v <= t, (a["id"], other["id"])
    return inventory["excluded"], result


def manifest(exclusions, controls):
    out = [
        "# Source concept. Convert to scene/export geometry after the concept gate.",
        f'inventory_sha256 = "{INVENTORY_HASH}"',
        "",
        "[excluded]",
        *(f"{key} = {json.dumps(reason)}" for key, reason in exclusions.items()),
    ]
    for row in controls.values():
        out.extend(["", "[[controls]]"])
        out.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in row.items())
    return "\n".join(out) + "\n"


def rect(box, ink, edge="none", radius=0):
    x, y, right, bottom = box
    return (f'<rect x="{x:g}" y="{y:g}" width="{right-x:g}" height="{bottom-y:g}" '
            f'rx="{radius}" fill="{ink}" stroke="{edge}" />')


def label(x, y, value, size=19, ink="#21272A", align="middle"):
    return (f'<text x="{x:g}" y="{y:g}" text-anchor="{align}" '
            f'font-size="{size}" fill="{ink}">{escape(value)}</text>')


def path(value, ink="#737B7C", width=2, dash="none"):
    return (f'<path d="{value}" fill="none" stroke="{ink}" stroke-width="{width}" '
            f'stroke-dasharray="{dash}" />')


def circle(x, y, r, ink):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{ink}" />'


def section(title, drawing, move=""):
    transform = f' transform="{move}"' if move else ""
    return [f'<g{transform}><title>{escape(title)}</title>', *drawing, "</g>"]


def svg(title, height, drawing):
    w = LAYOUT["width"]
    default = LAYOUT["default_width"]
    start = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{default}" '
             f'height="{round(height*default/w)}" viewBox="0 0 {w} {height}" '
             'font-family="URW Gothic, sans-serif">')
    return "\n".join([start, f"<title>{escape(title)}</title>", *drawing, "</svg>", ""])


def glyph(row, caption, rail=False):
    x, y = row["pos"]
    l, t, r, b = row["hit"]
    kind = row["kind"]
    ink = "#333A3E"
    if kind in {"knob", "selector", "jack", "lamp"}:
        radius = 0.42 * min(r - l, b - t)
        mark = path(f"M{x:g} {y-radius+5:g} v{radius*0.38:g}", "#F1F2EE", 4)
        art = [circle(x, y, radius, ink)]
        if kind in {"knob", "selector"}:
            art.append(mark)
        if caption:
            art.append(label(x, b + 16, caption))
    elif kind == "grip":
        art = [path(f"M{r-36:g} {b-9:g} l27 -27 m-17 27 l17 -17 m-7 17 l7 -7")]
    elif kind in {"white_key", "black_key"}:
        ink = "#F1F2EE" if kind == "white_key" else "#21272A"
        art = [rect(row["hit"], ink, "#737B7C", 3)]
    else:
        body = [l+4, t+6, r-4, b-6]
        inside = rail or kind in {"tab", "button", "display", "field"}
        art = [rect(body, "#191E21" if kind == "display" else ink, radius=8)]
        if caption:
            art += [label(x, y+6, caption, 19, "#F1F2EE")] if inside else [
                label(x, b+16, caption)]
    return [f'<g data-control="{escape(row["id"])}"><title>{escape(row["label"])}</title>',
            *art, "</g>"]


def upper_view(controls, standalone=False, expanded=False):
    w = LAYOUT["width"]
    y = LAYOUT["trace_y"]
    out = [rect([0, 0, w, 1041], "#C7CBCB"), rect([0, 925, w, 1041], "#A4ABAC"),
           label(2520, 62, "CA-72", 49, align="start"),
           label(2520, 88, "POCKET INSTRUMENT", 19, align="start")]
    for x in (64, 3044):
        for sy in (65, 902):
            out += [circle(x, sy, 12, "#A4ABAC"), path(f"M{x-6} {sy} h12", "#333A3E", 3)]
    for stage in LAYOUT["stage"]:
        left, right = stage["edges"]
        out += [rect([left, 140, right, 890], "none", "#737B7C", 9),
                label(left+22, 181, stage["label"], 38, align="start")]
    # The only printed orange mark. Direction cues are cut into the gaps in the grid.
    out.append(path(f"M54 {y} H3035", "#C74B18", 5))
    for x in (742, 1326, 1942, 2442, 3035):
        out.append(path(f"M{x-12} {y-10} l12 10 -12 10", "#C74B18", 5))
    for n, sy in enumerate((275, 462, 649), 1):
        out += [label(340, sy-57 if n == 1 else sy-86, f"OSC {n}", 22),
                path(f"M686 {sy} H775", width=2, dash="5 5")]
    out += [
        label(194, 808, "NOISE", 15),
        label(1567, 116, "OSC 3 / NOISE SOURCE", 15, align="start"),
        label(1634, 382, "INPUT DRIVE · GLOBAL", 15),
        label(1634, 706, "FILTER CONTOUR", 24),
        label(2190, 296, "LOUDNESS CONTOUR", 24),
        label(2190, 879, "REFERENCE TONE JOINS HERE", 15),
        label(2755, 442, "VOICE PLACEMENT → MAIN GAIN", 23),
        label(2755, 613, "STANDALONE · FX AFTER SYNTH OUTPUT", 19),
        label(2755, 649, "HOST INSTRUMENT · DIRECT OUTPUT", 19),
        label(1208, 567, "AMP → EXT IN", 15),
        label(1208, 593, "PER-VOICE RETURN", 15),
        path("M2345 760 V900 H1304 V809 H1288", dash="9 7"),
        path("M1297 801 l-9 8 9 8"),
    ]
    side_captions = {"tune", "glide", "mod_mix", "osc_mod", "noise_type", "osc3_control"}
    for key, row in controls.items():
        surface = row["surface"]
        if surface == "upper":
            out.extend(glyph(row, "" if key in side_captions else row["caption"]))
            if key in side_captions:
                _, cy = row["pos"]
                out.append(label(row["hit"][2]+15, cy+6, row["caption"], align="start"))
        elif surface == "standalone" and standalone:
            out.extend(glyph(row, "120 BPM" if key == "standalone.tempo" else row["label"]))
        elif surface == "rail" and (standalone or key != "rail.fx"):
            row = dict(row, pos=row.get("plugin_pos", row["pos"]),
                       hit=row.get("plugin_hit", row["hit"])) if not standalone else row
            out.extend(glyph(row, "PRESET NAME" if key == "rail.name" else row["label"], rail=True))
    if not expanded:
        grip = controls["resize_grip"]
        out += glyph(dict(grip, pos=grip["compact_pos"], hit=grip["compact_hit"]), "")
    return out


def lower(controls):
    w = LAYOUT["width"]
    top, bottom = LAYOUT["compact_bottom"], LAYOUT["expanded_bottom"]
    pairs = [
        ("GLOBAL / WHEELS", {"global", "wheels"}),
        ("KEYS / MACRO", {"keys", "macro"}),
        ("LFO", {"lfo"}),
        ("EXP", {"exp"}),
        ("ARP / OVER RIGHT PAGE", {"arp"}),
        ("06 FX / STANDALONE / OVER RIGHT PAGE", {"fx", "fx_pins"}),
    ]
    out = []
    height = bottom - top + 52
    for i, (name, surfaces) in enumerate(pairs):
        row = [rect([0, top, w, bottom+52], "#C7CBCB"),
               path(f"M370 {top} V{bottom}"),
               label(36, bottom+35, name, 26, align="start")]
        # White keys first, then their black-key cutouts. Source hit polygons
        # stay in keyboard.rs and are recalculated on octave shifts.
        order = sorted(controls.values(), key=lambda r: r["kind"] == "black_key")
        for item in order:
            if item["surface"] in surfaces:
                cap = item["label"]
                if cap.startswith("LFO "):
                    cap = cap[6:].split(" (")[0]
                if item["id"] == "note_priority":
                    cap = "PRIORITY"
                if item["id"] == "mod_wheel":
                    cap = "MOD"
                if item["kind"] == "lamp" or item["id"] == "velocity_jack":
                    cap = ""
                if item["id"].endswith(".menu") and item["surface"] == "fx_pins":
                    cap = "▾"
                if item["kind"] == "display" and cap in {"READOUT", "VALUE"}:
                    cap = "888"
                row.extend(glyph(item, cap))
        for surface, depth in [("arp", 265), ("fx", 170), ("fx_pins", 370)]:
            if surface in surfaces:
                row.append(path(f"M372 {top+depth} H3080", dash="12 8"))
        if not surfaces & {"macro", "wheels"}:
            row.append(label(185, 1400, "WHEELS / MACRO", 21))
        if "lfo" in surfaces:
            row += [label(936.75+677.5*n, 1088, f"LFO {n+1}", 23) for n in range(4)]
        row += glyph(controls["resize_grip"], "")
        out += section(name, row, f"translate(0 {i*height-top})")
    return svg("Pocket Instrument · lower-page drawings", height * len(pairs), out)


def overlays(controls):
    w = LAYOUT["width"]
    compact_bottom = LAYOUT["compact_bottom"]
    full_bottom = LAYOUT["expanded_bottom"]
    dark, glass, amber, white = "#333A3E", "#191E21", "#FFAB59", "#F1F2EE"

    def panel(box, title, rows=(), pitch=48):
        x, y, _, _ = box
        return [rect(box, dark, "#737B7C", 8),
                label(x+24, y+34, title, 24, white, "start"),
                *[label(x+24, y+34+(i+1)*pitch, row, 23, white, "start")
                  for i, row in enumerate(rows)]]

    def aperture(box, lines, pitch):
        x, y, _, _ = box
        return [rect(box, glass, radius=8),
                *[label(x+22, y+34+i*pitch, row, 23, amber, "start")
                  for i, row in enumerate(lines)]]

    def drawer(midi=False):
        bay = [rect([0, 1041, w, 1775], "#A4ABAC")]
        for x, title in [(63, "FIND"), (814, "MIDI MAPPINGS" if midi else "PRESETS"),
                         (2354, "PRESET")]:
            bay.append(label(x, 1072, title, 26, align="start"))
        # presets::drawer_windows, with DRAWER_TOP added to each y.
        bay += aperture([63, 1092, 750, 1139], ["SEARCH"], 0)
        bay += aperture([63, 1151, 750, 1748], ["TAGS", "BASS", "LEAD", "PAD"], 36)
        lines = ["ALL          FACTORY          MINE          FAVOURITES"]
        if midi:
            lines = ["CONTROL                              MAPPING",
                     "CUTOFF                               LEARN",
                     "EMPHASIS                         CC 16      REMOVE",
                     "TUNE                                   WAITING      CANCEL",
                     "MOD WHEEL                       RESERVED"]
        else:
            lines += ["☆  INIT                                    FACTORY",
                      "★  WIDE FIFTHS                  MINE       LEAD",
                      "☆  SOFT TRIANGLE            FACTORY"]
        bay += aperture([814, 1092, 2290, 1748], lines, 36)
        bay += aperture([2354, 1285, 3032, 1748],
                        ["NAME / TAG EDIT OR STATUS", "CONFIRM / CANCEL"], 40)
        for item in controls.values():
            if item["surface"] == "presets" and item["kind"] == "button":
                bay.extend(glyph(item, item["label"]))
        return bay

    fx = [rect([0, 1041, w, 1775], "#C7CBCB"),
          rect([372, 1041, 3080, 1211], "#A4ABAC"),
          label(406, 1074, "06 FX · SLOT 1 BROWSER", 26, align="start")]
    for item in controls.values():
        if item["surface"] == "fx":
            cap = f"SLOT {item['id'][7]}" if item["id"].endswith(".name") else item["label"]
            fx.extend(glyph(item, cap))
    # Slot 1 example of fx::list_rect. The other slots use the same clamp.
    fx += aperture([400, 1231, 1840, 1731],
                   ["SLOT 1 / CHOOSE EFFECT",
                    "FIND         NAME       MAKER       TYPE       RECENT",
                    "        EFFECT NAME                           MAKER                    FORMAT",
                    "        DELAY                                        EXAMPLE                CLAP",
                    "        REVERB                                    EXAMPLE                VST3"], 40)
    fx += [rect([380, 1211, 1860, 1751], "none", "#737B7C", 8),
           label(1910, 1260, "LIST STARTS AT THE SLOT'S FOOT", 23, align="start"),
           label(1910, 1300, "PINNED / ALL PARAMETERS REUSE LIST", 23, align="start")]

    menu = [rect([0, 1041, w, 1775], "#C7CBCB")]
    menu += panel([1535, 1017, 3055, 1480], "SETTINGS · EXAMPLE GROUPING")
    for x, group in [
        (1559, ["LOOK", "REALISTIC", "CLASSIC", "INSTALLED LOOKS", "LETTERING", "STANDARD / LARGE"]),
        (2059, ["TICKS & TITLES", "STANDARD / QUIET", "FREQUENCY DIALS",
                "SEMITONES / HARDWARE", "WINDOW", "SIZE / WHAT’S NEW"]),
        (2559, ["HOVER CABLES", "MOD WHEEL SOURCE", "CHOOSE SOURCE…", "MPE", "INPUT & TIMBRE…"]),
    ]:
        menu += [label(x, 1102+47*i, line, 23, white, "start") for i, line in enumerate(group)]
    # The settings key supplies the exact top-right anchor. Menu widths and
    # column breaks depend on font metrics, installed looks and build target.
    menu += [circle(3055, 1017, 7, "#F1F2EE"),
             label(1510, 1052, "TOP RIGHT (3055, 1017)", 19, align="end"),
             label(1510, 1090, "ACTUAL SIZE FROM MENU::EXTENT", 19, align="end")]

    modulation = [
        path("M1438 275 C1380 175 1350 147 1280 130", dash="12 7", width=5),
        f'<circle cx="1438" cy="275" r="62" fill="none" stroke="{white}" stroke-width="4"/>',
        *aperture([1210, 358, 1610, 426], ["CUTOFF VALUE / UNIT"], 0),
        *panel([1720, 235, 2390, 535], "CUTOFF · ACTIVE TARGET",
               ["MIDI LEARN", "ASSIGN SOURCE", "DEPTH…", "REMOVE / REMOVE ALL"]),
        path("M1502 275 H1720"),
        label(840, 908, "CONTEXT MENU AND VALUE ENTRY SHOWN AS SEPARATE STATES",
              23, align="start"),
    ]
    notes = [rect([0, 0, w, compact_bottom], "#191E21"),
             *panel([360, 60, 2740, 986], "WHAT’S NEW",
                    ["INSTALLED VERSION AND COVERAGE", "RELEASE SECTIONS", "SCROLLABLE NOTES"], 75),
             rect([2692, 270, 2702, 789], "#737B7C"),
             rect([2692, 270, 2702, 398], white),
             rect([2375, 861, 2690, 936], glass, "#737B7C", 8),
             label(2532.5, 906, "GOT IT", 31, white)]
    audio = [rect([0, 0, w, full_bottom], "#191E21"),
             *panel([360, 155, 2740, 1635], "AUDIO & MIDI"),
             label(415, 308, "ACTIVE AUDIO BACKEND", 31, white, "start")]
    for i, item in enumerate([
        "OUTPUT DEVICE", "OUTPUT CHANNELS", "EXTERNAL INPUT", "INPUT CHANNELS",
        "SAMPLE RATE", "BUFFER REQUEST", "MIDI INPUTS", "MIDI CHANNEL", "TEMPO",
    ]):
        y = 390 + i*90
        audio += [rect([395, y, 2705, y+78], glass, radius=8),
                  label(425, y+51, item, 30, white, "start"),
                  label(920, y+51, "CURRENT VALUE", 33, white, "start"),
                  label(2640, y+50, "▾", 30, white)]
    audio += [label(415, 1250, "PHASE · ACTUAL CALLBACK / LATENCY", 34, white, "start"),
              label(415, 1317, "WARNING OR ERROR", 30, white, "start")]
    for x, right, caption in [(405, 690, "REFRESH"), (2030, 2335, "CANCEL"),
                               (2375, 2690, "APPLY / DONE")]:
        audio += [rect([x, 1510, right, 1585], glass, "#737B7C", 8),
                  label((x+right)/2, 1561, caption, 31, white)]
    frames = [
        ("PRESET DRAWER · OPEN", upper_view(controls, expanded=True) + drawer(), full_bottom),
        ("MIDI LIST · IN PRESET DRAWER",
         upper_view(controls, expanded=True) + drawer(midi=True), full_bottom),
        ("FX BROWSER · SLOT 1", upper_view(controls, standalone=True, expanded=True) + fx, full_bottom),
        ("SETTINGS · FROM RAIL", upper_view(controls, expanded=True) + menu, full_bottom),
        ("MODULATION · TARGET-ANCHORED STUDIES", upper_view(controls) + modulation, compact_bottom),
        ("WHAT’S NEW · COMPACT MODAL", notes, compact_bottom),
        ("AUDIO & MIDI · STANDALONE MODAL", audio, full_bottom),
    ]
    out = []
    top = 0
    for title, drawing, height in frames:
        annotated = [*drawing, rect([0, height, w, height+55], white),
                     label(32, height+36, title, 26, align="start")]
        # Each example has its own origin, independent of its position in this sheet.
        out += section(title, annotated, f"translate(0 {top})")
        top += height + 55
    return svg("Pocket Instrument · runtime overlay drawings", top, out)


def artifacts():
    excluded, controls = placements()
    return {
        "controls.toml": manifest(excluded, controls),
        "compact.svg": svg("Pocket Instrument · compact plug-in", 1041, upper_view(controls)),
        "standalone.svg": svg("Pocket Instrument · compact standalone with FX", 1041,
                              upper_view(controls, standalone=True)),
        "lower.svg": lower(controls),
        "overlays.svg": overlays(controls),
    }


if __name__ == "__main__":
    stale = [name for name, expected in artifacts().items()
             if (DESIGN / name).read_text() != expected]
    if stale:
        sys.exit("Stale drawings or manifest: " + ", ".join(stale))
    print("450 placements, 155 mapped parameter IDs, 311 entries without parameter bindings")
    print("0 missing or duplicate snapshot entries; live REFRESH added; upper rectangles fit and clear")
