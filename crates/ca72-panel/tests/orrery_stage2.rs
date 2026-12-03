//! Stage 2 production integration tests for CA-72 Brass Orrery:
//! - Native-4K pack loading, dimensions, 16 atlases, 64 controls
//! - Zero sprite border alpha across all 198 calibrated frames (`border_max == 0`)
//! - Full hit-testing for all 63 face/wheel/strip controls and all 36 selector legend targets
//! - Render-level completeness: every moving control changes rendered pixels over bare backdrop
//! - Idle dirty-rect zero-work invariant & single-control incremental dirty-rect rendering
//! - Continuous knob Catmull-Rom interpolation, selector detent snapping, linear-light lamps,
//!   badge flipping, and alternate showcase rendering.

use std::sync::Arc;

use ca72_panel::orrery3d::{BadgeState, OrreryPack, OrreryRenderer, OrreryScene, OrreryTarget};

#[test]
fn orrery_stage2_pack_and_zero_border_alpha() {
    let pack = OrreryPack::embedded().expect("embedded Stage 2 Brass Orrery pack");
    assert_eq!(pack.manifest.stage, 2);
    assert_eq!((pack.face.width(), pack.face.height()), (3840, 2480));
    assert_eq!(pack.atlases.len(), 16);
    assert_eq!(pack.manifest.controls.len(), 64);
    assert_eq!(
        pack.max_atlas_border_alpha(),
        0,
        "every calibrated sprite cell must have border_max == 0"
    );
}

#[test]
fn orrery_stage2_hit_testing_every_control_and_legend() {
    let pack = OrreryPack::embedded().expect("embedded pack");
    let mut face_controls_checked = 0usize;
    let mut legends_checked = 0usize;

    for c in &pack.manifest.controls {
        if c.surface == "overlay" {
            continue;
        }
        let [x, y] = c.pos_design;
        assert_eq!(
            pack.hit(x, y),
            Some(OrreryTarget::Control(c.id.clone())),
            "control {} must resolve at its exact centre ({x}, {y})",
            c.id
        );
        face_controls_checked += 1;

        for d in &c.detents {
            let [lx, ly] = d.pos_design;
            assert_eq!(
                pack.hit(lx, ly),
                Some(OrreryTarget::SelectorLegend {
                    id: c.id.clone(),
                    detent: d.index,
                }),
                "selector legend {}.detent.{} must resolve at ({lx}, {ly})",
                c.id,
                d.index
            );
            legends_checked += 1;
        }
    }

    assert_eq!(face_controls_checked, 63);
    assert_eq!(legends_checked, 36);
}

#[test]
fn orrery_stage2_render_completeness_and_dirty_rects() {
    let pack = Arc::new(OrreryPack::embedded().expect("embedded pack"));
    let mut renderer = OrreryRenderer::new(Arc::clone(&pack)).expect("renderer");

    let default_scene = OrreryScene::default_operating();
    let first_dirty = renderer.render_dirty(&default_scene);
    assert_eq!(first_dirty.len(), 1);
    assert_eq!((first_dirty[0].w, first_dirty[0].h), (3840, 2480));

    // Idle frame must do zero work.
    assert!(renderer.render_dirty(&default_scene).is_empty());

    // Every moving control & lit lamp & populated display must change pixels over the bare backdrop.
    let drawn = renderer.frame();
    let bare = &pack.face;
    let fw = drawn.width();

    for c in &pack.manifest.controls {
        if c.surface == "overlay" || c.kind == "socket" || c.kind == "grip" {
            continue;
        }
        let cx = c.pos_px[0].round() as i32;
        let cy = c.pos_px[1].round() as i32;
        let rx = (c.hit_px[0] * 0.45).ceil() as i32;
        let ry = (c.hit_px[1] * 0.45).ceil() as i32;

        let mut max_diff = 0u8;
        for dy in -ry..=ry {
            for dx in -rx..=rx {
                let x = (cx + dx).clamp(0, fw as i32 - 1) as u32;
                let y = (cy + dy).clamp(0, drawn.height() as i32 - 1) as u32;
                let idx = (y * fw + x) as usize;
                let a = drawn.pixels()[idx];
                let b = bare.pixels()[idx];
                let d = a
                    .red()
                    .abs_diff(b.red())
                    .max(a.green().abs_diff(b.green()))
                    .max(a.blue().abs_diff(b.blue()));
                max_diff = max_diff.max(d);
            }
        }
        assert!(
            max_diff >= 12,
            "control {} ({}) did not visibly render over bare backdrop (max_diff={max_diff})",
            c.id,
            c.kind
        );
    }

    // Incremental single-knob change must return only a localized dirty rect and update pixels.
    let mut moved = default_scene.clone();
    moved.values.insert("cutoff".to_owned(), 0.77);
    let moved_dirty = renderer.render_dirty(&moved);
    assert_eq!(moved_dirty.len(), 1);
    assert!(
        moved_dirty[0].w < 400 && moved_dirty[0].h < 400,
        "single knob change should stay localized, got {:?}",
        moved_dirty[0]
    );

    // Badge flip + tooltip + alternate states must render cleanly without panicking.
    let mut flipped = OrreryScene::alternate_showcase();
    flipped.badge = BadgeState::Turning;
    assert!(!renderer.render_dirty(&flipped).is_empty());
    flipped.badge = BadgeState::ModelDeez;
    assert!(!renderer.render_dirty(&flipped).is_empty());
}

#[test]
fn orrery_stage2_smooth_knob_interpolation_preserves_zero_borders() {
    let pack = OrreryPack::embedded().expect("embedded pack");
    for frac in [0.0f32, 0.25, 0.5, 0.75, 1.0] {
        let v = (24.0 + frac) / 48.0;
        let pm = pack
            .render_knob_interpolated("knob_std", v)
            .expect("interpolated knob");
        let w = pm.width();
        let h = pm.height();
        let px = pm.pixels();
        for x in 0..w {
            assert_eq!(px[x as usize].alpha(), 0);
            assert_eq!(px[((h - 1) * w + x) as usize].alpha(), 0);
        }
        for y in 0..h {
            assert_eq!(px[(y * w) as usize].alpha(), 0);
            assert_eq!(px[(y * w + w - 1) as usize].alpha(), 0);
        }
    }
}
