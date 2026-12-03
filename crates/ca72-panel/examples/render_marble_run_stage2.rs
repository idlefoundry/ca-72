//! Render CA-72 Marble Run Stage 2 native-4K upper composite and mandatory §6 1:1 crops
//! directly through the production Rust `Panel3DRenderer`.
//!
//! Usage:
//!   cargo run --locked -p ca72-panel --example render_marble_run_stage2 -- [pack_dir] [out_dir]

use std::path::PathBuf;
use std::time::Instant;

use ca72_panel::panel3d::{
    DragController, FaceRect, Panel3DAssets, Panel3DRenderer, Panel3DState, blit_dirty_to_u32,
    render_knob_smooth, render_lamp_linear,
};
use ca72_panel::ultra::Opening;
use resvg::tiny_skia::{Color, Pixmap};

fn crop_pixmap(src: &Pixmap, x0: u32, y0: u32, w: u32, h: u32) -> Pixmap {
    let x1 = (x0 + w).min(src.width());
    let y1 = (y0 + h).min(src.height());
    let cw = x1.saturating_sub(x0).max(1);
    let ch = y1.saturating_sub(y0).max(1);
    let mut out = Pixmap::new(cw, ch).expect("crop pixmap");
    let sw = src.width() as usize;
    let sd = src.data();
    let dd = out.data_mut();
    for y in 0..ch as usize {
        let s_off = ((y0 as usize + y) * sw + x0 as usize) * 4;
        let d_off = y * cw as usize * 4;
        dd[d_off..d_off + cw as usize * 4].copy_from_slice(&sd[s_off..s_off + cw as usize * 4]);
    }
    out
}

fn blit_over(dst: &mut Pixmap, src: &Pixmap, ox: u32, oy: u32) {
    let dw = dst.width() as usize;
    let dh = dst.height() as usize;
    let sw = src.width() as usize;
    let sh = src.height() as usize;
    let sd = src.data();
    let dd = dst.data_mut();
    for y in 0..sh {
        let dy = oy as usize + y;
        if dy >= dh {
            continue;
        }
        let s_row = y * sw * 4;
        let d_row = (dy * dw + ox as usize) * 4;
        let max_w = sw.min(dw.saturating_sub(ox as usize));
        for x in 0..max_w {
            let si = s_row + x * 4;
            let a = sd[si + 3];
            if a == 0 {
                continue;
            }
            let di = d_row + x * 4;
            if a == 255 {
                dd[di..di + 4].copy_from_slice(&sd[si..si + 4]);
            } else {
                let keep = 255 - u16::from(a);
                for c in 0..4 {
                    let prod = u16::from(dd[di + c]) * keep + 128;
                    let blend = ((prod + (prod >> 8)) >> 8) as u8;
                    dd[di + c] = sd[si + c].saturating_add(blend);
                }
            }
        }
    }
}

fn main() {
    let pack_dir = std::env::args()
        .nth(1)
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("crates/ca72-panel/assets/marble-run"));
    let out_dir = std::env::args()
        .nth(2)
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            PathBuf::from("/home/idlewile/plugin-ui-renders/ca-72/marble-run/stage-2")
        });

    let comp_dir = out_dir.join("composites");
    let crops_dir = out_dir.join("crops");
    std::fs::create_dir_all(&comp_dir).expect("create composites dir");
    std::fs::create_dir_all(&crops_dir).expect("create crops dir");

    let t0 = Instant::now();
    let assets = Panel3DAssets::load_from_dir(&pack_dir).expect("load Marble Run Stage 2 pack");
    println!(
        "Loaded Marble Run Stage 2 pack ({}x{}, {} atlases, {} controls, {} lamps) in {:.1} ms",
        assets.face.width(),
        assets.face.height(),
        assets.atlases.len(),
        assets.manifest.controls.len(),
        assets.manifest.lamps.len(),
        t0.elapsed().as_secs_f64() * 1000.0
    );

    let face_copy = assets.face.clone();
    let manifest = assets.manifest.clone();
    let knob_big_atlas = assets.atlases["knob_big"].clone();
    let knob_big_spec = manifest.sprites["knob_big"].clone();
    let sel6_atlas = assets.atlases["knob_selector_6"].clone();
    let sel6_spec = manifest.sprites["knob_selector_6"].clone();
    let sel4_atlas = assets.atlases["knob_selector_4"].clone();
    let sel4_spec = manifest.sprites["knob_selector_4"].clone();

    let mut renderer = Panel3DRenderer::new(assets);
    let mut state = Panel3DState::from_defaults(&manifest);

    // Musical Marble Run patch including fractional mid-frame knob positions (Catmull-Rom test!)
    let patch: &[(&str, f32)] = &[
        ("tune", 0.50),
        ("osc_mod", 1.0),
        ("glide", 0.22),
        ("mod_mix", 0.61),
        ("osc1_range", 0.40),
        ("osc2_range", 0.60),
        ("osc3_range", 0.20),
        ("osc2_frequency", 0.5104), // exact mid-frame t=0.5 between frames 24 & 25!
        ("osc3_frequency", 0.3854), // fractional mid-frame!
        ("osc1_waveform", 0.40),
        ("osc2_waveform", 0.60),
        ("osc3_waveform", 0.80),
        ("osc3_control", 1.0),
        ("osc2_timed", 1.0),
        ("osc3_timed", 0.0),
        ("osc1_shape_mod", 1.0),
        ("osc2_shape_mod", 0.0),
        ("osc3_shape_mod", 0.0),
        ("osc1_volume", 0.78),
        ("osc1_on", 1.0),
        ("osc2_volume", 0.65),
        ("osc2_on", 1.0),
        ("osc3_volume", 0.52),
        ("osc3_on", 0.0),
        ("noise_volume", 0.24),
        ("noise_on", 0.0),
        ("noise_type", 1.0),
        ("ext_volume", 0.38),
        ("ext_on", 1.0),
        ("cutoff", 0.635),
        ("emphasis", 0.39),
        ("contour_amount", 0.54),
        ("filter_mode", 0.0),
        ("filter_poles", 1.0),
        ("filter_mod", 1.0),
        ("keyboard_control_1", 1.0),
        ("keyboard_control_2", 0.0),
        ("filter_attack", 0.11),
        ("filter_decay", 0.48),
        ("filter_sustain", 0.36),
        ("loudness_attack", 0.08),
        ("loudness_decay", 0.53),
        ("loudness_sustain", 0.74),
        ("volume", 0.76),
        ("main_output", 1.0),
        ("feedback", 0.26),
        ("a440", 0.0),
        ("quality", 0.5),
        ("power", 1.0),
    ];
    for &(param, val) in patch {
        state.set_control(&manifest, param, val);
    }
    state.set_lamp(&manifest, "power", 0.78);
    state.set_lamp(&manifest, "overload", 0.0);

    let t_full = Instant::now();
    let initial_dirty = renderer.render_dirty(&state);
    println!(
        "Rust full 4K composite: {:.2} ms ({} dirty rects)",
        t_full.elapsed().as_secs_f64() * 1000.0,
        initial_dirty.len()
    );

    // 1. Full 4K Rust-composited upper panel (3840x1359)
    let upper_path = comp_dir.join("rust-upper-4k.png");
    renderer
        .frame()
        .save_png(&upper_path)
        .expect("save rust-upper-4k");
    println!("Saved {}", upper_path.display());

    // 2. Mandatory §6 1:1 crops from the Rust 4K composite
    // Crop A: Oscillators knob-to-knob seams (RANGE, big FREQUENCY, WAVEFORM, TIMED, SHAPE MOD)
    crop_pixmap(renderer.frame(), 370, 210, 860, 1080)
        .save_png(crops_dir.join("crop-s6-knob-seams.png"))
        .expect("save crop-s6-knob-seams");

    // Crop B: Mixer rockers, knobs, cobalt tracks, MIX collector, NOISE/EXT, OVERLOAD jewel
    crop_pixmap(renderer.frame(), 1140, 210, 760, 1110)
        .save_png(crops_dir.join("crop-s6-rockers-mixer.png"))
        .expect("save crop-s6-rockers-mixer");

    // Crop C: Filter knobs, 4-way selectors (MODE, POLES), rockers, Filter Envelope
    crop_pixmap(renderer.frame(), 1820, 210, 820, 1060)
        .save_png(crops_dir.join("crop-s6-filter-envelopes.png"))
        .expect("save crop-s6-filter-envelopes");

    // Crop D: Output marble catch cup, VOLUME, FEEDBACK, PHONES, QUALITY toggle & opening, POWER toggle & lamp
    crop_pixmap(renderer.frame(), 3040, 210, 800, 1149)
        .save_png(crops_dir.join("crop-s6-output-marble-power.png"))
        .expect("save crop-s6-output-marble-power");

    // 3. §6 Strip: 4-stage multi-brightness linear-light lamp strip (0% / 22% / 55% / 100%)
    // Top row = POWER amber jewel, Bottom row = OVERLOAD red jewel
    let tile = 160u32;
    let stages = [0.0f32, 0.22, 0.55, 1.0];
    let mut lamp_strip = Pixmap::new(tile * 4, tile * 2).expect("lamp strip");
    lamp_strip.fill(Color::from_rgba8(242, 234, 219, 255));
    for (row, lamp) in manifest.lamps.iter().enumerate() {
        let lx = lamp.pos[0].round() as i32;
        let ly = lamp.pos[1].round() as i32;
        let sx = (lx - (tile as i32 / 2)).max(0) as u32;
        let sy = (ly - (tile as i32 / 2)).max(0) as u32;
        for (col, &drive) in stages.iter().enumerate() {
            let mut tile_px = crop_pixmap(&face_copy, sx, sy, tile, tile);
            let mut local_lamp = lamp.clone();
            local_lamp.pos = [lamp.pos[0] - sx as f32, lamp.pos[1] - sy as f32];
            let clip = FaceRect {
                x0: 0,
                y0: 0,
                x1: tile as i32,
                y1: tile as i32,
            };
            render_lamp_linear(&mut tile_px, &local_lamp, drive, clip);
            blit_over(
                &mut lamp_strip,
                &tile_px,
                col as u32 * tile,
                row as u32 * tile,
            );
        }
    }
    lamp_strip
        .save_png(crops_dir.join("strip-s6-lamp-brightness.png"))
        .expect("save strip-s6-lamp-brightness");

    // 4. §6 Strip: 5-stage Catmull-Rom bicubic rotational blend (t = 0.0 / 0.25 / 0.5 / 0.75 / 1.0)
    let cw = knob_big_spec.cell_w;
    let ch = knob_big_spec.cell_h;
    let mut rot_strip = Pixmap::new(cw * 5, ch).expect("rot strip");
    rot_strip.fill(Color::from_rgba8(242, 234, 219, 255));
    let base_frame = 24.0f32;
    let denom = (knob_big_spec.frames - 1) as f32;
    for (i, t) in [0.0f32, 0.25, 0.50, 0.75, 1.0].iter().enumerate() {
        let val = (base_frame + t) / denom;
        let cell =
            render_knob_smooth(&knob_big_atlas, &knob_big_spec, val, 1.0).expect("knob smooth");
        blit_over(&mut rot_strip, &cell, i as u32 * cw, 0);
    }
    rot_strip
        .save_png(crops_dir.join("strip-s6-knob-rotation.png"))
        .expect("save strip-s6-knob-rotation");

    // 5. §6 Strip: Selector detents (Row 1 = 6-way RANGE/WAVEFORM, Row 2 = 4-way FILTER MODE/POLES)
    let sw = sel6_spec.cell_w;
    let sh = sel6_spec.cell_h;
    let mut sel_strip = Pixmap::new(sw * 6, sh * 2).expect("selector strip");
    sel_strip.fill(Color::from_rgba8(242, 234, 219, 255));
    for i in 0..6u32 {
        let cell = render_knob_smooth(&sel6_atlas, &sel6_spec, i as f32 / 5.0, 1.0).expect("sel6");
        blit_over(&mut sel_strip, &cell, i * sw, 0);
    }
    for i in 0..4u32 {
        let cell = render_knob_smooth(&sel4_atlas, &sel4_spec, i as f32 / 3.0, 1.0).expect("sel4");
        blit_over(&mut sel_strip, &cell, i * sw, sh);
    }
    sel_strip
        .save_png(crops_dir.join("strip-s6-selector-detents.png"))
        .expect("save strip-s6-selector-detents");

    // 6. §6 Strip: QUALITY LO / HI / ULTRA modes through the live opening + toggle
    let q_x = 3070u32;
    let q_y = 1120u32;
    let q_w = 480u32;
    let q_h = 230u32;
    let mut qual_strip = Pixmap::new(q_w * 3, q_h).expect("quality strip");
    for (idx, (q_val, opening)) in [
        (
            0.0f32,
            Opening {
                hamster: 1.0,
                asleep: 1.0,
                ..Opening::default()
            },
        ),
        (
            0.5f32,
            Opening {
                lamp: 1.0,
                ..Opening::default()
            },
        ),
        (
            1.0f32,
            Opening {
                coil: 1.0,
                ..Opening::default()
            },
        ),
    ]
    .into_iter()
    .enumerate()
    {
        state.set_control(&manifest, "quality", q_val);
        state.quality_opening = Some(opening);
        let _ = renderer.render_dirty(&state);
        let sub = crop_pixmap(renderer.frame(), q_x, q_y, q_w, q_h);
        blit_over(&mut qual_strip, &sub, idx as u32 * q_w, 0);
    }
    qual_strip
        .save_png(crops_dir.join("strip-s6-quality-modes.png"))
        .expect("save strip-s6-quality-modes");

    // 7. Dirty-rect latency & pixel-exactness verification + DragController check
    let idle_dirty = renderer.render_dirty(&state);
    assert!(
        idle_dirty.is_empty(),
        "idle frame must produce 0 dirty rects"
    );

    let mut drag = DragController::default();
    let cutoff = manifest
        .controls
        .iter()
        .find(|c| c.param == "cutoff")
        .expect("cutoff control");
    assert!(
        drag.begin_drag(&manifest, &mut state, cutoff.pos[0], cutoff.pos[1])
            .is_some()
    );
    let mut dst_buf = vec![0u32; 1380 * 488];
    let t_drag = Instant::now();
    let mut total_dmg_px = 0u64;
    for _ in 0..30 {
        drag.update_drag(&manifest, &mut state, 0.0, -2.5, false);
        let dirty = renderer.render_dirty(&state);
        let dmg = blit_dirty_to_u32(renderer.frame(), &dirty, &mut dst_buf, 1380, 488);
        for d in dmg {
            total_dmg_px += u64::from(d[2]) * u64::from(d[3]);
        }
    }
    drag.end_drag(&manifest, &mut state);
    let avg_ms = t_drag.elapsed().as_secs_f64() * 1000.0 / 30.0;
    println!(
        "30-frame cutoff dirty drag + 16.16 blit: avg {:.2} ms/frame, total damaged dst px = {}",
        avg_ms, total_dmg_px
    );
}
