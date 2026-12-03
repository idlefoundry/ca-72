"""Stage 2 checks that need no Blender.

uv run --no-project --with pytest --with numpy --with scipy --with pillow \
    pytest -q -p no:cacheprovider design/stage2

Run it apart from design/concept: both folders have a module called layout.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import build_pack  # noqa: E402
import layout  # noqa: E402

PACK = ROOT / "crates/ca72-panel/assets/ligne-claire"
CONTROLS = layout.by_id()
GROUPS = layout.groups(CONTROLS)


def test_face_grid_is_native_4k_and_centred():
    assert (layout.FACE_W, layout.FACE_H) == (3840, 1958)
    assert layout.to_px(layout.W / 2, layout.H / 2) == (1920, 979)
    assert layout.to_px(0, 0)[0] == pytest.approx(0)
    assert layout.to_px(layout.W, 0)[0] == pytest.approx(3840)


def test_every_upper_control_is_classified():
    classes = layout.classify(CONTROLS)
    assert len(classes) == len(CONTROLS) == 88
    counts = {k: list(classes.values()).count(k) for k in set(classes.values())}
    assert counts == {"sprite": 68, "dynamic_lamp": 12, "dynamic_display": 1,
                      "dynamic_quality_opening": 1, "static": 6}
    members = sorted(m for g in GROUPS.values() for m in g["members"])
    assert members == sorted(k for k, v in classes.items() if v == "sprite")
    # Every classified control is a live inventory control on a main surface.
    assert {layout.SOURCE[cid]["surface"] for cid in classes} == {
        "upper", "wheels", "rail", "window"}


def test_groups_have_even_cells_and_expected_frames():
    assert len(GROUPS) == 48
    assert sum(len(g["frames"]) for g in GROUPS.values()) == 479
    for key, g in GROUPS.items():
        w, h = g["cell"]
        assert w % 8 == 0 and h % 8 == 0, key
        assert g["rep"] in g["members"]
        expected = {"knob": 49, "wheel": 25, "toggle": 3, "rocker": 2, "button": 2}.get(g["kind"])
        if g["kind"] == "selector":
            expected = len(CONTROLS[g["rep"]]["states"])
        assert len(g["frames"]) == expected, key
    assert {k for k in GROUPS if k.startswith("knob")} == {
        "knob20_mixer", "knob22_west", "knob22_filter", "knob22_east",
        "knob25_mixer", "knob25_filter", "knob25_east"}


def test_knob_sweep_reaches_every_stage1_pose():
    # panel3d::render_knob_smooth rotates the frame below a value by the fractional step, so a
    # pose between frames is drawn at its exact angle; the nearest frame is within half a step.
    step = (layout.KNOB_SWEEP[1] - layout.KNOB_SWEEP[0]) / (layout.KNOB_FRAMES - 1)
    for key, g in GROUPS.items():
        if g["kind"] != "knob":
            continue
        assert g["frames"][0] == layout.KNOB_SWEEP[0] and g["frames"][-1] == layout.KNOB_SWEEP[1]
        for cid in g["members"]:
            c = CONTROLS[cid]
            v = layout.stage1_value(c)
            fpos = v * (layout.KNOB_FRAMES - 1)
            assert layout.KNOB_SWEEP[0] + fpos * step == pytest.approx(
                layout.stage1_angle(c), abs=1e-3), cid
            nearest = g["frames"][build_pack.frame_for(g, v)]
            assert abs(nearest - layout.stage1_angle(c)) <= step / 2 + 1e-3, cid


def test_selector_frames_follow_the_stage1_detents():
    for key in ("selector6", "selector4"):
        g = GROUPS[key]
        for cid in g["members"]:
            c = CONTROLS[cid]
            frame = build_pack.frame_for(g, layout.stage1_value(c))
            assert g["frames"][frame] == pytest.approx(layout.stage1_angle(c), abs=1e-3), cid


def test_matte_reproduces_the_render_and_reuses_its_shadow():
    from scipy import ndimage
    rng = np.random.default_rng(7)
    h = w = 64
    # Cream card stock: a smooth studio gradient with fine grain, and a soft contact shadow.
    yy, xx = np.mgrid[0:h, 0:w]
    back = (190 + 0.4 * xx - 0.3 * yy)[..., None] * np.array([1.0, 0.97, 0.9])
    back = back + rng.normal(0, 1.5, (h, w, 1))
    cover = np.zeros((h, w))
    cover[24:40, 24:40] = 1.0
    cover[23, 24:40] = 0.5
    shade = np.ones((h, w))
    shade[28:48, 28:48] = 0.6
    shade = ndimage.gaussian_filter(shade, 3)
    obj = np.full((h, w, 3), 40.0)
    full = cover[..., None] * obj + (1 - cover[..., None]) * shade[..., None] * back
    colour, alpha = build_pack.matte(full, back, cover, reach=30)
    rebuilt = colour + (1 - alpha[..., None]) * back
    inner = (slice(12, 52), slice(12, 52))
    # The shadow ratio is smoothed over 7 px, so this steep penumbra rebuilds within ~1 count.
    assert np.abs(rebuilt[inner] - full[inner]).mean() < 1.25
    assert np.abs(rebuilt[inner] - full[inner]).max() < 8.0
    assert alpha[0].max() == alpha[-1].max() == alpha[:, 0].max() == alpha[:, -1].max() == 0
    other = np.full((h, w, 3), 100.0)
    over = colour + (1 - alpha[..., None]) * other
    assert over[40, 40].mean() == pytest.approx(100.0 * shade[40, 40], abs=2.5)   # umbra


def test_shadow_carries_no_face_print():
    # A shared sprite rendered over printed lettering must not paint that lettering elsewhere.
    h = w = 48
    back = np.full((h, w, 3), 200.0)
    back[30:34, 4:44] = 40.0                       # a line of dark print under the shadow
    cover = np.zeros((h, w))
    cover[12:24, 12:24] = 1.0
    full = back * 0.7
    full[12:24, 12:24] = 120.0
    full[31, 10:40] += 6.0                         # denoiser disagreement along the print
    colour, alpha = build_pack.matte(full, back, cover, reach=40)
    assert colour[cover == 0].max() == 0.0
    over = colour + (1 - alpha[..., None]) * np.full((h, w, 3), 200.0)
    assert np.ptp(over[29:35, 14:34]) < 2.0          # clear of the feathered border


def test_composite_clips_cells_that_cross_the_face_edge():
    face = np.full((10, 10, 3), 50.0)
    colour = np.full((4, 4, 3), 200.0)
    alpha = np.ones((4, 4))
    build_pack.composite(face, colour, alpha, -2, 8)
    assert (face[8:, :2] == 200).all() and (face[:8] == 50).all() and (face[:, 2:] == 50).all()


@pytest.mark.skipif(not (PACK / "manifest.json").exists(), reason="pack not built")
def test_pack_matches_the_layout():
    manifest = json.loads((PACK / "manifest.json").read_text())
    stage2 = json.loads((PACK / "stage2-manifest.json").read_text())
    audit = json.loads((PACK / "seam-audit.json").read_text())
    assert set(manifest["sprites"]) == set(GROUPS)
    for key, spec in manifest["sprites"].items():
        assert [spec["cell_w"], spec["cell_h"]] == GROUPS[key]["cell"]
        assert spec["frames"] == len(GROUPS[key]["frames"])
        assert (PACK / spec["file"]).exists()
    assert len(manifest["controls"]) == 68
    assert len(manifest["lamps"]) == 12
    assert len(stage2["controls"]) == 88
    assert audit["all_seams_within_limit"] and audit["max_seam_ring_delta_srgb"] <= 4.0
    assert audit["global_border_max_alpha"] == 0
    assert all(c["seam_ring_delta_srgb"] <= 4.0 for c in audit["controls"].values())
    purity = audit["static_backdrop_purity"]
    assert purity["moving_controls_baked"] == purity["lit_lamps_baked"] == 0
    assert purity["display_amber_pixels"] == 0
