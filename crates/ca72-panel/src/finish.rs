//! Materials shared by a mechanical cabinet, its controls and the accessory bays.
//! A finish is part of the still cache key. Switching between two cabinets with
//! the same base skin must also change the pixels behind the moving parts.
use crate::{Look, orrery::studio::Instrument, strip::Lamp, svg::colour};
use plugin_kit_materials::Lighting;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Finish {
    Brass,
    Marble,
    Works,
    Ligne,
}

use Finish::*;

pub(crate) struct Palette {
    pub face: &'static str,
    pub shade: &'static str,
    pub edge: &'static str,
    pub ink: &'static str,
    pub accent: &'static str,
    pub bezel: &'static str,
    pub led: (u8, u8, u8),
}

impl Look {
    pub fn finish(&self) -> Option<Finish> {
        if self.id == crate::orrery::ID {
            return Some(Brass);
        }
        Some(match self.instrument()? {
            Instrument::MarbleRun => Marble,
            Instrument::PneumaticWorks => Works,
            Instrument::LigneClaire => Ligne,
        })
    }

    pub(crate) fn dress(&mut self) {
        if let Some(f) = self.finish() {
            let p = f.palette();
            self.colours.lamp = Some(p.led);
            self.colours.velocity = Some(p.led);
            self.colours.key_print = Some((12, 23, 32));
            self.colours.tab_print = Some((12, 23, 32));
        }
    }
}

impl Finish {
    pub(crate) fn palette(self) -> Palette {
        match self {
            Brass => Palette {
                face: "#21374a",
                shade: "#0e1e2e",
                edge: "#c08a45",
                ink: "#f9e5ba",
                accent: "#ffcb77",
                bezel: "#11202e",
                led: (255, 202, 112),
            },
            Marble => Palette {
                face: "#e0d9cf",
                shade: "#b7ada0",
                edge: "#28394b",
                ink: "#10243a",
                accent: "#ac3013",
                bezel: "#242f3d",
                led: (255, 112, 71),
            },
            Works => Palette {
                face: "#293735",
                shade: "#121d1c",
                edge: "#b77b3e",
                ink: "#f5dfba",
                accent: "#e9ad62",
                bezel: "#10221f",
                led: (255, 217, 165),
            },
            Ligne => Palette {
                face: "#f2eadd",
                shade: "#d0c8ba",
                edge: "#07518a",
                ink: "#102941",
                accent: "#005f95",
                bezel: "#14283d",
                led: (107, 222, 255),
            },
        }
    }

    pub(crate) fn dim(self) -> Lamp {
        let (r, g, b) = self.palette().led;
        Lamp::of((r / 2 + r / 5, g / 2 + g / 5, b / 2 + b / 5))
    }

    pub(crate) fn button(self) -> crate::Pixmap {
        self.caps().unlit
    }

    /// Orthographic rockers in their two physical positions. The lit
    /// key sits deeper in the socket and has an illuminated witness bar.
    pub(crate) fn caps(self) -> Lighting {
        macro_rules! pair {
            ($name:literal) => {
                Lighting {
                    unlit: crate::Pixmap::decode_png(include_bytes!(concat!(
                        "../assets/drawers/",
                        $name,
                        "-off.png"
                    )))
                    .expect("raised key"),
                    lit: crate::Pixmap::decode_png(include_bytes!(concat!(
                        "../assets/drawers/",
                        $name,
                        "-on.png"
                    )))
                    .expect("lit key"),
                }
            };
        }
        match self {
            Brass => pair!("brass"),
            Marble => pair!("marble"),
            Works => pair!("works"),
            Ligne => pair!("ligne"),
        }
    }

    /// Replace only paint attributes, never user text (preset names, macro names).
    pub fn ink(self, mut svg: String) -> String {
        let p = self.palette();
        if svg.contains("url(#cap)") {
            svg = svg.replace("url(#cap)", "url(#socket)");
            svg.insert_str(0,&format!("<defs><linearGradient id='socket' x2='.3' y2='1'><stop stop-color='#ffffea'/><stop offset='.32' stop-color='{}'/><stop offset='.68' stop-color='{}'/><stop offset='1' stop-color='#fff3d2'/></linearGradient></defs>",p.edge,p.bezel));
        }
        for (from, to) in [
            ("#ebe6d8", p.ink),
            ("#a6a5a1", p.ink),
            ("#15171b", p.shade),
            ("#82715c", p.edge),
            ("#e5b94d", p.accent),
            (colour::PANEL, p.face),
            (colour::LEGEND, p.ink),
            ("#1f2228", p.face),
            ("#4a4640", p.edge),
            ("#14161a", p.shade),
            ("#3a3022", p.shade),
            ("#8a909c", p.accent),
            ("#f0a030", p.accent),
            ("#ff8a2e", p.accent),
            ("#d9d2c0", p.ink),
            ("#c2bdab", p.edge),
            ("#241d15", p.edge),
            ("#604332", p.face),
            ("#4a3325", p.face),
            ("#39291f", p.shade),
            ("#434441", p.edge),
            ("#242623", p.bezel),
            ("#101210", p.bezel),
            ("#514e47", p.face),
            ("#393833", p.shade),
            ("#242522", p.shade),
            ("#1a1917", p.edge),
            ("#0b0a09", p.bezel),
        ] {
            if svg.contains(from) {
                for q in ['\'', '"'] {
                    svg = svg.replace(&format!("={q}{from}{q}"), &format!("={q}{to}{q}"));
                }
            }
        }
        svg
    }

    /// Draw a Cycles plate without stretching the mounting screws or edge
    /// bevels. Only the enamel between the corner blocks changes aspect.
    pub(crate) fn plate(self, target: &mut crate::Pixmap, s: f64, rect: [f64; 4]) {
        let source: &[u8] = match self {
            Works => include_bytes!("../assets/drawers/works.png"),
            Brass => include_bytes!("../assets/drawers/brass.png"),
            Marble => include_bytes!("../assets/drawers/marble.png"),
            Ligne => include_bytes!("../assets/drawers/ligne.png"),
        };
        let plate = crate::Pixmap::decode_png(source).expect("cabinet material");
        let [x, y, w, h] = rect;
        let px = |v: f64| (v * s).round().max(0.) as usize;
        let (l, t) = (px(x), px(y));
        let r = px(x + w).min(target.width() as usize);
        let b = px(y + h).min(target.height() as usize);
        if r <= l || b <= t {
            return;
        }
        let side = px(512.).max(4);
        let plate = crate::skin::resample(&plate, side as u32, side as u32);
        let sample = |at: usize, length: usize| {
            let edge = px(40.).min(length / 2);
            if at < edge {
                at
            } else if at >= length - edge {
                side - (length - at)
            } else {
                edge + (at - edge) * (side - 2 * edge) / (length - 2 * edge)
            }
        };
        let columns: Vec<_> = (0..r - l).map(|v| sample(v, r - l)).collect();
        let stride = target.width() as usize;
        for row in t..b {
            let start = side * sample(row - t, b - t);
            let dst = &mut target.pixels_mut()[row * stride + l..row * stride + r];
            for (pixel, &col) in dst.iter_mut().zip(&columns) {
                *pixel = plate.pixels()[start + col];
            }
        }
    }

    pub(crate) fn lower(self, frame: &mut crate::Pixmap, scale: f64, top: f64) {
        use crate::{art, strip};
        let y = strip::lower::TOP - top;
        if self == Brass {
            self.plate(frame, scale, [0., art::PANEL_H - top, art::W, strip::RAIL]);
        }
        for (l, r, _) in strip::SECTIONS {
            let end = if r == art::W - 28. { art::W } else { r };
            self.plate(
                frame,
                scale,
                [l, y, end - l, art::H - strip::lower::TOP + 1.],
            );
        }
        if matches!(self, Brass | Works) {
            let jack = crate::Pixmap::decode_png(include_bytes!("../assets/drawers/socket.png"))
                .expect("recessed jack");
            let (x, y) = strip::LEFT_HAND;
            for row in art::LH_ROWS
                .into_iter()
                .filter(|_| self == Works)
                .chain([art::LH_VELOCITY])
            {
                plugin_kit_materials::sprite(
                    frame,
                    &jack,
                    scale,
                    (x + art::LH_JACK, y + row - top),
                    (72., 72.),
                );
            }
        }
    }
}

pub(crate) fn lamp(finish: Option<Finish>) -> Lamp {
    finish.map_or(Lamp::ORANGE, |f| Lamp::of(f.palette().led))
}

pub(crate) fn ink(finish: Option<Finish>, svg: String) -> String {
    if let Some(f) = finish {
        f.ink(svg)
    } else {
        svg
    }
}
