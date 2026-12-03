//! Render the Pneumatic Works Stage 2 native-4K composites and the vst-3d-ui §6 1:1 crops
//! through the production `Panel3DRenderer`, with the live display text drawn on top.
//!
//! cargo run --locked -p ca72-panel --example render_pneumatic_stage2 -- [pack_dir] [out_dir]

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::time::Instant;

use ca72_panel::panel3d::{Panel3DAssets, Panel3DRenderer, Panel3DState, blit_dirty_to_u32};
use ca72_panel::strip;
use resvg::tiny_skia::{Color, IntRect, Pixmap, PixmapPaint, Transform};
use serde::Deserialize;

#[derive(Deserialize)]
struct Stage2 {
    px_per_unit: f64,
    displays: BTreeMap<String, Display>,
}

#[derive(Deserialize)]
struct Display {
    rect_px: [f32; 4],
    sample: String,
}

struct Panel {
    renderer: Panel3DRenderer,
    state: Panel3DState,
    stage2: Stage2,
}

impl Panel {
    fn index(&self, param: &str) -> usize {
        self.renderer
            .manifest()
            .controls
            .iter()
            .position(|c| c.param == param)
            .unwrap_or_else(|| panic!("no control {param}"))
    }

    fn pos(&self, param: &str) -> [f32; 2] {
        self.renderer.manifest().controls[self.index(param)].pos
    }

    fn set(&mut self, param: &str, value: f32) {
        let i = self.index(param);
        self.state.values[i] = value;
    }

    /// The live frame plus the display text the runtime draws over the glass.
    fn frame(&mut self, texts: &BTreeMap<&str, &str>) -> Pixmap {
        self.renderer.render_dirty(&self.state);
        let mut frame = self.renderer.frame().clone();
        for (id, display) in &self.stage2.displays {
            let text = texts.get(id.as_str()).copied().unwrap_or(&display.sample);
            let [x0, y0, x1, y1] = display.rect_px;
            let size = ((x1 - x0).round() as u32, (y1 - y0).round() as u32);
            if let Some(ink) = strip::mpe::screen_overlay(self.stage2.px_per_unit, size, text) {
                frame.draw_pixmap(
                    x0.round() as i32,
                    y0.round() as i32,
                    ink.as_ref(),
                    &PixmapPaint::default(),
                    Transform::identity(),
                    None,
                );
            }
        }
        frame
    }
}

fn crop(src: &Pixmap, cx: f32, cy: f32, w: u32, h: u32) -> Pixmap {
    let x = (cx - w as f32 / 2.0)
        .round()
        .clamp(0.0, (src.width() - w) as f32) as i32;
    let y = (cy - h as f32 / 2.0)
        .round()
        .clamp(0.0, (src.height() - h) as f32) as i32;
    src.clone_rect(IntRect::from_xywh(x, y, w, h).expect("crop rect"))
        .expect("crop inside face")
}

fn strip_of(tiles: &[Pixmap]) -> Pixmap {
    let gap = 8;
    let w = tiles.iter().map(Pixmap::width).sum::<u32>() + gap * (tiles.len() as u32 - 1);
    let h = tiles.iter().map(Pixmap::height).max().unwrap_or(1);
    let mut out = Pixmap::new(w, h).expect("strip");
    out.fill(Color::from_rgba8(24, 22, 20, 255));
    let mut x = 0;
    for tile in tiles {
        out.draw_pixmap(
            x as i32,
            0,
            tile.as_ref(),
            &PixmapPaint::default(),
            Transform::identity(),
            None,
        );
        x += tile.width() + gap;
    }
    out
}

fn save(px: &Pixmap, dir: &Path, name: &str) {
    let path = dir.join(name);
    px.save_png(&path)
        .unwrap_or_else(|e| panic!("save {}: {e}", path.display()));
    println!("wrote {}", path.display());
}

fn main() {
    let mut args = std::env::args().skip(1);
    let pack = args
        .next()
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("crates/ca72-panel/assets/pneumatic-works"));
    let out = args.next().map(PathBuf::from).unwrap_or_else(|| {
        PathBuf::from("/home/idlewile/plugin-ui-renders/ca-72/pneumatic-works/stage-2")
    });
    let crops = out.join("crops");
    std::fs::create_dir_all(&crops).expect("output folder");

    let assets = Panel3DAssets::load_from_dir(&pack).expect("load Pneumatic Works pack");
    save(&assets.face, &out, "backdrop-4k-bare.png");
    let stage2: Stage2 = serde_json::from_str(
        &std::fs::read_to_string(pack.join("stage2-manifest.json")).expect("stage2-manifest"),
    )
    .expect("parse stage2-manifest");
    let state = Panel3DState::from_defaults(&assets.manifest);
    let mut p = Panel {
        renderer: Panel3DRenderer::new(assets),
        state,
        stage2,
    };
    let none = BTreeMap::new();

    // Stage 1 pose, pilot lit.
    let stage1 = p.frame(&none);
    save(&stage1, &out, "composite-4k-stage1-pose.png");

    // Section crops at 1:1.
    let cutoff = p.pos("cutoff");
    let contour = p.pos("contour_amount");
    let seam_w = (contour[0] - cutoff[0] + 300.0) as u32;
    save(
        &crop(
            &stage1,
            (cutoff[0] + contour[0]) / 2.0,
            cutoff[1] + 20.0,
            seam_w,
            300,
        ),
        &crops,
        "crop-1to1-knob-seams-filter.png",
    );
    let osc = p.pos("osc2_frequency");
    save(
        &crop(&stage1, osc[0] - 120.0, osc[1], 900, 760),
        &crops,
        "crop-1to1-sources.png",
    );
    let mixer = p.pos("osc2_on");
    save(
        &crop(&stage1, mixer[0] - 150.0, mixer[1] + 180.0, 700, 820),
        &crops,
        "crop-1to1-mixer-leads.png",
    );
    let quality = p.pos("quality");
    save(
        &crop(&stage1, quality[0] + 120.0, quality[1] - 150.0, 760, 760),
        &crops,
        "crop-1to1-main-out.png",
    );

    // Live dirty-rect cost of a knob drag.
    let i = p.index("cutoff");
    let start = p.state.values[i];
    let mut worst = 0.0f64;
    let mut total = 0.0f64;
    let mut dirty_px = 0i64;
    let mut window = vec![0u32; 1480 * 517];
    for step in 0..120 {
        p.state.values[i] = (start + step as f32 * 0.0037).fract();
        let t = Instant::now();
        let dirty = p.renderer.render_dirty(&p.state);
        blit_dirty_to_u32(p.renderer.frame(), &dirty, &mut window, 1480, 517);
        let ms = t.elapsed().as_secs_f64() * 1e3;
        worst = worst.max(ms);
        total += ms;
        dirty_px += dirty
            .iter()
            .map(|r| i64::from((r.x1 - r.x0) * (r.y1 - r.y0)))
            .sum::<i64>();
    }
    p.state.values[i] = start;
    println!(
        "knob drag: mean {:.3} ms, worst {:.3} ms, {} dirty px/frame",
        total / 120.0,
        worst,
        dirty_px / 120
    );
    p.renderer.render_dirty(&p.state);
    let idle = Instant::now();
    let unchanged = p.renderer.render_dirty(&p.state);
    println!(
        "idle frame: {:.4} ms, {} rects",
        idle.elapsed().as_secs_f64() * 1e3,
        unchanged.len()
    );

    // §6 (3): mid-frame rotational blend strip, t = 0, .25, .5, .75, 1 between two frames.
    let frames = 48.0;
    let base = (start * frames).floor() / frames;
    let tiles: Vec<_> = [0.0, 0.25, 0.5, 0.75, 1.0]
        .iter()
        .map(|t| {
            p.state.values[i] = base + t / frames;
            crop(&p.frame(&none), cutoff[0], cutoff[1], 240, 240)
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-rotation-blend-t0-25-50-75-100.png",
    );
    let tiles: Vec<_> = [0.0, 0.25, 0.5, 0.75, 1.0]
        .iter()
        .map(|v| {
            p.state.values[i] = *v;
            crop(&p.frame(&none), cutoff[0], cutoff[1], 240, 240)
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-knob-sweep-0-25-50-75-100.png",
    );
    p.state.values[i] = start;

    // §6 (2): pilot lamp brightness strip 0 / 22 / 55 / 100 %.
    let lamp = p.renderer.manifest().lamps[0].pos;
    let tiles: Vec<_> = [0.0, 0.22, 0.55, 1.0]
        .iter()
        .map(|d| {
            p.state.lamp_drives[0] = *d;
            crop(&p.frame(&none), lamp[0], lamp[1], 160, 160)
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-pilot-lamp-0-22-55-100.png",
    );
    p.state.lamp_drives[0] = 0.8;

    // Detented selectors, rockers, buttons, QUALITY and the OVERLOAD meter in every state.
    let range = p.pos("osc1_range");
    let tiles: Vec<_> = (0..6)
        .map(|s| {
            p.set("osc1_range", s as f32 / 5.0);
            crop(&p.frame(&none), range[0], range[1], 240, 240)
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-selector-osc1-range-6-detents.png",
    );
    let shape = p.pos("filter_shape");
    let tiles: Vec<_> = (0..4)
        .map(|s| {
            p.set("filter_shape", s as f32 / 3.0);
            crop(&p.frame(&none), shape[0], shape[1], 240, 240)
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-selector-filter-mode-4-detents.png",
    );

    let mut tiles = Vec::new();
    for (param, w, h) in [
        ("osc1_on", 240, 180),
        ("a440", 240, 180),
        ("main_output", 240, 180),
        ("noise_type", 180, 250),
        ("osc3_control", 180, 250),
        ("power", 180, 250),
    ] {
        let at = p.pos(param);
        for v in [0.0, 1.0] {
            p.set(param, v);
            tiles.push(crop(&p.frame(&none), at[0], at[1], w, h));
        }
    }
    save(&strip_of(&tiles), &crops, "crop-1to1-rockers-off-on.png");
    p.set("power", 1.0);

    let mut tiles = Vec::new();
    for param in [
        "osc1_shape_mod",
        "osc2_timed",
        "rail.prev",
        "rail.save",
        "standalone.panic",
    ] {
        let at = p.pos(param);
        for v in [0.0, 1.0] {
            p.set(param, v);
            tiles.push(crop(&p.frame(&none), at[0], at[1], 200, 120));
        }
        p.set(param, 0.0);
    }
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-buttons-released-pressed.png",
    );

    let indicator = p
        .renderer
        .manifest()
        .quality_opening
        .expect("quality opening");
    let tiles: Vec<_> = [0.0, 0.5, 1.0]
        .iter()
        .map(|v| {
            p.set("quality", *v);
            crop(
                &p.frame(&none),
                (quality[0] + indicator[0]) / 2.0,
                (quality[1] + indicator[1]) / 2.0,
                520,
                300,
            )
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-quality-lo-hi-ultra.png",
    );
    p.set("quality", 0.5);

    let gauge = p.pos("overload");
    let tiles: Vec<_> = [0.0, 0.25, 0.5, 0.75, 1.0]
        .iter()
        .map(|v| {
            p.set("overload", *v);
            crop(&p.frame(&none), gauge[0], gauge[1], 150, 150)
        })
        .collect();
    save(
        &strip_of(&tiles),
        &crops,
        "crop-1to1-overload-meter-sweep.png",
    );

    // Alternate performance state: every control moved, live text changed.
    let controls: Vec<_> = p
        .renderer
        .manifest()
        .controls
        .iter()
        .map(|c| (c.param.clone(), c.kind.clone(), c.default, c.steps))
        .collect();
    for (n, (param, kind, default, steps)) in controls.iter().enumerate() {
        let v = match kind.as_str() {
            "knob" => (n as f32 * 0.377 + 0.13).fract(),
            "selector" => {
                let s = steps.unwrap_or(2).max(2) - 1;
                ((n % (s + 1)) as f32) / s as f32
            }
            "toggle" => 0.0,
            "meter" => 0.86,
            _ => {
                let rail_page = param.starts_with("rail.") && param != "rail.lfo";
                if rail_page || *default >= 0.5 {
                    0.0
                } else {
                    1.0
                }
            }
        };
        p.set(param, v);
    }
    p.set("power", 1.0);
    p.state.lamp_drives[0] = 1.0;
    let texts = BTreeMap::from([
        ("rail.name", "Brass Lead 07"),
        ("standalone.tempo", "96 BPM"),
    ]);
    let alt = p.frame(&texts);
    save(&alt, &out, "composite-4k-alternate-state.png");
    let name = &p.stage2.displays["rail.name"].rect_px;
    save(
        &crop(
            &alt,
            (name[0] + name[2]) / 2.0,
            (name[1] + name[3]) / 2.0,
            1900,
            140,
        ),
        &crops,
        "crop-1to1-rail-display-live-text.png",
    );
    let tempo = &p.stage2.displays["standalone.tempo"].rect_px;
    save(
        &crop(
            &alt,
            (tempo[0] + tempo[2]) / 2.0 + 150.0,
            (tempo[1] + tempo[3]) / 2.0,
            900,
            140,
        ),
        &crops,
        "crop-1to1-standalone-tempo-and-buttons.png",
    );
    save(
        &crop(&alt, osc[0] - 120.0, osc[1], 900, 760),
        &crops,
        "crop-1to1-sources-alternate.png",
    );

    // The window as a host would show it: dirty-rect blit to a 1480-px softbuffer.
    p.renderer.invalidate_all();
    let dirty = p.renderer.render_dirty(&p.state);
    let (ww, wh) = (1480u32, (1480.0 * 1340.0 / 3840.0_f32).round() as u32);
    let mut buf = vec![0u32; (ww * wh) as usize];
    blit_dirty_to_u32(p.renderer.frame(), &dirty, &mut buf, ww, wh);
    let mut win = Pixmap::new(ww, wh).expect("window");
    for (px, rgb) in win.pixels_mut().iter_mut().zip(&buf) {
        let [_, r, g, b] = rgb.to_be_bytes();
        *px = resvg::tiny_skia::PremultipliedColorU8::from_rgba(r, g, b, 255).expect("opaque");
    }
    save(&win, &out, "window-1480-softbuffer-blit.png");
}
