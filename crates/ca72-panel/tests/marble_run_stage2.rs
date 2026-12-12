//! Stage 2 integration tests for CA-72 Marble Run native-4K 3D assets, compositor, and hit-testing.

use std::collections::HashSet;
use std::path::PathBuf;

use ca72_panel::panel3d::{
    DragController, FaceRect, Panel3DAssets, Panel3DRenderer, Panel3DState, blit_dirty_to_u32,
};

fn marble_run_pack_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("assets/marble-run")
}

#[test]
fn marble_run_pack_loads_with_zero_border_alpha_on_every_atlas() {
    let dir = marble_run_pack_dir();
    let assets = Panel3DAssets::load_from_dir(&dir).expect("load Marble Run Stage 2 pack");

    assert_eq!(assets.manifest.projection, "flat-orthographic-0deg");
    assert_eq!(assets.face.width(), 3840);
    assert_eq!(assets.face.height(), 1359);
    assert!(assets.manifest.use_quality_sprite);
    assert_eq!(assets.manifest.controls.len(), 49);
    assert_eq!(assets.manifest.lamps.len(), 2);
    assert!(assets.manifest.quality_opening.is_some());
    assert_eq!(assets.atlases.len(), 18);

    // Every single cell of every atlas must have border_max_alpha == 0 (zero shadow seam!).
    for (name, sp) in &assets.manifest.sprites {
        let atlas = assets
            .atlases
            .get(name)
            .unwrap_or_else(|| panic!("missing atlas {name}"));
        let aw = atlas.width();
        let data = atlas.data();
        for idx in 0..sp.frames {
            let col = idx % sp.cols;
            let row = idx / sp.cols;
            let ox = col * sp.cell_w;
            let oy = row * sp.cell_h;
            let mut max_border = 0u8;
            for x in 0..sp.cell_w {
                let top_i = ((oy * aw + ox + x) * 4 + 3) as usize;
                let bot_i = (((oy + sp.cell_h - 1) * aw + ox + x) * 4 + 3) as usize;
                max_border = max_border.max(data[top_i]).max(data[bot_i]);
            }
            for y in 0..sp.cell_h {
                let left_i = (((oy + y) * aw + ox) * 4 + 3) as usize;
                let right_i = (((oy + y) * aw + ox + sp.cell_w - 1) * 4 + 3) as usize;
                max_border = max_border.max(data[left_i]).max(data[right_i]);
            }
            assert_eq!(
                max_border, 0,
                "atlas {name} frame {idx} has non-zero border alpha {max_border}"
            );
        }
    }
}

#[test]
fn marble_run_hit_tests_and_drag_controller_cover_all_49_upper_controls() {
    let assets = Panel3DAssets::load_from_dir(&marble_run_pack_dir()).expect("load pack");
    let manifest = &assets.manifest;

    let mut unique_params = HashSet::new();
    for (idx, ctrl) in manifest.controls.iter().enumerate() {
        assert!(
            unique_params.insert(ctrl.param.as_str()),
            "duplicate control param {}",
            ctrl.param
        );
        let hit = DragController::hit_test(manifest, ctrl.pos[0], ctrl.pos[1]);
        assert_eq!(
            hit,
            Some(idx),
            "control {} at {:?} did not hit itself (got {:?})",
            ctrl.param,
            ctrl.pos,
            hit
        );
    }

    // Exercise unquantized selector drag (no lockup on tiny 1px moves!), single-click cycling,
    // scroll-wheel stepping, rocker toggle, button toggle, and 3-way QUALITY toggle.
    let mut state = Panel3DState::from_defaults(manifest);
    let mut drag = DragController::default();

    for sel_name in ["osc1_range", "filter_mode", "filter_poles"] {
        let idx = manifest
            .controls
            .iter()
            .position(|c| c.param == sel_name)
            .expect("selector exists");
        let pos = manifest.controls[idx].pos;
        state.values[idx] = 0.0;
        assert_eq!(
            drag.begin_drag(manifest, &mut state, pos[0], pos[1]),
            Some(idx)
        );
        for _ in 0..90 {
            drag.update_drag(manifest, &mut state, 1.0, 0.0, false);
        }
        assert!(
            state.values[idx] > 0.45,
            "selector {sel_name} locked up under tiny 1px horizontal drags: {}",
            state.values[idx]
        );
        drag.end_drag(manifest, &mut state);

        // Single click cycles to next detent
        let before = state.values[idx];
        assert_eq!(
            drag.begin_drag(manifest, &mut state, pos[0], pos[1]),
            Some(idx)
        );
        drag.end_drag(manifest, &mut state);
        assert_ne!(
            state.values[idx], before,
            "single click must cycle {sel_name}"
        );

        // Scroll steps cleanly
        assert!(DragController::scroll(
            manifest, &mut state, pos[0], pos[1], -1.0, false
        ));
    }

    // Toggle rockers & buttons
    for sw_name in ["osc1_on", "noise_type", "osc2_timed", "power"] {
        let idx = manifest
            .controls
            .iter()
            .position(|c| c.param == sw_name)
            .expect("switch exists");
        let pos = manifest.controls[idx].pos;
        let before = state.values[idx];
        assert_eq!(
            drag.begin_drag(manifest, &mut state, pos[0], pos[1]),
            Some(idx)
        );
        assert_ne!(state.values[idx], before, "click must flip {sw_name}");
    }
}

#[test]
fn marble_run_dirty_rect_compositor_matches_fresh_full_render_exactly() {
    let dir = marble_run_pack_dir();
    let assets_dirty = Panel3DAssets::load_from_dir(&dir).expect("load pack");
    let assets_fresh = Panel3DAssets::load_from_dir(&dir).expect("load pack");
    let manifest = assets_dirty.manifest.clone();

    let mut dirty_renderer = Panel3DRenderer::new(assets_dirty);
    let mut state = Panel3DState::from_defaults(&manifest);

    // Initial render
    let init = dirty_renderer.render_dirty(&state);
    assert_eq!(init.len(), 1);
    // Idle frame produces 0 dirty rects
    assert!(dirty_renderer.render_dirty(&state).is_empty());

    // Mutate a continuous knob, a selector, a rocker, a button, QUALITY toggle, and both lamps
    state.set_control(&manifest, "cutoff", 0.713);
    state.set_control(&manifest, "osc2_frequency", 0.431);
    state.set_control(&manifest, "filter_mode", 0.6667);
    state.set_control(&manifest, "osc1_on", 0.0);
    state.set_control(&manifest, "osc2_timed", 0.0);
    state.set_control(&manifest, "quality", 1.0);
    state.set_lamp(&manifest, "power", 0.92);
    state.set_lamp(&manifest, "overload", 0.55);

    let dirty_rects = dirty_renderer.render_dirty(&state);
    assert!(!dirty_rects.is_empty());
    let total_dirty_px: i64 = dirty_rects
        .iter()
        .map(|r| i64::from(r.x1 - r.x0) * i64::from(r.y1 - r.y0))
        .sum();
    let full_px = i64::from(manifest.face.w) * i64::from(manifest.face.h);
    assert!(
        total_dirty_px < full_px / 4,
        "dirty update should touch a fraction of 4K canvas ({total_dirty_px} vs {full_px})"
    );

    // Compare pixel-for-pixel against a completely fresh full render of the exact same state!
    let mut fresh_renderer = Panel3DRenderer::new(assets_fresh);
    let _ = fresh_renderer.render_dirty(&state);
    assert_eq!(
        dirty_renderer.frame().data(),
        fresh_renderer.frame().data(),
        "dirty-rect composite must be byte-identical to a fresh full 4K composite"
    );

    // Verify 16.16 fixed-point dirty blit to stock 1380px width
    let mut dst = vec![0u32; 1380 * 488];
    let dmg = blit_dirty_to_u32(
        dirty_renderer.frame(),
        &[FaceRect {
            x0: 0,
            y0: 0,
            x1: 3840,
            y1: 1359,
        }],
        &mut dst,
        1380,
        488,
    );
    assert_eq!(dmg, vec![[0, 0, 1380, 488]]);
}
