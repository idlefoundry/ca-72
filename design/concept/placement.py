"""Connect the Stage 1 drawings to the editor's source-derived inventory."""
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = tomllib.loads((ROOT / "design/controls.toml").read_text())["controls"]
SOURCE = {control["id"]: control for control in INVENTORY}
STOCK_WIDTH = 3108
W, H = 1500, 765
RAIL_TOP = 658
LOWER_TOP = 1054
LOWER_BOTTOM = 1775

# Coordinates are in concept units; the source hit rectangles live in controls.toml.
ALIASES = {"bypass": "power", "phones_jack": "phones", "overload_lamp": "overload"}
EXTRA_UPPER = {
    "osc1_shape_mod": ("oscillators", 456, 280, "MOD", (35,19)),
    "osc2_shape_mod": ("oscillators", 456, 430, "MOD", (35,19)),
    "osc3_shape_mod": ("oscillators", 456, 581, "MOD", (35,19)),
    "osc2_timed": ("oscillators", 296, 430, "TIMED", (43,19)),
    "osc3_timed": ("oscillators", 296, 581, "TIMED", (43,19)),
    "filter_mode": ("filter", 1001, 312, "MODE", (55,52)),
    "filter_poles": ("filter", 853, 312, "POLES", (55,52)),
    "quality": ("output", 1364, 420, "QUALITY", (37,42)),
    "quality_indicator": ("output", 1442, 420, "", (60,60)),
    "retrigger": ("performance", 163, 460, "RETRIGGER", (51,23)),
    "note_priority": ("performance", 76, 462, "PRIORITY", (45,23)),
    "velocity_jack": ("performance", 38, 482, "", (19,19)),
    **{f"velocity_lamp.{i+1}": ("performance", 63+i*12, 484, "", (7,7))
       for i in range(10)},
}
RAIL_TEXT = {"name": "INIT PATCH", "prev": "‹", "next": "›", "star": "FAV", "settings": "SET"}
FACILITY = {"display": "readout", "switch": "rocker", "tab": "button", "field": "readout",
            "row": "readout", "dismiss": "button"}


def fixture(c, pos, hit, label=None, **extras):
    kind = FACILITY.get(c["kind"], c["kind"])
    label = c["label"] if label is None else label
    return dict(c, id=c["id"], element="control."+c["id"], pos=list(pos), hit=list(hit),
                label=label, kind=kind, sample=.5, dial="ten", **extras)


def upper_controls():
    previous = json.loads((ROOT / "design/upper-placement.json").read_text())
    result = []
    for old in previous:
        id = ALIASES.get(old["id"], old["id"])
        if id not in SOURCE or old["surface"] == "utility":
            continue
        c = dict(old, id=id, element="control."+id)
        if id == "power_lamp":
            c["pos"] = [1393,481]
        elif id.startswith("filter_") and c["kind"] == "knob":
            c["pos"] = [c["pos"][0],430]
        elif id in ("pitch_wheel", "mod_wheel"):
            c["pos"] = [c["pos"][0],552]
        elif id == "osc3_control":
            c["pos"] = [376,580]
            c["label"] = "OSC 3 KYBD"
        elif id == "osc3_frequency":
            c["pos"] = [376,514]
        elif id == "feedback":
            c["pos"] = [1238,540]
        result.append(c)
    for id,(section,x,y,label,hit) in EXTRA_UPPER.items():
        c = fixture(SOURCE[id], (x,y), hit, label)
        c["surface"] = section
        if id in ("filter_mode","filter_poles"):
            c["radius"] = 15
            c["states"] = [s.split(": ",1)[-1] for s in SOURCE[id]["states"]]
            c["states"] = ["LP","BP","HP","N"] if id=="filter_mode" else [str(i) for i in range(1,5)]
        if id.startswith("velocity_lamp"):
            c["radius"] = 3.4
            c["sample"] = .8 if int(id.split(".")[-1]) < 7 else 0
        result.append(c)
    for c in INVENTORY:
        if c["surface"] != "rail":
            continue
        left,top,right,bottom = c["hit"]
        x = 22 + c["pos"][0] * 1456/STOCK_WIDTH
        key = c["id"].split(".")[-1]
        f = fixture(c,(x,700),((right-left)*1456/STOCK_WIDTH,42),
                    RAIL_TEXT.get(key,key.upper()))
        f["sample"] = f["label"] if key=="name" else 0
        f["rail"] = True
        result.append(f)
    result.append(fixture(SOURCE["resize_grip"],(1456,742),(25,25),""))
    return result


def upper_set():
    return {c["id"] for c in upper_controls()}
