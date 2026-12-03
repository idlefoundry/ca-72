//! Ligne Claire Explorer Stage 2: the native-4K pack loads, every atlas is border-0 and complete,
//! the seam audit holds, hit tests land on their own controls, and the live renderer redraws only
//! the control that changed.

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use ca72_panel::panel3d::{DragController, Panel3DAssets, Panel3DRenderer, Panel3DState};
use ca72_panel::ultra;
use serde::Deserialize;

fn pack() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("assets/ligne-claire")
}

fn load() -> Panel3DAssets {
    Panel3DAssets::load_from_dir(&pack()).expect("load Ligne Claire pack")
}

#[derive(Deserialize)]
struct Audit {
    seam_limit_srgb: f64,
    max_seam_ring_delta_srgb: f64,
    all_seams_within_limit: bool,
    global_border_max_alpha: u8,
    atlas_count: usize,
    total_atlas_frames: usize,
    static_backdrop_purity: Purity,
    controls: BTreeMap<String, Seam>,
}

#[derive(Deserialize)]
struct Purity {
    moving_controls_baked: usize,
    lit_lamps_baked: usize,
    display_amber_pixels: usize,
}

#[derive(Deserialize)]
struct Seam {
    sprite: String,
    seam_ring_delta_srgb: f64,
}

#[derive(Deserialize)]
struct Stage2 {
    backdrops: BTreeMap<String, Backdrop>,
    controls: Vec<Stage2Control>,
}

#[derive(Deserialize)]
struct Backdrop {
    w: u32,
    moving_controls_baked: u32,
    lit_lamps_baked: u32,
    dynamic_text_baked: u32,
}

#[derive(Deserialize)]
struct Stage2Control {
    id: String,
    class: String,
    asset: String,
    pos_px: [f32; 2],
}

#[test]
fn pack_is_native_4k_with_border_zero_atlases() {
    let assets = load();
    let m = &assets.manifest;
    assert_eq!(m.projection, "flat-orthographic-0deg");
    assert_eq!((assets.face.width(), assets.face.height()), (3840, 1958));
    assert_eq!((m.face.w, m.face.h), (3840, 1958));
    assert!(m.use_quality_sprite);
    assert_eq!(m.sprites.len(), 48);
    for (key, sp) in &m.sprites {
        let atlas = &assets.atlases[key];
        assert_eq!(atlas.width(), sp.cols * sp.cell_w, "{key} atlas width");
        assert_eq!(atlas.height(), sp.rows * sp.cell_h, "{key} atlas height");
        assert!(sp.frames <= sp.cols * sp.rows && sp.frames > (sp.rows - 1) * sp.cols);
        if !sp.angles_deg.is_empty() {
            assert_eq!(sp.angles_deg.len(), sp.frames as usize, "{key} angles");
        }
        let (aw, data) = (atlas.width() as usize, atlas.data());
        for f in 0..sp.frames {
            let (ox, oy) = (
                (f % sp.cols * sp.cell_w) as usize,
                (f / sp.cols * sp.cell_h) as usize,
            );
            let (w, h) = (sp.cell_w as usize, sp.cell_h as usize);
            let alpha = |x: usize, y: usize| data[((oy + y) * aw + ox + x) * 4 + 3];
            let mut border = 0u8;
            let mut body = 0u8;
            for x in 0..w {
                border = border.max(alpha(x, 0)).max(alpha(x, h - 1));
            }
            for y in 0..h {
                border = border.max(alpha(0, y)).max(alpha(w - 1, y));
            }
            for y in 0..h {
                for x in 0..w {
                    body = body.max(alpha(x, y));
                }
            }
            assert_eq!(border, 0, "{key} frame {f} border alpha");
            assert_eq!(body, 255, "{key} frame {f} has no opaque body");
        }
    }
    let knob_frames: Vec<_> = m
        .sprites
        .iter()
        .filter(|(_, s)| s.kind == "knob")
        .map(|(_, s)| s.frames)
        .collect();
    assert_eq!(
        knob_frames,
        vec![49; 7],
        "three knob models in their light zones"
    );
    assert!(
        m.cables.is_empty(),
        "the Ligne Claire face carries no cable layer"
    );
}

#[test]
fn seam_audit_and_static_backdrop_hold() {
    let assets = load();
    let audit: Audit = serde_json::from_str(
        &std::fs::read_to_string(pack().join("seam-audit.json")).expect("seam-audit"),
    )
    .expect("parse seam-audit");
    assert_eq!(audit.seam_limit_srgb, 4.0);
    assert!(audit.all_seams_within_limit);
    assert!(audit.max_seam_ring_delta_srgb <= 4.0);
    assert_eq!(audit.global_border_max_alpha, 0);
    assert_eq!(audit.atlas_count, assets.manifest.sprites.len());
    assert_eq!(
        audit.total_atlas_frames,
        assets
            .manifest
            .sprites
            .values()
            .map(|s| s.frames as usize)
            .sum::<usize>()
    );
    assert_eq!(audit.controls.len(), assets.manifest.controls.len());
    for (id, seam) in &audit.controls {
        assert!(
            seam.seam_ring_delta_srgb <= 4.0,
            "{id} seam {}",
            seam.seam_ring_delta_srgb
        );
        assert!(assets.manifest.sprites.contains_key(&seam.sprite));
    }
    let p = &audit.static_backdrop_purity;
    assert_eq!(
        (
            p.moving_controls_baked,
            p.lit_lamps_baked,
            p.display_amber_pixels
        ),
        (0, 0, 0)
    );

    let stage2: Stage2 = serde_json::from_str(
        &std::fs::read_to_string(pack().join("stage2-manifest.json")).expect("stage2-manifest"),
    )
    .expect("parse stage2-manifest");
    let upper = &stage2.backdrops["upper"];
    assert_eq!(upper.w, 3840);
    assert_eq!(
        (
            upper.moving_controls_baked,
            upper.lit_lamps_baked,
            upper.dynamic_text_baked
        ),
        (0, 0, 0)
    );
}

#[test]
fn every_upper_control_is_accounted_for() {
    let assets = load();
    let m = &assets.manifest;
    let stage2: Stage2 = serde_json::from_str(
        &std::fs::read_to_string(pack().join("stage2-manifest.json")).expect("stage2-manifest"),
    )
    .expect("parse stage2-manifest");
    assert_eq!(stage2.controls.len(), 88);
    let mut classes = BTreeMap::<&str, usize>::new();
    for c in &stage2.controls {
        *classes.entry(c.class.as_str()).or_default() += 1;
        assert!(c.pos_px[0] > 0.0 && c.pos_px[0] < 3840.0, "{} x", c.id);
        assert!(c.pos_px[1] > 0.0 && c.pos_px[1] < 1958.0, "{} y", c.id);
        if c.class == "sprite" {
            assert!(
                m.sprites.contains_key(&c.asset),
                "{} atlas {}",
                c.id,
                c.asset
            );
        }
    }
    assert_eq!(classes["sprite"], 68);
    assert_eq!(classes["dynamic_display"], 1);
    assert_eq!(classes["dynamic_lamp"], 12);
    assert_eq!(classes["dynamic_quality_opening"], 1);
    assert_eq!(classes["static"], 6);
    assert_eq!(m.controls.len(), 68);
    assert_eq!(m.lamps.len(), 12);
    assert!(m.quality_opening.is_some());
    let params: BTreeSet<_> = m.controls.iter().map(|c| c.param.as_str()).collect();
    assert_eq!(
        params.len(),
        m.controls.len(),
        "one sprite control per parameter"
    );
    for c in &m.controls {
        let sp = &m.sprites[&c.sprite];
        assert_eq!(c.kind, sp.kind, "{} kind", c.param);
        if c.kind == "selector" {
            assert_eq!(c.steps, Some(sp.frames as usize), "{} detents", c.param);
        }
        let gain = c.light_gain.expect("calibrated light gain");
        assert!((0.85..=1.15).contains(&gain), "{} gain {gain}", c.param);
    }
}

#[test]
fn hit_tests_land_on_their_own_controls() {
    let m = load().manifest;
    for (i, c) in m.controls.iter().enumerate() {
        let hit = DragController::hit_test(&m, c.pos[0], c.pos[1]);
        assert_eq!(hit, Some(i), "{} at {:?}", c.param, c.pos);
    }
    // Open face between controls hits nothing.
    assert_eq!(DragController::hit_test(&m, 1920.0, 60.0), None);
}

#[test]
fn renderer_redraws_only_the_control_that_moved() {
    let assets = load();
    let manifest = assets.manifest.clone();
    let face = assets.face.clone();
    let mut renderer = Panel3DRenderer::new(assets);
    let mut state = Panel3DState::from_defaults(&manifest);
    let full = renderer.render_dirty(&state);
    assert_eq!(full.len(), 1);
    assert!(
        renderer.render_dirty(&state).is_empty(),
        "idle frames do no work"
    );
    // Every sprite lands on the face: around each control the composite departs from the bare
    // backdrop. (A blackened cap can match the bare ferrule pixel for pixel at its very centre.)
    for c in &manifest.controls {
        let (cx, cy) = (c.pos[0] as i64, c.pos[1] as i64);
        let sp = &manifest.sprites[&c.sprite];
        let body = sp
            .body_r
            .unwrap_or_else(|| sp.body_w.unwrap_or(40.0).min(sp.body_h.unwrap_or(40.0)) / 2.0);
        let reach = body as i64;
        let mut total = 0u64;
        for y in cy - reach..=cy + reach {
            for x in cx - reach..=cx + reach {
                let i = ((y * 3840 + x) * 4) as usize;
                for ch in 0..3 {
                    total +=
                        u64::from(renderer.frame().data()[i + ch].abs_diff(face.data()[i + ch]));
                }
            }
        }
        let side = (2 * reach + 1) as f64;
        let mean = total as f64 / (side * side * 3.0);
        assert!(
            mean > 4.0,
            "{} missing from the composite ({mean:.2})",
            c.param
        );
    }
    for param in [
        "cutoff",
        "osc1_on",
        "osc1_range",
        "quality",
        "pitch_wheel",
        "rail.prev",
    ] {
        let i = manifest
            .controls
            .iter()
            .position(|c| c.param == param)
            .unwrap();
        let before = renderer.frame().clone();
        state.values[i] = if state.values[i] > 0.5 { 0.0 } else { 1.0 };
        let dirty = renderer.render_dirty(&state);
        assert!(!dirty.is_empty(), "{param} produced no damage");
        let c = &manifest.controls[i];
        let sp = &manifest.sprites[&c.sprite];
        // The damage stays inside the control's cell; QUALITY also repaints its live opening.
        let (hw, hh) = (sp.cell_w as f32 / 2.0 + 8.0, sp.cell_h as f32 / 2.0 + 8.0);
        let mut allowed = [c.pos[0] - hw, c.pos[1] - hh, c.pos[0] + hw, c.pos[1] + hh];
        if param == "quality" {
            let [qx, qy] = manifest.quality_opening.expect("QUALITY opening");
            // The insert's lamp glow spills past its ring; two apertures bound it.
            let reach = (2.0 * ultra::APERTURE) as f32
                * manifest.quality_opening_px_per_unit.expect("opening scale");
            allowed = [
                allowed[0].min(qx - reach),
                allowed[1].min(qy - reach),
                allowed[2].max(qx + reach),
                allowed[3].max(qy + reach),
            ];
        }
        for r in &dirty {
            assert!(
                r.x0 as f32 >= allowed[0].floor()
                    && r.y0 as f32 >= allowed[1].floor()
                    && r.x1 as f32 <= allowed[2].ceil()
                    && r.y1 as f32 <= allowed[3].ceil(),
                "{param} damage {r:?} outside {allowed:?}"
            );
        }
        let changed = before
            .data()
            .chunks_exact(4)
            .zip(renderer.frame().data().chunks_exact(4))
            .enumerate()
            .filter(|(_, (a, b))| a != b)
            .map(|(n, _)| ((n % 3840) as i32, (n / 3840) as i32))
            .collect::<Vec<_>>();
        assert!(!changed.is_empty(), "{param} did not change the frame");
        for (x, y) in changed {
            assert!(
                dirty
                    .iter()
                    .any(|r| x >= r.x0 && x < r.x1 && y >= r.y0 && y < r.y1),
                "{param} changed ({x}, {y}) outside its damage"
            );
        }
    }
}
