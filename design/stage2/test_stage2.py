#!/usr/bin/env python3
"""Unit tests for CA-72 Marble Run Stage 2 production assets and seam audit."""

from __future__ import annotations

import json
import os
import tomllib
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

STAGE2_DIR = Path(__file__).resolve().parent
DESIGN_DIR = STAGE2_DIR.parent
REPO_DIR = DESIGN_DIR.parent
REPO_PACK = REPO_DIR / "crates/ca72-panel/assets/marble-run"
RENDER_ROOT = Path(
    os.environ.get("MARBLE_RUN_STAGE2_OUT", "/home/idlewile/plugin-ui-renders/ca-72/marble-run/stage-2")
)


class TestMarbleRunStage2(unittest.TestCase):
    def test_repo_pack_manifest_and_atlases(self) -> None:
        manifest = json.loads((REPO_PACK / "manifest.json").read_text())
        s2 = json.loads((REPO_PACK / "stage2-manifest.json").read_text())
        controls_toml = tomllib.loads((DESIGN_DIR / "controls.toml").read_text())["controls"]

        self.assertEqual(manifest["projection"], "flat-orthographic-0deg")
        self.assertEqual(manifest["face"]["w"], 3840)
        self.assertEqual(manifest["face"]["h"], 1359)
        self.assertEqual(len(manifest["sprites"]), 18)
        self.assertEqual(len(manifest["controls"]), 49)
        self.assertEqual(len(manifest["lamps"]), 2)
        self.assertTrue(manifest["use_quality_sprite"])

        # Full 449-control Stage 2 registry matches controls.toml 1:1
        self.assertEqual(s2["total_controls"], 449)
        self.assertEqual(len(s2["controls"]), len(controls_toml))
        self.assertEqual(
            {c["id"] for c in s2["controls"]},
            {c["id"] for c in controls_toml},
        )
        self.assertEqual(len(s2["backdrops"]), 8)

        # Verify border_max == 0 on every frame of every committed atlas
        for name, sp in manifest["sprites"].items():
            img = np.asarray(Image.open(REPO_PACK / sp["file"]).convert("RGBA"))
            cw, ch, cols, frames = sp["cell_w"], sp["cell_h"], sp["cols"], sp["frames"]
            for idx in range(frames):
                r_i, c_i = divmod(idx, cols)
                cell = img[r_i * ch : (r_i + 1) * ch, c_i * cw : (c_i + 1) * cw, 3]
                border_max = int(max(cell[0, :].max(), cell[-1, :].max(), cell[:, 0].max(), cell[:, -1].max()))
                self.assertEqual(border_max, 0, f"{name} frame {idx} border_max={border_max}")

    def test_selector_and_knob_angles_align_with_printed_ticks(self) -> None:
        manifest = json.loads((REPO_PACK / "manifest.json").read_text())
        # Marble Run prints ticks symmetrically across [-102, +102] deg
        for key, expected_n in [
            ("knob_std", 49),
            ("knob_big", 49),
            ("knob_lower", 49),
            ("knob_selector_6", 6),
            ("knob_selector_4", 4),
        ]:
            angles = manifest["sprites"][key]["angles_deg"]
            self.assertEqual(len(angles), expected_n)
            self.assertAlmostEqual(angles[0], -102.0, places=3)
            self.assertAlmostEqual(angles[-1], 102.0, places=3)

    def test_seam_audit_thresholds(self) -> None:
        audit = json.loads((REPO_PACK / "seam-audit.json").read_text())
        self.assertEqual(audit["global_border_max_alpha"], 0)
        self.assertEqual(audit["atlas_count"], 18)
        self.assertEqual(audit["total_atlas_frames"], 199)
        m = audit["single_light_seam_metrics"]
        self.assertLess(m["open_faceplate"]["mae_srgb"], 2.0)
        self.assertLess(m["full_frame"]["mae_srgb"], 4.0)
        self.assertLess(m["adjacent_overlap_zones"]["mae_srgb"], 6.0)
        self.assertLess(audit["face_luma_span_pct"], 5.0)
        # Static backdrop must not have moving controls, lit lamps, or dynamic glass art baked
        p = audit["static_backdrop_purity"]
        self.assertGreater(p["static_vs_ref_control_delta_srgb"], 40.0)
        self.assertLess(p["empty_quality_glass_median_luma"], 65.0)
        self.assertLess(p["unlit_lamp_power_median_r"], 160.0)

    def test_rendered_backdrops_are_all_native_4k_width(self) -> None:
        if not RENDER_ROOT.exists():
            self.skipTest(f"Render root {RENDER_ROOT} not present")
        s2 = json.loads((REPO_PACK / "stage2-manifest.json").read_text())
        for name, bd in s2["backdrops"].items():
            path = (RENDER_ROOT / "pack" / bd["file"]) if bd["file"] == "face-3d.png" else (RENDER_ROOT / bd["file"])
            self.assertTrue(path.exists(), f"missing backdrop {name}: {path}")
            with Image.open(path) as img:
                self.assertEqual(img.width, 3840, f"backdrop {name} width {img.width} != 3840")
                self.assertEqual(img.height, bd["h"], f"backdrop {name} height mismatch")
            self.assertEqual(bd["moving_controls_baked"], 0)
            self.assertEqual(bd["lit_lamps_baked"], 0)
            self.assertEqual(bd["dynamic_text_baked"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
