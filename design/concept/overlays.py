"""Themed compositions of the editor's menus, browser states and dialogs."""
from draw import AMBER, DARK, EDGE, HEIGHT, IVORY, WIDTH, box, dot, line, text

GLASS = "#211b15"
MODULATION = "#adcbfa"
TRAY = "#283957"
SELECTED = "#2251ac"
DIM = "#acbaba"


def panel(x, y, w, h, title):
    return [
        box(x + 9, y + 12, w, h, "#10171be0", radius=9),
        box(x, y, w, h, TRAY, EDGE, 9),
        text(x + 36, y + 39, title, 36, IVORY, left=True),
        line(x + 25, y + 73, x + w - 25, y + 73),
    ]


def action(x, y, w, label):
    return [box(x, y, w, 58, DARK, EDGE, 5), text(x + w/2, y + 29, label, 30, IVORY)]


def field(x, y, w, value):
    return [box(x, y, w, 57, GLASS, EDGE, 5), text(x + 17, y + 28, value, 31, AMBER, left=True)]


def dialog(title, x, y, w, h):
    return [box(0, -200, WIDTH, HEIGHT + 200, "#11171a9b"), *panel(x, y, w, h, title)]


def menu(title, x, y, col_width, columns):
    """A column contains labelled groups of editor options in their displayed order."""
    count = max(sum(len(options) + 1 for _, options in col) for col in columns)
    marks = panel(x, y, len(columns) * col_width, 108 + count * 46, title)
    for i, col in enumerate(columns):
        left = x + i * col_width
        yy = y + 104
        if i:
            marks.append(line(left, y + 86, left, y + 97 + count * 46))
        for group, options in col:
            marks.append(text(left + 31, yy, group, 29, MODULATION, left=True))
            yy += 46
            for option in options:
                checked = option.startswith("✓ ")
                if checked:
                    marks.append(box(left + 22, yy - 21, col_width - 44, 42, SELECTED, radius=4))
                marks.append(text(left + 44, yy, option, 31, AMBER if checked else IVORY, left=True))
                yy += 46
    return marks


def settings():
    return menu("SETTINGS", 1610, 1018, 480, [
        [("LOOK", ["Realistic", "Classic", "✓ Marble Run"]),
         ("LETTERING", ["✓ Standard", "Large"]), ("TICKS & TITLES", ["✓ Standard", "Quiet"])],
        [("FREQUENCY DIALS", ["✓ Semitones", "Hardware"]),
         ("WINDOW", ["Size…", "What’s new…", "Hover cables: On"]),
         ("MOD WHEEL SOURCE", ["Choose source…"])],
        [("MPE", ["Input & timbre…"]), ("STANDALONE", ["Audio & MIDI…"]),
         ("AGENTS", ["Allow", "✓ Off", "Copy setup: Claude Code", "Copy setup: JSON"])],
    ])


def mpe_settings():
    return menu("MPE", 2280, 1018, 760, [
        [("MPE INPUT", ["✓ Auto", "Lower zone", "Off"]),
         ("TIMBRE REST", ["✓ Centered on 64", "From 0", "From the note’s start"])],
    ])


def wheel_settings():
    return menu("MOD WHEEL SOURCE", 2230, 1018, 810, [
        [("SOURCE", ["✓ CC 1 · Mod wheel", "CC 2 · Breath", "CC 4 · Foot control",
                    "CC 11 · Expression", "Other CC…"])],
    ])


def window_settings():
    return menu("WINDOW SIZE", 2360, 1018, 680, [
        [("SIZE", ["75%", "✓ 100%", "125%", "150%", "200%", "Fit this screen"])],
    ])


def quality_menu():
    return menu("QUALITY", 2288, 754, 595, [
        [("INDICATOR", ["✓ Show", "Hide"])],
    ])


def update_notice():
    return [*dialog("UPDATE AVAILABLE", 2335, 1272, 729, 500),
            text(2386, 1385, "A newer version is available.", 31, IVORY, left=True),
            *action(2386, 1472, 340, "View release…")]


def waveform():
    return menu("OSC 2 WAVEFORM", 700, 375, 630, [
        [("WAVEFORM", ["✓ Stepped", "Continuous"]),
         ("MIDI LEARN", ["Learn", "MIDI Learn list…"])],
    ])


def cutoff_menu():
    return menu("CUTOFF", 1652, 210, 750, [
        [("VALUE", ["Enter precise value…"]), ("MIDI LEARN", ["Learn", "MIDI Learn list…"]),
         ("MODULATION", ["LFO 1 · Depth…", "Remove LFO 1", "Assign source…"])],
    ])


def modulation(control_by_id):
    sx, sy = control_by_id["lfo1_level"]["pos"]
    tx, ty = control_by_id["cutoff"]["pos"]
    return [
        f'<path d="M{sx} {sy} C{sx+60} {sy-160},1458 1580,1458 1450 '
        f'L1458 {ty+44} Q1458 {ty}, {tx-61} {ty}" fill="none" stroke="#131e27" stroke-width="11"/>',
        f'<path d="M{sx} {sy} C{sx+60} {sy-160},1458 1580,1458 1450 '
        f'L1458 {ty+44} Q1458 {ty}, {tx-61} {ty}" fill="none" stroke="{MODULATION}" stroke-width="4"/>',
        dot(sx, sy, 15, MODULATION, "#18232b"),
        f'<circle cx="{tx}" cy="{ty}" r="60" fill="none" stroke="{MODULATION}" stroke-width="4"/>',
        *panel(1678, 204, 625, 250, "CUTOFF · LFO 1"),
        text(1710, 317, "Start depth", 31, IVORY, left=True),
        *field(1960, 288, 300, "+25 %"),
        *action(1710, 369, 260, "Remove"),
        text(2010, 398, "Enter to apply", 28, DIM, left=True),
    ]


def preset_edit(delete=False):
    x, y, w, h = 2335, 1272, 729, 500
    title = "DELETE BLUE CHUTE?" if delete else "SAVE AS"
    marks = dialog(title, x, y, w, h)
    if delete:
        marks.extend([
            text(x+31, y+120, "Blue Chute · Yours", 33, IVORY, left=True),
            text(x+31, y+187, "Enter: Delete    Esc: Keep", 31, AMBER, left=True),
        ])
    else:
        marks.extend([
            text(x+32, y+106, "NAME", 29, MODULATION, left=True),
            *field(x+32, y+133, w-64, "Blue Chute II"),
            text(x+32, y+234, "TAGS", 29, MODULATION, left=True),
            *field(x+32, y+260, w-64, "pad warm"),
            text(x+32, y+367, "Enter: Save    Esc: Cancel", 31, AMBER, left=True),
        ])
    return marks


def fx_browser(parameters=False):
    x, y, w = 401, 1170, 1500
    marks = panel(x, y, w, 580, "HALL · PARAMETERS" if parameters else "CHOOSE EFFECT")
    marks.extend(field(x+28, y+100, 600, "Find: mix" if parameters else "Find: hall"))
    header = "All    Pinned" if parameters else "Name    Maker    Type    Recent"
    marks.append(text(x+720, y+130, header, 32, MODULATION, left=True))
    rows = ([("Mix", "42 %", "PINNED"), ("Pre-delay", "25 ms", "PIN"),
             ("Decay", "2.8 s", "PIN"), ("Tone", "54 %", "PIN")]
            if parameters else [("Hall", "Reverb", "CLAP"), ("Small Hall", "Reverb", "VST3"),
                                ("Hall Echo", "Delay", "CLAP")])
    for i, (name, kind, detail) in enumerate(rows):
        yy = y + 222 + i * 77
        if i == 0:
            marks.append(box(x+26, yy-28, w-52, 56, SELECTED, radius=4))
        for dx, value in [(52, name), (800, kind), (1185, detail)]:
            marks.append(text(x+dx, yy, value, 35, AMBER if i == 0 else IVORY, left=True))
    return marks


def audio_dialog():
    x, y, w = 570, 485, 1950
    marks = dialog("AUDIO & MIDI", x, y, w, 1035)
    rows = [
        ("Output device", "Built-in Audio"), ("Output channels", "1–2"),
        ("External input", "None"), ("Input channels", "Input is disabled"),
        ("Sample rate", "48000 Hz"), ("Buffer request", "256 frames"),
        ("MIDI inputs", "USB Keyboard"), ("MIDI channel", "All"),
        ("Tempo", "120 BPM"),
    ]
    for i, (label, value) in enumerate(rows):
        yy = y + 104 + i * 86
        marks.append(text(x+42, yy+28, label, 35, IVORY, left=True))
        marks.extend(field(x+700, yy, 1175, f"{value}     ▾"))
    marks.extend(action(x+1285, y+918, 265, "Cancel"))
    marks.extend(action(x+1580, y+918, 265, "Apply"))
    return marks


def release_notes():
    x, y, w = 640, 476, 1828
    marks = dialog("WHAT’S NEW", x, y, w, 792)
    marks.extend([
        text(x+46, y+136, "RELEASE NOTES", 32, MODULATION, left=True),
        text(x+46, y+244, "Oscillator timing", 43, IVORY, left=True),
        text(x+46, y+324, "Sync oscillators 2 and 3 to note divisions at LO range.", 35, DIM, left=True),
        text(x+46, y+448, "Performance and routing", 43, IVORY, left=True),
        text(x+46, y+528, "Assign modulation from an LFO, a macro or velocity.", 35, DIM, left=True),
        box(x+w-31, y+104, 8, 500, DARK, radius=3),
        box(x+w-31, y+104, 8, 139, EDGE, radius=3),
        *action(x+w-348, y+676, 281, "Close"),
    ])
    return marks


def audio_error():
    x, y, w = 740, 626, 1628
    return [
        *dialog("AUDIO DEVICE UNAVAILABLE", x, y, w, 472),
        text(x+43, y+150, "The selected output device could not be opened.", 38, IVORY, left=True),
        text(x+43, y+241, "Reconnect the device or choose a different output in Audio & MIDI.", 34, DIM, left=True),
        *action(x+w-391, y+344, 319, "Close"),
    ]


def lfo():
    return menu("LFO 1", 1020, 1120, 650, [
        [("EDGES", ["✓ Soft", "Sharp"]),
         ("COLOR", ["✓ Amber", "Green", "Blue", "White"])],
    ])



def lfo_waveform():
    return menu("LFO 1 WAVEFORM", 690, 1280, 650, [
        [("WAVEFORM", ["✓ Stepped", "Continuous", "Reverse"])],
    ])
