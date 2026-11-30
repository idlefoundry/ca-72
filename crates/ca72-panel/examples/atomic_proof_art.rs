//! Export stock CA-72 artwork for the Atomic Utility concept proofs.
use std::{env, fs, path::PathBuf};

use ca72_panel::{
    Arrangement, CONTROLS, Lettering, Renderer, Scene, Skin, strip::mpe, ultra::Opening,
};
use resvg::{tiny_skia::IntRect, usvg};

fn main() {
    let out = PathBuf::from(env::args_os().nth(1).expect("output directory"));
    fs::create_dir_all(&out).expect("create proof directory");
    let scale = 2.0;
    let mut panel = Renderer::with_look(Skin::Worn, Lettering::Standard, scale, 1.0);
    let quality = CONTROLS
        .iter()
        .position(|c| c.param == "quality")
        .expect("QUALITY control");
    let (x, y) = Arrangement::official().ultra_at();
    let r = 55.0;
    let crop = IntRect::from_xywh(
        ((x - r) * scale).round() as i32,
        ((y - r) * scale).round() as i32,
        (2.0 * r * scale) as u32,
        (2.0 * r * scale) as u32,
    )
    .expect("valid QUALITY crop");
    for (name, value, opening) in [
        (
            "lo",
            0.0,
            Opening {
                hamster: 1.0,
                run: 1.0,
                stride: 3,
                turn: 20.0,
                ..Opening::default()
            },
        ),
        (
            "hi",
            0.5,
            Opening {
                lamp: 1.0,
                ..Opening::default()
            },
        ),
        (
            "hi-off",
            0.5,
            Opening {
                lamp: 1.0,
                level: 0.0,
                ..Opening::default()
            },
        ),
        (
            "ultra",
            1.0,
            Opening {
                coil: 1.0,
                spark: 1.3,
                ..Opening::default()
            },
        ),
    ] {
        let level = if name == "hi-off" { 0.0 } else { 0.65 };
        let mut scene = Scene {
            opening: Opening { level, ..opening },
            ..Scene::default()
        };
        scene.values[quality] = value;
        panel.render(&scene);
        panel
            .frame()
            .clone_rect(crop)
            .expect("QUALITY is on the stock face")
            .save_png(out.join(format!("quality-{name}.png")))
            .expect("write stock QUALITY crop");
    }

    for (name, width, height, value) in [
        ("dot-matrix", 600, 46, "ATOMIC UTILITY '58"),
        ("key-range", 236, 46, "C2-C6"),
        ("modulates", 320, 46, "MODULATES"),
        ("input", 236, 46, "INPUT"),
        ("last", 236, 46, "LAST"),
    ] {
        mpe::screen_overlay(3.0, (width * 3, height * 3), value)
            .expect("stock dot-matrix overlay")
            .save_png(out.join(format!("{name}.png")))
            .expect("write stock dot matrix");
    }
    for (name, value) in [
        ("half", "0.50"),
        ("zero", "0"),
        ("one", "1"),
        ("four", "4"),
        ("sixteen", "16"),
        ("fifty", "50"),
        ("hundred", "100"),
        ("tempo", "120"),
        ("on", "ON"),
    ] {
        mpe::readout_overlay(&usvg::Options::default(), 3.0, (594, 252), value)
            .expect("stock seven-segment overlay")
            .save_png(out.join(format!("seven-{name}.png")))
            .expect("write stock seven segment");
    }
}
