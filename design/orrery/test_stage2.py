#!/usr/bin/env python3
"""Unit tests for CA-72 Brass Orrery Stage 2 layout, manifest, atlases, and seam audit."""

import json
from math import hypot
from pathlib import Path
import sys
import tomllib
import unittest

import numpy as np
from PIL import Image

ORRERY_DIR = Path(__file__).resolve().parent
REPO_ROOT = ORRERY_DIR.parents[1]
PACK_DIR = REPO_ROOT / "crates/ca72-panel/assets/orrery-3d"

sys.path.insert(0, str(ORRERY_DIR))
import layout  # noqa: E402
from calibrate_stage2 import measure_quiet_steel_patch, verify_cell_borders  # noqa: E402


class TestBrassOrreryStage2(unittest.TestCase):
    def test_layout_bounds_and_clearances(self):
        layout.verify_layout()
        layout.verify_caption_flange_clearance()
        layout.verify_osc3_frequency_clearance()

    def test_static_ink_excludes_dynamic_text(self):
        static_texts = {m[1] for m in layout.STATIC_INK if m[0] == "text"}
        dynamic_texts = {m[1] for m in layout.DYNAMIC_INK if m[0] == "text"}
        for dyn in ("CA-72", "MONO", "OFF", "4", "0 %", "−", "+"):
            self.assertIn(dyn, dynamic_texts)
            self.assertNotIn(dyn, static_texts)
        self.assertIn("OSC 3", static_texts)
        self.assertIn("CONTROL", static_texts)
        self.assertNotIn("OSC 3 CONTROL", static_texts)

    def test_manifest_matches_controls_toml(self):
        manifest = json.loads((PACK_DIR / "manifest.json").read_text())
        toml_data = tomllib.loads((REPO_ROOT / "design/controls.toml").read_text())
        toml_controls = toml_data["controls"]

        self.assertEqual(manifest["face"]["w"], 3840)
        self.assertEqual(manifest["face"]["h"], 2480)
        self.assertAlmostEqual(manifest["scale_k"], 1.6, places=6)
        self.assertEqual(len(manifest["controls"]), len(toml_controls))
        self.assertEqual(len(manifest["controls"]), 64)
        self.assertEqual(len(manifest["atlases"]), 16)

        toml_by_id = {c["id"]: c for c in toml_controls}
        seen = set()
        for mc in manifest["controls"]:
            cid = mc["id"]
            self.assertNotIn(cid, seen)
            seen.add(cid)
            tc = toml_by_id[cid]
            self.assertEqual(mc["kind"], tc["kind"])
            self.assertEqual(mc["surface"], tc["surface"])
            self.assertEqual(mc["element"], tc["element"])
            self.assertEqual(mc["param"], tc.get("param"))
            self.assertEqual(mc["operates"], tc.get("operates"))
            self.assertEqual(mc["states"], tc["states"])
            if mc["atlas"] is not None:
                self.assertIn(mc["atlas"], manifest["atlases"])

    def test_all_calibrated_atlases_zero_border_alpha(self):
        manifest = json.loads((PACK_DIR / "manifest.json").read_text())
        for name, spec in manifest["atlases"].items():
            path = PACK_DIR / spec["file"]
            self.assertTrue(path.exists(), f"Missing atlas {path}")
            img = np.array(Image.open(path).convert("RGBA"))
            cw, ch = int(spec["cell_w"]), int(spec["cell_h"])
            cols, rows, frames = int(spec["cols"]), int(spec["rows"]), int(spec["frames"])
            self.assertEqual(img.shape, (rows * ch, cols * cw, 4), name)
            for i in range(frames):
                r_idx, c_idx = divmod(i, cols)
                cell = img[r_idx * ch : (r_idx + 1) * ch, c_idx * cw : (c_idx + 1) * cw]
                bmax = verify_cell_borders(cell)
                self.assertEqual(bmax, 0, f"{name} frame {i} has non-zero border alpha {bmax}")
                # Also verify the sprite actually contains opaque hardware pixels.
                self.assertGreater(int((cell[:, :, 3] >= 240).sum()), 100, f"{name} frame {i} looks empty")

    def test_backdrop_4k_and_single_light_continuity(self):
        face_path = PACK_DIR / "face-3d.png"
        self.assertTrue(face_path.exists())
        img = np.array(Image.open(face_path).convert("RGB"))
        self.assertEqual(img.shape, (2480, 3840, 3))

        scale_k = 1.6
        a_seam = measure_quiet_steel_patch(img, 1275, 635, 1345, 695, scale_k)
        s_seam = measure_quiet_steel_patch(img, 1445, 610, 1515, 670, scale_k)
        s_top = measure_quiet_steel_patch(img, 1465, 130, 1560, 210, scale_k)
        s_bot = measure_quiet_steel_patch(img, 2060, 1180, 2240, 1265, scale_k)
        st_left = measure_quiet_steel_patch(img, 105, 1415, 155, 1495, scale_k)
        st_right = measure_quiet_steel_patch(img, 2245, 1415, 2285, 1495, scale_k)

        self.assertLessEqual(abs(a_seam["median_luma"] - s_seam["median_luma"]), 8.0)
        self.assertLessEqual(abs(s_top["median_luma"] - s_bot["median_luma"]), 12.0)
        self.assertLessEqual(abs(st_left["median_luma"] - st_right["median_luma"]), 6.0)

        # Verify OSC 3 CONTROL stacked caption sits clear of OSC 3 FREQUENCY ticks (all 11).
        fx, fy = layout.BY_ID["osc3_frequency"]["pos"]
        fw = layout.BY_ID["osc3_frequency"]["hit"][0]
        for n in range(11):
            a = -142 + n * 28.4
            tx, ty = layout.polar(fx, fy, fw / 2 + 7, a)
            for label, x, y in (("OSC 3", 1194, 294), ("CONTROL", 1194, 310)):
                self.assertGreater(hypot(x - tx, y - ty), 30.0, f"{label} vs tick {n}")


if __name__ == "__main__":
    unittest.main()
