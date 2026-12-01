"""Write the checked source inventory from the test's catalogue dump."""
from pathlib import Path
import sys
import tomllib

design = Path(__file__).resolve().parent
text = Path(sys.argv[1]).read_text().split("BEGIN CA72 MANIFEST\n", 1)[1].split("END CA72 MANIFEST", 1)[0]
catalog = tomllib.loads(text)
assert len({entry["id"] for entry in catalog["controls"]}) == len(catalog["controls"])
(design / "controls.toml").write_text(text)
