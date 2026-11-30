//! Export CA-72's existing dynamic artwork for a concept proof.
use std::{env, fs, path::PathBuf};

use ca72_panel::presets::BarScene;
use ca72_panel::strip::mpe::{readout_overlay, screen_overlay};
use ca72_panel::ultra::{APERTURE, Opening, RING};
use ca72_panel::{Arrangement, Renderer, Scene, Skin, keyboard};
use resvg::{
    tiny_skia::{IntRect, Pixmap},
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
    let drawing = screen_overlay(scale, (width, working_height), text).expect("dot matrix");
    let mut rows = drawing
        .pixels()
        .chunks_exact(width as usize)
        .enumerate()
        .filter_map(|(row, pixels)| pixels.iter().any(|pixel| pixel.alpha() != 0).then_some(row));
    let first = rows.next().expect("top dot row") as i32;
    let last = rows.next_back().expect("bottom dot row") as i32;
    assert!(
        first >= 3 && last + 3 < working_height as i32,
        "dot field clipped"
    );
    let crop = IntRect::from_xywh(0, first - 3, width, (last - first + 7) as u32)
        .expect("dot field with padding");
    drawing.clone_rect(crop).expect("center complete dot field")
}

fn main() {
    let out = PathBuf::from(env::args_os().nth(1).expect("output directory"));
    fs::create_dir_all(&out).expect("create artwork directory");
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
        name: "Night Watch".into(),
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
