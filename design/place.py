"""Place a fresh source inventory in the concept, preserving each source target."""
import json
from pathlib import Path
import sys
import tomllib

design = Path(__file__).resolve().parent
spec = json.loads((design / "spec.json").read_text())
dump = Path(sys.argv[1]).read_text().split("BEGIN INVENTORY\n")[1].split("END INVENTORY")[0]
source = tomllib.loads(dump)
positions = spec["positions"]
assert set(positions) == {entry["id"] for entry in source["controls"]}
lines = ["[excluded]"]
for key, value in source["excluded"].items():
    lines.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
for entry in source["controls"]:
    x, y = positions[entry["id"]]
    sx, sy = entry["pos"]
    l, t, r, b = entry["hit"]
    entry["pos"] = [x, y]
    entry["hit"] = [l - sx + x, t - sy + y, r - sx + x, b - sy + y]
    lines.append("\n[[controls]]")
    for key, value in entry.items():
        lines.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
(design / "controls.toml").write_text("\n".join(lines) + "\n")
