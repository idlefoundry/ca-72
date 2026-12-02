//! Export the stock display artwork and outline a Pneumatic Works layout proof.
use std::path::Path;

use ca72_panel::{Renderer, Scene, fonts::Fonts, strip, ultra::Opening};
use resvg::{
    tiny_skia::{IntRect, Pixmap, Transform},
    usvg,
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let out = Path::new(&args[0]);
    std::fs::create_dir_all(out)?;
    let mut renderer = Renderer::with_skin(ca72_panel::skin::Skin::Worn, 3.0, 1.0);
    let (x, y) = renderer.arrangement().ultra_at();
    let rect = IntRect::from_xywh((x * 3.0) as i32 - 156, (y * 3.0) as i32 - 156, 312, 312)
        .expect("opening crop");
    renderer.render(&Scene {
        opening: Opening {
            hamster: 1.0,
            run: 0.8,
            level: 0.65,
            ..Opening::default()
        },
        ..Scene::default()
    });
    renderer
        .frame()
        .clone_rect(rect)
        .expect("opening in face")
        .save_png(out.join("quality-source-lo.png"))?;
    // Reuse the actual inserts. The stock animated lamp composites them at runtime.
    std::fs::write(
        out.join("quality-source-hi.png"),
        include_bytes!("../assets/worn/ultra-lens-on.png"),
    )?;
    std::fs::write(
        out.join("quality-source-ultra.png"),
        include_bytes!("../assets/worn/tesla-lens-on.png"),
    )?;

    if let Some(spec) = args.get(2) {
        let displays = out.join("displays");
        std::fs::create_dir_all(&displays)?;
        let options = usvg::Options::default();
        for line in std::fs::read_to_string(spec)?.lines() {
            let fields: Vec<_> = line.splitn(6, '\t').collect();
            let [id, kind, width, height, scale, text] = fields.as_slice() else {
                return Err(format!("invalid display spec {line:?}").into());
            };
            let size = (width.parse()?, height.parse()?);
            let scale = scale.parse()?;
            let ink = match *kind {
                "seven" => strip::readout_overlay(&options, scale, size, 3, text),
                "mpe" => strip::mpe::readout_overlay(&options, scale, size, text),
                "matrix" => strip::mpe::screen_overlay(scale, size, text),
                _ => return Err(format!("unknown display kind {kind:?}").into()),
            }
            .ok_or_else(|| format!("could not render display {id}"))?;
            ink.save_png(displays.join(format!("{id}.png")))?;
        }
    }

    if let Some(input) = args.get(1).filter(|path| path.as_os_str() != "-") {
        let mut fonts = (*Fonts::new().database()).clone();
        fonts.load_font_data(std::fs::read(
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        )?);
        let options = usvg::Options {
            fontdb: std::sync::Arc::new(fonts),
            ..Default::default()
        };
        let tree = usvg::Tree::from_str(&std::fs::read_to_string(input)?, &options)?;
        std::fs::write(
            out.join("layout-proof.svg"),
            tree.to_string(&usvg::WriteOptions::default()),
        )?;
        let size = tree.size();
        let scale = 3840.0 / size.width();
        let height = (size.height() * scale).round() as u32;
        let mut raster = Pixmap::new(3840, height).expect("proof raster");
        resvg::render(
            &tree,
            Transform::from_scale(scale, scale),
            &mut raster.as_mut(),
        );
        raster.save_png(out.join("layout-proof.png"))?;
    }
    Ok(())
}
