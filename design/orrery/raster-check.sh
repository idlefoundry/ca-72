#!/usr/bin/env bash
# Rasterize and verify both viewport sizes, then crop 4K pixels without rescaling.
set -euo pipefail
out=${1:?provide the evidence directory}
for size in 4k default; do
    for vector in "$out/$size/"*.svg; do
        nice rsvg-convert "$vector" -o "${vector%.svg}.png"
    done
done

crop() {
    local view=$1 box=$2 name=$3
    nice magick "$out/4k/$view.png" -crop "$box" +repage "$out/crops/$name.png"
}
crop keys 1120x910+1550+166 aperture
crop keys 1320x890+80+166 oscillator-orbit
crop keys 680x370+3128+789 quality-and-phones
crop keys 700x300+470+1300 keybed-and-seam
crop hosted-compact 520x140+3300+1135 compact-rail
crop audio-midi-device-page-2 2220x160+1108+1284 device-pager
crop audio-midi-refresh-focus 500x140+442+1840 refresh
crop audio-midi-realtime-and-issue 1760x330+480+1450 read-only-status
crop keybed-released 310x820+510+1355 key-released
crop keybed-depressed 310x820+510+1355 key-depressed
nice magick "$out/4k/keys.png" "$out/4k/lfo-menu.png" -crop 3840x1050+0+1143 +repage \
    -append "$out/crops/lower-and-overlay-same-scale.png"

export PYTHONDONTWRITEBYTECODE=1
python - "$out" <<'PY'
from pathlib import Path
from struct import unpack
import sys
import xml.etree.ElementTree as ET

out = Path(sys.argv[1])
first, second = [sorted((out/size).glob("*.svg")) for size in ("4k", "default")]
assert [p.name for p in first] == [p.name for p in second]
for a,b in zip(first,second,strict=True):
    va,vb = [ET.parse(p).getroot().attrib for p in (a,b)]
    assert va["viewBox"] == vb["viewBox"], a.name
    assert a.read_bytes().split(b"<defs>",1)[1] == b.read_bytes().split(b"<defs>",1)[1], a.name
    for p,v,w in [(a,va,3840),(b,vb,1380)]:
        with p.with_suffix(".png").open("rb") as f:
            h = f.read(24)
        assert h.startswith(b"\x89PNG\r\n\x1a\n"), p
        assert unpack(">II",h[16:24]) == (w,int(v["height"])), p
assert (out/"crops/key-released.png").read_bytes() != (out/"crops/key-depressed.png").read_bytes()
print(f"{len(first)} raster pairs, matching vector placement and verified pixel dimensions")
print("4K key travel crops differ, lower and overlay crops share full-panel scale")
PY
