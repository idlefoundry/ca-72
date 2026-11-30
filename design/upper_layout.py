"""Shared geometry and legends for the Atomic Utility upper proof and material study."""
import math

WIDTH, HEIGHT = 3108, 1010
BAYS = (
    (56, 821, "01 SOURCES"),
    (839, 1409, "02 MIXER"),
    (1427, 2085, "03 FILTER"),
    (2103, 2611, "04 AMPLIFIER"),
    (2629, 3052, "05 OUTPUT"),
)
HEADER_CENTRE = (148 + 203) / 2
HEADER_SIZE = 46
KEY_CAP = (68, 26)
KEY_RECESS = (72, 32)
DIVIDERS = (
    ((79, 437), (795, 437)), ((79, 626), (795, 626)),
    ((863, 507), (1385, 507)), ((1449, 449), (2063, 449)),
    ((2128, 449), (2585, 449)),
)
RETURN = ((2555, 764), (2555, 803), (1123, 803), (1123, 769))
RETURN_ARROW = (((1111, 783), RETURN[-1]), (RETURN[-1], (1135, 783)))
KEY_CONTROL = ((1522, 766), (1570, 784), (1950, 784), (1950, 766))
FACE_LEGENDS = (
    (1554, 55, 57, "ATOMIC UTILITY ’58", "teal"),
    (2828, 53, 42, "CA-72", "teal"),
    (123, 343, 22, "OSC 1", "ink"),
    (123, 525, 22, "OSC 2", "ink"),
    (117, 650, 22, "OSC 3", "ink"),
    (1829, 472, 21, "FILTER CONTOUR", "teal"),
    (2357, 472, 21, "LOUDNESS CONTOUR", "teal"),
    (2340, 782, 23, "PER-VOICE FEEDBACK RETURN", "red"),
    (1485, 853, 25, "SETUP", "teal"),
)
SETUP_IDS = ("tune", "glide", "mod_mix", "osc_mod", "a440", "quality",
             "quality_indicator", "power_lamp", "power")


def legend(control):
    """Return the visible face legend at its cap-box centre in cabinet units."""
    x, y = control["pos"]
    _, top, _, bottom = control["hit"]
    identifier = control["id"]
    kind = control["kind"]
    label = control["label"].upper()
    size = 25
    if identifier in SETUP_IDS:
        label = {"mod_mix": "MOD MIX", "osc_mod": "OSC MOD",
                 "quality_indicator": "QUALITY WINDOW"}.get(identifier, label)
        return x, 976, label, size
    if identifier == "feedback":
        return 2492, y, label, size
    if identifier == "osc3_control":
        return x, 786, "OSC CTRL", 19
    if identifier in {"noise_volume", "ext_volume"}:
        return x, y - 62, "NOISE LEVEL" if identifier == "noise_volume" else label, size
    if identifier in {"osc1_volume", "osc2_volume", "osc3_volume"}:
        return x, y - 68, label, size
    if identifier == "noise_type":
        return x, 269, label, size
    if kind == "meter":
        return x, bottom + 23, label, 22
    if kind == "selector":
        return x, y - 66 if identifier.startswith("osc") else top - 17, label, size
    if kind == "button":
        return x, y, label, 21
    if kind in {"lamp", "jack"}:
        size = 22
    return x, bottom + 15, label, size


def meter_marks(x, y, w, h):
    """Dial centre, graduation lines and a continuous red headroom arc."""
    pivot = (x, y + h * .32)
    radius = min(w * .54, h * .73)

    def point(i, inset=0):
        angle = math.radians(145 - 110 * i / 10)
        return (pivot[0] + (radius - inset) * math.cos(angle),
                pivot[1] - (radius - inset) * math.sin(angle))

    ticks = [(point(i, 11 if i % 5 == 0 else 6), point(i)) for i in range(11)]
    headroom = [point(7.5 + i / 4, -5) for i in range(11)]
    return pivot, ticks, headroom, point(3.5, 6)
