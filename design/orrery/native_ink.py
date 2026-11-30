#!/usr/bin/env python3
"""Build the permanent 6144px paint mask and compositor-only upper dial ink."""
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree as ET

from draw import DESIGN, FULL, LEGENDS, SURFACES, W, Drawing, dial


def dynamic_dial(id):
    return id.endswith(("_waveform", "_frequency"))


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    ns = "http://www.w3.org/2000/svg"
    ET.register_namespace("", ns)
    artwork = ET.parse(DESIGN / "pack/art/panel.svg").getroot()
    permanent = Drawing()
    permanent.add(ET.tostring(artwork.find(f"{{{ns}}}g[@id='routing-ink']"), encoding="unicode"))
    for legend in LEGENDS:
        permanent.text(legend["text"], *legend["at"])
    permanent.text("CA-72", 585.5, 54, 37, "#221a14")
    permanent.text("IDLE FOUNDRY", 585.5, 87, 12, "#221a14")
    for row in SURFACES["upper"]:
        if row["kind"] in {"knob", "selector"} and not dynamic_dial(row["id"]):
            dial(permanent, row)
    width = 6144
    svg = out / "face-ink.svg"
    svg.write_text(permanent.vector(width, round(width * FULL / W)))
    subprocess.run(["rsvg-convert", str(svg), "-o", str(out / "face-ink.png")], check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
