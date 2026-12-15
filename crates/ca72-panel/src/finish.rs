//! Materials shared by a mechanical cabinet, its controls and the accessory bays.
//! A finish is part of the still cache key. Switching between two cabinets with
//! the same base skin must also change the pixels behind the moving parts.
use crate::{Look, orrery::studio::Instrument, strip::Lamp, svg::colour};
use plugin_kit_materials::Tint;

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
            self.colours.key_print = Some((255, 245, 218));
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
        let cap = crate::Pixmap::decode_png(crate::skin::BUTTON).expect("button cap");
        let tint = match self {
            Brass => [1.78, 1.15, 0.50],
            Marble => [0.53, 0.72, 0.94],
            Works => [0.61, 0.83, 0.74],
            Ligne => [0.17, 0.68, 1.27],
        };
        crate::skin::tinted(&cap, tint)
    }

    pub(crate) fn tint(self) -> Tint {
        match self {
            Brass => Tint {
                unlit: |k| [0.39 * k, 0.23 * k, 0.09 * k],
                lit: |k| [1.25 * k, 0.82 * k, 0.31 * k],
            },
            Works => Tint {
                unlit: |k| [0.31 * k, 0.18 * k, 0.09 * k],
                lit: |k| [0.44 * k, 1.02 * k, 0.79 * k],
            },
            Marble => Tint {
                unlit: |k| [0.48 * k, 0.45 * k, 0.39 * k],
                lit: |k| [1.3 * k, 0.25 * k, 0.08 * k],
            },
            Ligne => Tint {
                unlit: |k| [0.24 * k, 0.38 * k, 0.52 * k],
                lit: |k| [0.16 * k, 0.76 * k, 1.28 * k],
            },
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

    /// Recessed plate in a rolled edge. The same light falls on the global
    /// sections and each replaceable page, including their mounting screws.
    pub(crate) fn plate(self, x: f64, y: f64, w: f64, h: f64) -> String {
        let Palette {
            face,
            shade,
            edge,
            bezel,
            ..
        } = self.palette();
        let mut body = format!(
            "<g transform='translate({x} {y})'><defs><linearGradient id='enamel' x1='0' y1='0' x2='.45' y2='1'><stop stop-color='{face}'/><stop offset='1' stop-color='{shade}'/></linearGradient><linearGradient id='lip' x2='0' y2='1'><stop stop-color='#fff3cb'/><stop offset='.15' stop-color='{edge}'/><stop offset='.85' stop-color='{edge}'/><stop offset='1' stop-color='{bezel}'/></linearGradient></defs><rect width='{w}' height='{h}' fill='{bezel}'/><rect x='5' y='5' width='{}' height='{}' rx='12' fill='url(#enamel)' stroke='url(#lip)' stroke-width='4'/><rect x='10' y='10' width='{}' height='{}' rx='8' fill='none' stroke='{edge}' stroke-width='1.4'/>",
            w - 10.,
            h - 10.,
            w - 20.,
            h - 20.
        );
        for a in [23., w - 23.] {
            for b in [23., h - 23.] {
                body.push_str(&format!("<g transform='translate({a} {b})'><circle r='8' fill='url(#lip)' stroke='{bezel}' stroke-width='1.7'/><path d='M-4 4L4 -4' stroke='{bezel}' stroke-width='2.5'/></g>"));
            }
        }
        body.push_str("</g>");
        body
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
