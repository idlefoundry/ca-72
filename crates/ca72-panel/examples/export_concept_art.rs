//! Export CA-72's existing dynamic artwork for a concept proof.
use std::{env, fmt::Write, fs, path::PathBuf};

use ca72_panel::controls::{Dial, Kind, Place};
use ca72_panel::fonts::{FAMILY, Fonts};
use ca72_panel::presets::BarScene;
use ca72_panel::strip::mpe::{readout_overlay, screen_overlay};
use ca72_panel::ultra::{APERTURE, Opening, RING};
use ca72_panel::{Arrangement, Layout, Lettering, Look, Renderer, Scene, Skin, art, keyboard};
use resvg::{
    tiny_skia::{IntRect, Pixmap, Transform},
    usvg,
};

/// Retain the original bezel and face, trimming the stock enamel outside the ring.
fn aperture(image: &mut Pixmap, radius: i32) {
    let width = image.width() as usize;
    let center = f64::from(radius) - 0.5;
    let outer = f64::from(radius) - 1.5;
    for (i, pixel) in image.pixels_mut().iter_mut().enumerate() {
        let x = (i % width) as f64 - center;
        let y = (i / width) as f64 - center;
        if x.hypot(y) > outer {
            *pixel = resvg::tiny_skia::PremultipliedColorU8::TRANSPARENT;
        }
    }
}

fn centered_dots(text: &str, width: u32, scale: f64) -> Pixmap {
    let working_height = 140;
    let mut drawing = screen_overlay(scale, (width, working_height), text).expect("dot matrix");
    // Keep the native lit strokes and their antialiased glow as independent ink. The
    // blank of the same length preserves the grid parity and removes undriven cells.
    let blank_text = " ".repeat(text.chars().count());
    let blank = screen_overlay(scale, (width, working_height), &blank_text).expect("unlit matrix");
    for (pixel, unlit) in drawing.pixels_mut().iter_mut().zip(blank.pixels()) {
        if pixel == unlit {
            *pixel = resvg::tiny_skia::PremultipliedColorU8::TRANSPARENT;
        }
    }
    let (mut left, mut right) = (width, 0);
    let (mut top, mut bottom) = (working_height, 0);
    for (i, pixel) in drawing.pixels().iter().enumerate() {
        if pixel.alpha() == 0 {
            continue;
        }
        let (x, y) = (i as u32 % width, i as u32 / width);
        left = left.min(x);
        right = right.max(x);
        top = top.min(y);
        bottom = bottom.max(y);
    }
    let pad = 3;
    assert!(
        left <= right
            && top <= bottom
            && left >= pad
            && top >= pad
            && right + pad < width
            && bottom + pad < working_height,
        "dot field clipped or empty: {text}"
    );
    let crop = IntRect::from_xywh(
        (left - pad) as i32,
        (top - pad) as i32,
        right - left + 2 * pad + 1,
        bottom - top + 2 * pad + 1,
    )
    .expect("dot field with symmetric padding");
    drawing.clone_rect(crop).expect("crop complete dot field")
}

fn save_ink(file: &std::path::Path, fonts: &Fonts, view: [f64; 4], w: u32, body: &str) {
    let h = (f64::from(w) * view[3] / view[2]).round() as u32;
    let svg = art::document(view, w, h, body);
    let options = usvg::Options {
        fontdb: fonts.database(),
        font_family: FAMILY.into(),
        ..usvg::Options::default()
    };
    let tree = usvg::Tree::from_str(&svg, &options).expect("native dial glyphs");
    let mut pixmap = Pixmap::new(w, h).expect("dial ink");
    resvg::render(&tree, Transform::identity(), &mut pixmap.as_mut());
    pixmap.save_png(file).expect("write dial ink");
}

/// Export source scales and the contingent timbre/timing study independently of fixed legends.
fn dial_ink(out: &std::path::Path, look: Look) {
    let mut arrangement = (*look.arrangement).clone();
    arrangement.lines.clear();
    arrangement.titles.clear();
    arrangement.texts.clear();
    arrangement.controls.retain(|c| {
        c.place == Place::Panel && matches!(c.kind, Kind::Knob { .. } | Kind::Selector(_))
    });
    let fonts = Fonts::new();
    let layout = Layout::measure_in(&fonts, Lettering::Standard, &arrangement);
    save_ink(
        &out.join("panel-dials.png"),
        &fonts,
        [0.0, 0.0, art::W, art::PANEL_H],
        5760,
        &art::panel_print(&layout, &arrangement),
    );
    let waves: [String; 3] =
        std::array::from_fn(|n| art::waveform_print(&layout, &arrangement, n, true));
    arrangement.controls.retain(|c| {
        matches!(
            c.param,
            "osc1_range" | "osc2_range" | "osc3_range" | "osc2_frequency" | "osc3_frequency"
        )
    });
    for c in &mut arrangement.controls {
        if let Kind::Knob { big, .. } = c.kind {
            c.kind = Kind::Knob {
                big,
                dial: Dial::Timed,
            };
        }
    }
    let ink = art::panel_print(&layout, &arrangement) + &waves.concat();
    save_ink(
        &out.join("conditional-bank-ink.png"),
        &fonts,
        [28.0, 111.0, 847.0, 609.0],
        1570,
        &ink,
    );
    arrangement
        .controls
        .retain(|c| matches!(c.param, "osc2_range" | "osc2_frequency"));
    let ink = art::panel_print(&layout, &arrangement) + &waves[1];
    save_ink(
        &out.join("conditional-dials.png"),
        &fonts,
        [48.0, 295.0, 794.0, 240.0],
        1480,
        &ink,
    );
}

fn main() {
    let mut args = env::args_os().skip(1);
    let out = PathBuf::from(args.next().expect("output directory"));
    fs::create_dir_all(&out).expect("create artwork directory");
    let mut dots = String::new();
    for ch in ' '..='~' {
        let mask = plugin_kit_materials::font::glyph(ch);
        write!(dots, "{}", u32::from(ch)).expect("write glyph code point");
        for row in mask {
            write!(dots, "\t{row}").expect("write glyph row");
        }
        dots.push('\n');
    }
    fs::write(out.join("dot-font.tsv"), dots).expect("write source dot glyph masks");
    let mut windows = String::new();
    for (x, y, w, h) in ca72_panel::presets::drawer_windows() {
        writeln!(windows, "{x}\t{y}\t{w}\t{h}").expect("write glass rectangle");
    }
    fs::write(out.join("preset-windows.tsv"), windows).expect("write source glass apertures");
    if let Some(pack) = args.next() {
        let look = Look::open(&PathBuf::from(pack)).unwrap_or_else(|report| panic!("{report}"));
        dial_ink(&out, look);
    }
    let scale = 2.0;
    let mut renderer = Renderer::with_skin(Skin::Worn, scale, 1.0);
    let (x, y) = Arrangement::official().ultra_at();
    let r = ((APERTURE + RING) * scale).ceil() as i32 + 2;
    let crop = IntRect::from_xywh(
        (x * scale).round() as i32 - r,
        (y * scale).round() as i32 - r,
        (2 * r) as u32,
        (2 * r) as u32,
    )
    .expect("QUALITY aperture");
    for (name, opening) in [
        (
            "lo",
            Opening {
                hamster: 1.0,
                run: 0.75,
                turn: 18.0,
                ..Opening::default()
            },
        ),
        (
            "hi",
            Opening {
                lamp: 1.0,
                level: 0.65,
                ..Opening::default()
            },
        ),
        (
            "ultra",
            Opening {
                coil: 1.0,
                level: 0.7,
                spark: 0.21,
                ..Opening::default()
            },
        ),
    ] {
        renderer.render(&Scene {
            opening,
            ..Scene::default()
        });
        let mut image = renderer.frame().clone_rect(crop).expect("crop QUALITY");
        aperture(&mut image, r);
        image
            .save_png(out.join(format!("quality-{name}.png")))
            .expect("write QUALITY");
    }

    let root = keyboard::Scene::default().root;
    let range = format!(
        "{} - {}",
        keyboard::label(root),
        keyboard::label(root + keyboard::KEYS as u8 - 1)
    );
    let bar = BarScene {
        name: "Evening Broadcast".into(),
        ..BarScene::default()
    };
    for (name, value, width) in [
        ("preset", bar.name.to_ascii_uppercase(), 3136),
        ("range", range, 696),
        ("tempo", "120 BPM".into(), 498),
    ] {
        centered_dots(&value, width, scale)
            .save_png(out.join(format!("display-{name}.png")))
            .expect("write dot matrix");
    }
    for value in [
        "8", "36", "65", "0", "-3.2", "7.5", "-0.8", "25", "50", "2", "1/8", "18", "-12", "40",
        "10",
    ] {
        readout_overlay(&usvg::Options::default(), scale, (400, 168), value)
            .expect("segmented display")
            .save_png(out.join(format!("digits-{}.png", value.replace('/', "-"))))
            .expect("write segmented display");
    }
}
