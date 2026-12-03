//! Render Brass Orrery Stage 2 native-4K composites and mandatory §6 1:1 verification crops
//! through the real Rust `OrreryRenderer` compositor.
//!
//! Usage:
//!   cargo run --locked -p ca72-panel --example render_orrery_stage2 -- <out_dir>

use std::path::{Path, PathBuf};
use std::sync::Arc;

use ca72_panel::orrery3d::{BadgeState, OrreryPack, OrreryRenderer, OrreryScene, crop_pixmap};
use resvg::tiny_skia::{Color, Pixmap, PixmapPaint, Transform};

fn save(pm: &Pixmap, path: &Path) {
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent).expect("create crop directory");
    }
    pm.save_png(path).expect("write PNG");
    println!("Wrote {} ({}x{})", path.display(), pm.width(), pm.height());
}

fn paste(dst: &mut Pixmap, src: &Pixmap, x: i32, y: i32) {
    dst.draw_pixmap(
        x,
        y,
        src.as_ref(),
        &PixmapPaint::default(),
        Transform::identity(),
        None,
    );
}

fn main() {
    let out_dir = std::env::args()
        .nth(1)
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("orrery-stage2-out"));
    let crops_dir = out_dir.join("crops");
    std::fs::create_dir_all(&crops_dir).expect("create output dir");

    let pack = Arc::new(OrreryPack::embedded().expect("load embedded Brass Orrery Stage 2 pack"));
    assert_eq!(
        pack.max_atlas_border_alpha(),
        0,
        "all calibrated atlases must have border_max == 0"
    );

    // 1. Bare static backdrop (0 moving controls baked).
    save(&pack.face, &out_dir.join("backdrop-bare-4k.png"));

    // 2. Full-4K composite: default operating state.
    let mut renderer = OrreryRenderer::new(Arc::clone(&pack)).expect("init renderer");
    let default_scene = OrreryScene::default_operating();
    let dirty_first = renderer.render_dirty(&default_scene);
    assert!(!dirty_first.is_empty());
    let dirty_idle = renderer.render_dirty(&default_scene);
    assert!(dirty_idle.is_empty(), "idle frame must return 0 dirty rects");
    let default_frame = renderer.frame().clone();
    save(&default_frame, &out_dir.join("composite-default-4k.png"));

    // 3. Full-4K composite: alternate showcase state.
    let alt_scene = OrreryScene::alternate_showcase();
    let _dirty_alt = renderer.render_dirty(&alt_scene);
    let alt_frame = renderer.frame().clone();
    save(&alt_frame, &out_dir.join("composite-alt-states-4k.png"));

    // 4. Mandatory §6 1:1 verification crops.
    // Crop 1: OSC 3 CONTROL clearance vs FREQUENCY scale dot + selector legends.
    let c1 = crop_pixmap(&default_frame, 1520, 320, 740, 620).expect("crop 01");
    save(&c1, &crops_dir.join("crop-01-osc3-clearance.png"));

    // Crop 2: Adjacent knobs seam check (emphasis, contour_amount, filter envelope).
    let c2 = crop_pixmap(&default_frame, 960, 1280, 760, 720).expect("crop 02");
    save(&c2, &crops_dir.join("crop-02-knob-seams.png"));

    // Crop 3: Central Cutoff knob over smoked-blue optical glass aperture + graticule.
    let c3 = crop_pixmap(&default_frame, 980, 880, 580, 560).expect("crop 03");
    save(&c3, &crops_dir.join("crop-03-filter-aperture-cutoff.png"));

    // Crop 4: Horizontal & vertical rocker paddles OFF vs ON on actual blued steel.
    let steel_bg = crop_pixmap(&pack.face, 2320, 140, 280, 160).expect("steel patch");
    let mut c4 = Pixmap::new(820, 320).expect("crop 04");
    c4.fill(Color::from_rgba8(20, 30, 38, 255));
    for row in 0..2 {
        for col in 0..3 {
            paste(&mut c4, &steel_bg, col * 280, row * 160);
        }
    }
    let rh_off = pack.extract_frame("rocker_horiz", 0).expect("rh off");
    let rh_on = pack.extract_frame("rocker_horiz", 1).expect("rh on");
    let rp_off = pack.extract_frame("rocker_power", 0).expect("rp off");
    let rp_on = pack.extract_frame("rocker_power", 1).expect("rp on");
    let rn_w = pack.extract_frame("rocker_noise", 0).expect("rn white");
    let rn_p = pack.extract_frame("rocker_noise", 1).expect("rn pink");
    paste(&mut c4, &rh_off, 24, 24);
    paste(&mut c4, &rh_on, 24, 168);
    paste(&mut c4, &rp_off, 260, 56);
    paste(&mut c4, &rp_on, 412, 56);
    paste(&mut c4, &rn_w, 560, 64);
    paste(&mut c4, &rn_p, 688, 64);
    save(&c4, &crops_dir.join("crop-04-paddles-on-off.png"));

    // Crop 5: Mandatory §6 5-stage mid-frame knob rotational blend strip (t = 0.0, 0.25, 0.50, 0.75, 1.0).
    let tile_bg = crop_pixmap(&pack.face, 2340, 190, 224, 224).expect("knob steel tile");
    let mut c5 = Pixmap::new(224 * 5, 224).expect("crop 05");
    for (i, frac) in [0.0f32, 0.25, 0.50, 0.75, 1.0].iter().enumerate() {
        let v = (24.0 + *frac) / 48.0; // Interpolating smoothly between frame 24 (0 deg) and frame 25 (+5.92 deg).
        let knob = pack
            .render_knob_interpolated("knob_std", v)
            .expect("interpolated knob");
        let ox = (i as i32) * 224;
        paste(&mut c5, &tile_bg, ox, 0);
        paste(&mut c5, &knob, ox + 8, 8);
    }
    save(&c5, &crops_dir.join("crop-05-knob-rotation-blend.png"));

    // Crop 6: Mandatory §6 4-stage linear-light lamp brightness strip (0% / 22% / 55% / 100% overload + power off/on).
    let ov = pack.control("overload").expect("overload control").clone();
    let pw = pack.control("power_lamp").expect("power_lamp control").clone();
    let tile = 192u32;
    let mut c6 = Pixmap::new(tile * 6, tile).expect("crop 06");
    let ov_x0 = (ov.pos_px[0] - tile as f32 * 0.5).round() as u32;
    let ov_y0 = (ov.pos_px[1] - tile as f32 * 0.5).round() as u32;
    let pw_x0 = (pw.pos_px[0] - tile as f32 * 0.5).round() as u32;
    let pw_y0 = (pw.pos_px[1] - tile as f32 * 0.5).round() as u32;
    for (i, drive) in [0.0f32, 0.22, 0.55, 1.0].iter().enumerate() {
        let mut cell = crop_pixmap(&pack.face, ov_x0, ov_y0, tile, tile).expect("ov tile");
        OrreryPack::render_lamp_linear(&mut cell, tile as f32 * 0.5, tile as f32 * 0.5, ov.hit_px[0], *drive);
        paste(&mut c6, &cell, (i as u32 * tile) as i32, 0);
    }
    for (i, drive) in [0.0f32, 0.92].iter().enumerate() {
        let mut cell = crop_pixmap(&pack.face, pw_x0, pw_y0, tile, tile).expect("pw tile");
        OrreryPack::render_lamp_linear(&mut cell, tile as f32 * 0.5, tile as f32 * 0.5, pw.hit_px[0], *drive);
        paste(&mut c6, &cell, ((4 + i as u32) * tile) as i32, 0);
    }
    save(&c6, &crops_dir.join("crop-06-lamps-linear-light.png"));

    // Crop 7: Wheels, reversible badge (CA-72 / turning / Model DEEZ), strip buttons & tooltip.
    let mut turning_scene = default_scene.clone();
    turning_scene.badge = BadgeState::Turning;
    renderer.render_dirty(&turning_scene);
    let turning_frame = renderer.frame().clone();

    let badge_ca72 = crop_pixmap(&default_frame, 2600, 270, 690, 170).expect("badge ca72");
    let badge_turn = crop_pixmap(&turning_frame, 2600, 270, 690, 170).expect("badge turning");
    let badge_deez = crop_pixmap(&alt_frame, 2600, 270, 690, 170).expect("badge deez");
    let wheels_alt = crop_pixmap(&alt_frame, 2320, 1580, 480, 440).expect("wheels alt");
    let strip_alt = crop_pixmap(&alt_frame, 280, 2220, 1520, 220).expect("strip alt");
    let tip_alt = crop_pixmap(&alt_frame, 2740, 1940, 660, 140).expect("tooltip alt");

    let mut c7 = Pixmap::new(1520, 860).expect("crop 07");
    c7.fill(Color::from_rgba8(18, 26, 33, 255));
    paste(&mut c7, &badge_ca72, 16, 16);
    paste(&mut c7, &badge_turn, 16, 200);
    paste(&mut c7, &badge_deez, 16, 384);
    paste(&mut c7, &wheels_alt, 728, 16);
    paste(&mut c7, &tip_alt, 728, 476);
    paste(&mut c7, &strip_alt, 0, 636);
    save(&c7, &crops_dir.join("crop-07-wheels-strip-badge.png"));

    // Crop 8: Single-light seam audit region (astrolabe <-> right sidecar <-> voice strip).
    let c8 = crop_pixmap(&default_frame, 1940, 920, 820, 1480).expect("crop 08");
    save(&c8, &crops_dir.join("crop-08-seam-astrolabe-sidecar.png"));
}
