//! Fixed cabinet parts. Share decoded sources between sizes and editor instances.
use super::paint::Finish;
use crate::{
    Renderer, Skin,
    orrery::studio::Instrument,
    strip::arp::{DEPTH, TOP},
};
use crate::{art, panel3d::realistic, strip::worn, svg::colour};
use plugin_kit_materials::{Glow, glass, sprite};
use resvg::tiny_skia::Transform;
use resvg::tiny_skia::{Color, IntRect, Pixmap};
use std::sync::OnceLock;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(super) enum Cabinet {
    Classic,
    Realistic,
    Brass,
    Marble,
    Works,
    Ligne,
}

use Cabinet::*;

macro_rules! picture {
    ($name:literal) => {{
        static IMAGE: OnceLock<Pixmap> = OnceLock::new();
        IMAGE.get_or_init(|| {
            Pixmap::decode_png(include_bytes!(concat!(
                "../../../assets/drawers/",
                $name,
                ".png"
            )))
            .expect("cabinet artwork")
        })
    }};
}

impl Cabinet {
    pub(super) fn for_panel(panel: &Renderer) -> Self {
        match panel.look().instrument() {
            Some(Instrument::MarbleRun) => Marble,
            Some(Instrument::PneumaticWorks) => Works,
            Some(Instrument::LigneClaire) => Ligne,
            None if panel.look().id == crate::orrery::ID => Brass,
            None if panel.skin() == Skin::Worn => Realistic,
            None => Classic,
        }
    }

    pub(super) fn finish(self) -> Finish {
        let (ink, trim, pitch, velocity, lamp) = match self {
            Brass => ("#f9e5ba", "#c08a45", "#ffcf75", "#80d9ec", (255, 202, 112)),
            Marble => ("#10243a", "#28394b", "#79c2ff", "#ffad86", (255, 112, 71)),
            Works => ("#f5dfba", "#b77b3e", "#ffc577", "#80dbc4", (255, 217, 165)),
            Ligne => ("#102941", "#07518a", "#6bdeff", "#ffb782", (107, 222, 255)),
            Classic | Realistic => (
                colour::LEGEND,
                "#a6a5a1",
                "#ffb442",
                "#72eaba",
                worn::ORANGE,
            ),
        };
        Finish {
            cabinet: self,
            ink,
            trim,
            pitch,
            velocity,
            lamp,
        }
    }

    pub(super) fn face(self, plate: &mut Pixmap, s: f64) {
        let (w, h) = (plate.width() as usize, plate.height() as usize);
        plate.fill(Color::from_rgba8(29, 27, 26, 255));
        if self == Classic {
            let mut trim = crate::svg::Svg::default();
            art::strip_trims(&mut trim);
            let scale = DEPTH / (art::H - TOP);
            let doc = format!("<g transform='scale(1 {scale})'>{}</g>", trim.0);
            worn::svg_over(&resvg::usvg::Options::default(), plate, s, &doc);
            return;
        }
        if self == Realistic {
            // Use GLOBAL's actual stiles and bottom rail, with clean metal
            // in place of its baked-in sockets, caps and counter windows.
            realistic::plate(plate, realistic::global(), 0, h as u32);
            let metal = realistic::satin();
            let k = (640. * s) as f32 / metal.width() as f32;
            let side = (art::SIDE_TRIM_W * s).round();
            let foot = (7. * s).round();
            crate::render::fill(
                plate,
                metal,
                (side, 0., w as f64 - 2. * side, h as f64 - foot),
                None,
                Transform::from_scale(k, k),
            );
            crate::strip::lower::lamp(plate, s, Skin::Worn, (0, super::top_px(s)));
            return;
        }
        // Preserve the physical size of the screws and moulding. Only
        // stretch the uninterrupted surface between the four corners.
        let source = match self {
            Brass => picture!("brass"),
            Marble => picture!("marble"),
            Works => picture!("works"),
            Ligne => picture!("ligne"),
            _ => unreachable!(),
        };
        let side = (512. * s).round().max(4.) as usize;
        let face = crate::skin::resample(source, side as u32, side as u32);
        let edge = (side / 10).min(w / 2).min(h / 2);
        let sample = |i: usize, n: usize| {
            if i < edge {
                i
            } else if i >= n - edge {
                side - (n - i)
            } else {
                edge + (i - edge) * (side - 2 * edge) / (n - 2 * edge)
            }
        };
        let columns: Vec<_> = (0..w).map(|x| sample(x, w)).collect();
        for (y, row) in plate.pixels_mut().chunks_exact_mut(w).enumerate() {
            let start = sample(y, h) * side;
            for (pixel, &col) in row.iter_mut().zip(&columns) {
                *pixel = face.pixels()[start + col];
            }
        }
    }

    fn cap(self, on: bool) -> &'static Pixmap {
        match (self, on) {
            (Brass, false) => picture!("brass-off"),
            (Brass, true) => picture!("brass-on"),
            (Marble, false) => picture!("marble-off"),
            (Marble, true) => picture!("marble-on"),
            (Works, false) => picture!("works-off"),
            (Works, true) => picture!("works-on"),
            (Ligne, false) => picture!("ligne-off"),
            (Ligne, true) => picture!("ligne-on"),
            (Realistic, true) => realistic::lit_tab(),
            (Realistic, false) => {
                static OFF: OnceLock<Pixmap> = OnceLock::new();
                OFF.get_or_init(|| {
                    // Unlit MONO cap from the same render as the live lit sprite.
                    realistic::global()
                        .clone_rect(IntRect::from_xywh(522, 96, 177, 71).expect("tab"))
                        .expect("GLOBAL tab")
                })
            }
            (Classic, _) => {
                static CAPS: OnceLock<plugin_kit_materials::Lighting> = OnceLock::new();
                let pair =
                    CAPS.get_or_init(|| crate::strip::lower::tab_lighting(crate::strip::TAB));
                if on { &pair.lit } else { &pair.unlit }
            }
        }
    }

    pub(super) fn button(
        self,
        dst: &mut Pixmap,
        scale: f64,
        (x, y, w, h): (f64, f64, f64, f64),
        on: bool,
    ) {
        if on
            && matches!(self, Realistic | Classic)
            && let Some(glow) = Glow::new(scale, (x, y), (w, h), worn::AMBER_LIGHT)
        {
            glow.light(dst);
        }
        sprite(dst, self.cap(on), scale, (x, y), (w, h));
    }
}

pub(super) fn window(dst: &mut Pixmap, scale: f64, rect: (f64, f64, f64, f64)) {
    static GLASS: OnceLock<Pixmap> = OnceLock::new();
    let source =
        GLASS.get_or_init(|| Pixmap::decode_png(crate::skin::GLASS).expect("display glass"));
    glass(dst, source, scale, rect, 5.);
}
