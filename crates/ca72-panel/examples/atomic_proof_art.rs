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
    let mut scene = Scene {
        opening: Opening {
            lamp: 1.0,
            level: 0.65,
            ..Opening::default()
        },
        ..Scene::default()
    };
    let quality = CONTROLS
        .iter()
        .position(|c| c.param == "quality")
        .expect("QUALITY control");
    scene.values[quality] = 0.5;
    panel.render(&scene);
    let (x, y) = Arrangement::official().ultra_at();
    let r = 55.0;
    let crop = IntRect::from_xywh(
        ((x - r) * scale).round() as i32,
        ((y - r) * scale).round() as i32,
        (2.0 * r * scale) as u32,
        (2.0 * r * scale) as u32,
    )
    .expect("valid QUALITY crop");
    panel
        .frame()
        .clone_rect(crop)
        .expect("QUALITY is on the stock face")
        .save_png(out.join("quality-hi.png"))
        .expect("write stock QUALITY crop");

    mpe::screen_overlay(scale, (520, 100), "ATOMIC UTILITY")
        .expect("stock dot-matrix overlay")
        .save_png(out.join("dot-matrix.png"))
        .expect("write stock dot matrix");
    mpe::readout_overlay(&usvg::Options::default(), scale, (340, 124), "0.50")
        .expect("stock seven-segment overlay")
        .save_png(out.join("seven-segment.png"))
        .expect("write stock seven segment");
}
