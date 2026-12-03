"""Stage 2 checks that need no Blender.

uv run --no-project --with pytest --with numpy --with scipy --with pillow \
    pytest -q -p no:cacheprovider design/stage2
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(HERE)]
os.environ.setdefault("PNEUMATIC_TITLE_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")
import artwork  # noqa: E402
import build_pack  # noqa: E402
import layout  # noqa: E402

PACK = ROOT / "crates/ca72-panel/assets/pneumatic-works"
CONTROLS = {c["id"]: c for c in artwork.page_controls("main")}
GROUPS = layout.groups(CONTROLS)


def test_face_grid_is_native_4k_and_centred():
    assert (layout.FACE_W, layout.FACE_H) == (3840, 1340)
    assert layout.to_px(layout.WIDTH / 2, layout.HEIGHT / 2) == (1920, 670)
    x0, _ = layout.to_px(0, 0)
    x1, _ = layout.to_px(layout.WIDTH, 0)
    assert x0 == pytest.approx(0) and x1 == pytest.approx(3840)


def test_every_main_face_control_is_classified():
    classes = layout.classify(CONTROLS)
    assert len(classes) == len(CONTROLS) == 73
    counts = {k: list(classes.values()).count(k) for k in set(classes.values())}
    assert counts == {"sprite": 66, "static": 3, "dynamic_display": 2, "dynamic_lamp": 1,
                      "dynamic_quality_opening": 1}
    members = sorted(m for g in GROUPS.values() for m in g["members"])
    assert members == sorted(k for k, v in classes.items() if v == "sprite")


def test_groups_have_even_cells_and_expected_frames():
    for key, g in GROUPS.items():
        w, h = g["cell"]
        assert w % 8 == 0 and h % 8 == 0, key
        assert g["rep"] in g["members"]
        n = len(g["frames"])
        expected = {"knob": 49, "large_knob": 49, "gauge": 65, "toggle": 3}.get(g["kind"])
        if g["kind"] == "selector":
            expected = len(CONTROLS[g["rep"]]["detents"])
        if g["kind"] in {"switch", "vertical_switch", "button"}:
            expected = 2
        assert n == expected, key
    assert {k for k in GROUPS if k.startswith("knob_")} == {
        "knob_west", "knob_mixer", "knob_filter", "knob_east"}


def test_selector_frames_follow_the_stage1_detents():
    for key in ("selector6", "selector4"):
        rep = CONTROLS[GROUPS[key]["rep"]]
        frames = GROUPS[key]["frames"]
        assert frames == sorted(frames)
        assert artwork.dial_angle(rep) == pytest.approx(
            frames[round(artwork.shown_value(rep) * (len(frames) - 1))], abs=1e-3)


def test_matte_reproduces_the_render_and_reuses_its_shadow():
    from scipy import ndimage
    rng = np.random.default_rng(7)
    h = w = 64
    # A cast-iron face: a smooth studio gradient with fine grain, and a soft contact shadow.
    yy, xx = np.mgrid[0:h, 0:w]
    back = (110 + 0.6 * xx - 0.3 * yy)[..., None] * np.array([1.0, 0.96, 0.88])
    back = back + rng.normal(0, 2.0, (h, w, 1))
    cover = np.zeros((h, w))
    cover[24:40, 24:40] = 1.0
    cover[23, 24:40] = 0.5
    shade = np.ones((h, w))
    shade[28:48, 28:48] = 0.6                      # contact shadow lower right
    shade = ndimage.gaussian_filter(shade, 3)
    obj = np.full((h, w, 3), 180.0)
    full = cover[..., None] * obj + (1 - cover[..., None]) * shade[..., None] * back
    colour, alpha = build_pack.matte(full, back, cover, reach=30)
    rebuilt = colour + (1 - alpha[..., None]) * back
    inner = (slice(12, 52), slice(12, 52))
    assert np.abs(rebuilt[inner] - full[inner]).mean() < 0.5
    assert np.abs(rebuilt[inner] - full[inner]).max() < 4.0
    assert alpha[0].max() == alpha[-1].max() == alpha[:, 0].max() == alpha[:, -1].max() == 0
    # Over another backdrop, the shadow darkens it by the same factor.
    other = np.full((h, w, 3), 100.0)
    over = colour + (1 - alpha[..., None]) * other
    assert over[44, 44].mean() == pytest.approx(100.0 * shade[44, 44], abs=2.5)


def test_meter_disc_is_opaque_inside_and_clear_at_the_border():
    full = np.full((40, 40, 3), 90.0)
    colour, alpha = build_pack.disc(full, (20, 20), 12)
    assert alpha[20, 20] == 1.0 and alpha[20, 5] == 0.0
    assert alpha[0].max() == alpha[:, 0].max() == 0


@pytest.mark.skipif(not (PACK / "manifest.json").exists(), reason="pack not built")
def test_pack_matches_the_layout():
    manifest = json.loads((PACK / "manifest.json").read_text())
    audit = json.loads((PACK / "seam-audit.json").read_text())
    assert set(manifest["sprites"]) == set(GROUPS)
    for key, spec in manifest["sprites"].items():
        assert [spec["cell_w"], spec["cell_h"]] == GROUPS[key]["cell"]
        assert spec["frames"] == len(GROUPS[key]["frames"])
        assert (PACK / spec["file"]).exists()
    assert len(manifest["controls"]) == 66
    assert audit["all_seams_within_limit"] and audit["max_seam_ring_delta_srgb"] <= 4.0
    assert audit["global_border_max_alpha"] == 0
    assert all(c["seam_ring_delta_srgb"] <= 4.0 for c in audit["controls"].values())
    for cable in manifest["cables"]:
        assert (PACK / cable["file"]).exists()
