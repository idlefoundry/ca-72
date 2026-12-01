//! Export the stock display artwork and outline a Pneumatic Works layout proof.
use std::path::Path;

use ca72_panel::{Renderer, Scene, fonts::Fonts, ultra::Opening};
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

    let dot_font = (' '..='~')
        .map(|c| {
            let rows = plugin_kit_materials::font::glyph(c);
            format!(
                "{} {}",
                u32::from(c),
                rows[..7]
                    .iter()
                    .map(u8::to_string)
                    .collect::<Vec<_>>()
                    .join(" ")
            )
        })
        .collect::<Vec<_>>()
        .join("\n");
    std::fs::write(out.join("dot-font.txt"), dot_font)?;

    if let Some(input) = args.get(1) {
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
