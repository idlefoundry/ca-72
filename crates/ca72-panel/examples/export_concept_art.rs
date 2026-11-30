//! Export CA-72's existing dynamic artwork for a concept proof.
use std::{env, fs, path::PathBuf};

use ca72_panel::presets::BarScene;
use ca72_panel::strip::mpe::{Response, readout_overlay, response_svg, screen_overlay};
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
        name: "First Run".into(),
        ..BarScene::default()
    };
    for (name, value, size) in [
        ("preset", bar.name.to_ascii_uppercase(), (1250, 100)),
        ("range", range, (696, 66)),
        ("tempo", "120 BPM".into(), (498, 140)),
        ("exp-input", "MPE".into(), (480, 100)),
        ("exp-last", "C4 76".into(), (480, 100)),
        ("exp-modulates", "UNASSIGNED".into(), (664, 100)),
    ] {
        screen_overlay(scale, size, &value)
            .expect("dot matrix")
            .save_png(out.join(format!("display-{name}.png")))
            .expect("write dot matrix");
    }
    let response = Response {
        curve: 0.28,
        floor: 0.05,
        point: Some(0.6),
    };
    fs::write(
        out.join("exp-response.svg-part"),
        response_svg(&response, 0.0),
    )
    .expect("write EXP response art");

    for value in [
        "8", "36", "65", "0", "-3.2", "7.5", "-0.8", "25", "50", "2", "1/8",
    ] {
        readout_overlay(&usvg::Options::default(), scale, (400, 168), value)
            .expect("segmented display")
            .save_png(out.join(format!("digits-{}.png", value.replace('/', "-"))))
            .expect("write segmented display");
    }
}
