"""Shared Linux installer payload for tests that do not build the binaries."""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent.parent


def stage_standalone_payload(payload):
    payload.mkdir()
    for source, name in (
        ("scripts/installer/install.sh", "install.sh"),
        ("scripts/standalone/CA-72.desktop", "CA-72.desktop"),
        ("scripts/standalone/com.idlefoundry.ca72.png", "com.idlefoundry.ca72.png"),
        ("LICENSE", "LICENSE.txt"),
        ("THIRD-PARTY-NOTICES.txt", "THIRD-PARTY-NOTICES.txt"),
    ):
        shutil.copyfile(ROOT / source, payload / name)
    for name in ("ca72-standalone", "ca72-mcp", "ca72-fx-helper"):
        (payload / name).write_text("fixture\n")
