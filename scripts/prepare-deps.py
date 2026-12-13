#!/usr/bin/env python3
"""Stage the shared native sources and apply only CA-72's downstream changes."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
THIRD = ROOT / "third_party"
DEST = THIRD / "kit"


def kit_sources():
    # Cargo can resolve the explicit [lib] paths before the sources exist. Use
    # the exact checkout it selected for softbuffer, including in offline builds.
    meta = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--format-version", "1", "--locked"], cwd=ROOT
    ))
    (package,) = (p for p in meta["packages"] if p["name"] == "softbuffer")
    if not (package["source"] or "").startswith("git+https://github.com/idlefoundry/plugin-kit?rev="):
        raise SystemExit("Expected softbuffer from the pinned plugin-kit checkout")
    (learn,) = (p for p in meta["packages"] if p["name"] == "plugin-kit-learn")
    if learn["source"] != package["source"]:
        raise SystemExit("Keep the window and MIDI Learn sources at the same plugin-kit revision")
    return Path(package["manifest_path"]).parents[1]


def main():
    sources = kit_sources()
    # Work on a private copy. Never patch Cargo's checkout or replace a working
    # tree when a hunk fails to apply after a pin change.
    with tempfile.TemporaryDirectory(dir=THIRD) as work:
        stage = Path(work) / "kit"
        for path in ["nih-plug/src", "nih-plug/nih_plug_derive/src",
                     "nih-plug/nih_plug_derive/tests", "baseview/src", "baseview/tests",
                     "clap-wrapper", "clap", "AudioUnitSDK"]:
            shutil.copytree(sources / path, stage / path)
        shutil.copy2(sources / "baseview/.rustfmt.toml", stage / "baseview")
        # Git for Windows can use CRLF in the checkout. Apply LF patches to
        # the same bytes on all three systems, independent of core.autocrlf.
        for rust in stage.rglob("*.rs"):
            data = rust.read_bytes()
            if b"\r\n" in data:
                rust.write_bytes(data.replace(b"\r\n", b"\n"))
        patches = sorted((THIRD / "patches").glob("*.patch"))
        subprocess.run(
            ["git", "-c", "core.autocrlf=false", "apply",
             "--directory=" + stage.relative_to(ROOT).as_posix(), *patches],
            cwd=ROOT, check=True, stdin=subprocess.DEVNULL,
        )
        if DEST.exists():
            DEST.rename(Path(work) / "previous")
        try:
            stage.rename(DEST)
        except OSError:
            if (Path(work) / "previous").exists():
                (Path(work) / "previous").rename(DEST)
            raise


if __name__ == "__main__":
    main()
