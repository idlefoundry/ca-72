"""Verify the concept inventory, source routes and rendered placement."""
import argparse
import json
from collections import Counter
from pathlib import Path
import re
import subprocess
import tomllib

from source import DEFAULT, H, W, BAY, EDITOR, PREFS, constant, prefs_positions


def compare_manifest(candidate, expected):
    def read(path):
        doc = tomllib.loads(path.read_text())
        return doc["controls"], doc["excluded"]

    rows, excluded = read(candidate)
    reference, expected_excluded = read(expected)
    expected_ids = {row["id"]: row for row in reference}
    missing = expected_ids.keys() - {row["id"] for row in rows}
    extra = {row["id"] for row in rows} - expected_ids.keys()
    counters = (Counter(row[key] for row in rows) for key in ("id", "element"))
    duplicates = [key for counter in counters for key, count in counter.items() if count > 1]
    duplicate_params = [p for p, n in Counter(p for row in rows for p in row["param"]).items() if n > 1]
    unbound = [row["id"] for row in rows if row["id"] in expected_ids and row != expected_ids[row["id"]]]
    print(f"{len(rows)} records; {len(missing)} missing, {len(extra)} extra, "
          f"{len(duplicates) + len(duplicate_params)} duplicate, {len(unbound)} unmapped")
    assert excluded == expected_excluded
    return missing, extra, duplicates + duplicate_params, unbound


def route_source(ca74, ca74_art, ca74_editor, kit_lib, kit_runtime):
    for name, prefs, editor, focus in (("CA-72", PREFS, EDITOR, "f if f == ROWS"),
                                      ("CA-74", ca74, ca74_editor, "8")):
        for token in ("dialog.press(x, y)", "dialog.key(k)"):
            assert token in editor, (name, token)
        for token in ("X + 45.0..X + 330.0", "BUTTON_Y..BUTTON_Y + 75.0",
                      "if x < left + width / 2.0 { -10 } else { 10 }",
                      "Key::PageDown => menu.move_by(10)", "Key::PageUp => menu.move_by(-10)",
                      "event.state != KeyState::Down", "format!(\"{phase}   {actual}\")",
                      "actual callback", "buffer duration", "ordinary priority"):
            assert token in prefs, (name, token)
        assert re.search(rf"Key::Enter => match self\.focus \{{\s*{focus} => \{{"
                         r"\s*self.local_error = self.app.refresh\(\).err\(\);", prefs)
        assert re.search(r"if \(X \+ 45.0\.\.X \+ 330.0\).contains\(&x\) \{"
                         r"\s*self.local_error = self.app.refresh\(\).err\(\);", prefs)
        assert re.search(r"Key::Character\(ref text\) if text == \" \" => self.open_menu", prefs)
        print(f"{name}: modal pointer and focused Enter reach refresh, Space only opens row menus; "
              "paging uses ten choices; device status reports actual callback and priority")
    assert "self.submit(Command::Refresh)" in kit_lib
    assert "last_poll = Instant::now() - Duration::from_secs(2);" in kit_runtime.split("Some(Command::Refresh)")[1].split("}")[0]
    print("Locked plugin-kit: Refresh submits Command::Refresh and advances the discovery polling deadline")
    print("CA-72 Refresh layout bounds", prefs_positions()["refresh"])
    assert "let (x, y) = laid_out(x, y, self.zoom());" in ca74
    assert "const ZOOM: f64 = 0.9 * art::W / WIDTH;" in ca74
    y, width, height = (constant(ca74, n) for n in ("Y", "WIDTH", "HEIGHT"))
    face_width = constant(ca74_art, "PW") * constant(ca74_art, "K")
    x = (face_width - width) / 2
    zoom = min(.9*face_width/width, (constant(ca74_art, "PH") *
                                   constant(ca74_art, "K") - y - 16) / height)
    wx = lambda value: face_width/2 + (value-face_width/2)*zoom
    wy = lambda value: y + (value-y)*zoom
    bottom = y + height - 125
    print("CA-74 logical Refresh", [x+45,bottom,x+330,bottom+75], "stock face",
          [round(n,3) for n in (wx(x+45), wy(bottom), wx(x+330), wy(bottom+75))])
    l,t,r,b = prefs_positions()["refresh"]
    scale = DEFAULT / W
    def refresh_hit(x, y):
        return l <= x / scale < r and t <= y / scale < b
    assert refresh_hit((l+r)/2*scale, (t+b)/2*scale)
    assert not refresh_hit((l+r)/2*scale, (b+.25)*scale)
    assert not refresh_hit((r+.25)*scale, (t+b)/2*scale)
    for token in ("self.motion.coil == 1.0", "self.keep_settings(Change::NoteRead)",
                  "if !self.expanded() && y >= DRAWER_TOP", "self.playing.key(k, allowed)",
                  "MouseEvent::WheelScrolled", "self.knob_key(k)", "self.browser.key(k",
                  "self.fx_view.list_key(k)", "self.learning.list_key(k", "self.context_menu()"):
        assert token in EDITOR, token
    keyed = EDITOR.split("fn keyed(&mut self", 1)[1].split("\n    }", 1)[0]
    assert "ultra_note" not in keyed
    print("CA-72 ULTRA: explicit left-press dismissal, no dedicated keyboard dismissal branch; "
          "viewports:", (0, 0, W, BAY), (0, 0, W, H))
    print("Representative picker footer", prefs_positions()["menu_previous"],
          prefs_positions()["menu_next"])


def magick(*args, allowed=(0,)):
    result = subprocess.run(["magick", *map(str, args)], capture_output=True, text=True)
    if result.returncode not in allowed:
        raise RuntimeError(result.stderr)
    return result.stdout.strip() or result.stderr.strip()


def render_geometry(output):
    for svg in sorted(output.glob("*-default.svg")):
        native = svg.with_name(svg.name.replace("-default.svg", "-4k-placement.svg"))
        head, body = svg.read_text().split("\n", 1)
        native_head, native_body = native.read_text().split("\n", 1)
        assert body == native_body, svg.name
        heights = [int(re.search(r'height="(\d+)"', header)[1]) for header in (head, native_head)]
        default, large = svg.with_suffix(".png"), native.with_suffix(".png")
        logical = f"{DEFAULT}x{heights[0]}"
        assert magick("identify", "-format", "%wx%h", default) == logical
        assert magick("identify", "-format", "%wx%h", large) == f"3840x{heights[1]}"
        # Independently sampled raster. Resizing here is for comparison only.
        metric = magick("compare", "-metric", "MAE", default, "(", large, "-filter", "Lanczos",
                        "-resize", logical+"!", ")", "null:", allowed=(0, 1))
        mae = float(re.search(r"\(([0-9.e+-]+)\)", metric)[1])*255
        assert mae < 5, (svg.name, mae)
        print(f"{svg.stem}: {logical}, 3840x{heights[1]}, identical vector geometry, "
              f"mean absolute raster delta {mae:.3f}/255")

    hero = output / "03-global-4k-placement.png"
    for name, bounds in {
        "star-filter": (1790,130,2605,355), "vca-route": (1840,558,2585,916),
        "dormant-jacks": (23,1214,369,1480), "display": (1005,1234,2290,1495),
    }.items():
        l,t,r,b = (round(value * 3840/W) for value in bounds)
        magick(hero, "-crop", f"{r-l}x{b-t}+{l}+{t}", "+repage", output/f"crop-{name}.png")
    magick(output/"14-hardware-study-4k-placement.png", "-crop", "1740x330+2040+1010",
           "+repage", output/"crop-key-travel.png")
    magick(output/"08-audio-picker-1-4k-placement.png", "-crop", "2864x240+480+1740",
           "+repage", output/"crop-refresh-and-paging.png")
    for page in ("global", "keys", "lfo", "exp"):
        for suffix, width in (("default", DEFAULT), ("4k-placement", 3840)):
            y0 = round(BAY * width / W)
            lower = f"{width}x{round(H*width/W)-y0}+0+{y0}"
            mask = output/f"03-{page}-overlay-delta-{suffix}.png"
            magick(output/f"03-{page}-base-{suffix}.png", output/f"03-{page}-{suffix}.png",
                   "-compose", "difference", "-composite", "-crop", lower, "+repage", mask)
            visible = magick(mask, "-colorspace", "Gray", "-threshold", "0", "-trim",
                             "-format", "%@", "info:")
            assert visible and not visible.startswith("0x0"), page
            print(f"Lower {page} {suffix}: overlay changes pixels in {visible}, region origin y={y0}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    out = args.output
    if args.source_only:
        assert not any(compare_manifest(args.manifest, out/"controls.toml"))
        empty = out/"empty-controls.toml"
        exclusions = tomllib.loads(args.manifest.read_text())["excluded"]
        empty.write_text("controls = []\n[excluded]\n" +
                         "".join(f"{key} = {json.dumps(value)}\n" for key, value in exclusions.items()))
        missing, *_ = compare_manifest(empty, out/"controls.toml")
        assert len(missing) == 457 and "standalone_settings.refresh" in missing
        assert "notices.ultra_notice_dismiss" in missing
        route_source(*((out / file).read_text() for file in (
            "ca74-standalone-settings.rs", "ca74-art.rs", "ca74-editor.rs",
            "kit-standalone.rs", "kit-runtime.rs")))
    else:
        render_geometry(out)


if __name__ == "__main__":
    main()
