//! The arpeggiator fills the lower bay. Drawing and picking share the same
//! rectangles, including the two graph axes and the variable-width steps.
mod hardware;
mod paint;
pub use paint::{ArpRenderer, mark_rail};

pub use super::lower::{SHADOW, TOP, top_px};
use super::{READOUT, UNIT_READOUT};
use crate::art::W;
use arp_contour::{Records, Settings, StepKind};

pub const LEFT: f64 = 0.;
pub const RIGHT: f64 = W;
pub const DEPTH: f64 = 858.;
pub const ROW: f64 = TOP + 137.;
pub const TAB: (f64, f64) = (180., 60.);
pub const UNITS: [f64; 4] = [1419., 1799., 2179., 2559.];
pub const KNOB_PARAMS: [&str; 4] = ["arp_rate", "arp_octaves", "arp_gate", "arp_swing"];
pub const GRAPH_X: f64 = 458.;
pub const GRAPH_W: f64 = 2580.;
pub const STEP_Y: f64 = TOP + 767.;
pub const STEP_H: f64 = 82.;
pub const DRAWN: usize = 9;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ArpBank {
    Arp,
    Direction,
}
impl ArpBank {
    pub const ALL: [Self; 2] = [Self::Arp, Self::Direction];
    pub fn words(self) -> &'static [&'static str] {
        match self {
            Self::Arp => &["ON", "HOLD"],
            Self::Direction => &[
                "UP",
                "DOWN",
                "UP/DOWN",
                "RANDOM",
                "ORDER",
                "CONVERGE",
                "DIVERGE",
                "LOW UP",
                "RANDOM ONCE",
                "DRAWN",
            ],
        }
    }
    pub fn tab(self, i: usize) -> (f64, f64) {
        let (x, row) = match self {
            Self::Arp => (152., i),
            Self::Direction => (380. + (i % 5) as f64 * 184., i / 5),
        };
        (x, ROW - 35. + row as f64 * 70.)
    }
    pub fn recess(self) -> (f64, f64, f64, f64) {
        let (x, _) = self.tab(0);
        (
            x - 94.,
            ROW - 69.,
            if self == Self::Arp { 188. } else { 924. },
            138.,
        )
    }
}

pub fn readout(i: usize) -> (f64, f64, f64, f64) {
    (
        UNITS[i.min(3)] + UNIT_READOUT - READOUT.0 / 2.,
        ROW - READOUT.1 / 2.,
        READOUT.0,
        READOUT.1,
    )
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Lane {
    Pitch,
    Velocity,
}
impl Lane {
    pub fn bounds(self) -> (f64, f64) {
        match self {
            Self::Pitch => (TOP + 344., 164.),
            Self::Velocity => (TOP + 563., 112.),
        }
    }
    pub fn transform(self, s: &Settings, x: f64, y: f64) -> (f64, f64) {
        let (reverse, invert, top) = match self {
            Self::Pitch => (s.pitch_reverse, s.pitch_invert, 1.),
            Self::Velocity => (s.velocity_reverse, s.velocity_invert, 1.01),
        };
        (
            if reverse { 1. - x } else { x },
            if invert { top - y } else { y },
        )
    }
    pub fn source(self, s: &Settings, x: f64, y: f64) -> (f64, f64) {
        let (top, h) = self.bounds();
        let min = if self == Self::Velocity { 0.01 } else { 0. };
        let (x, y) = self.transform(
            s,
            ((x - GRAPH_X) / GRAPH_W).clamp(0., 1.),
            (1. - (y - top) / h).clamp(min, 1.),
        );
        (x, y.clamp(min, 1.))
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ArpTarget {
    Tab(ArpBank, usize),
    Readout(usize),
    Preset(usize),
    Draw,
    Pattern,
    Invert(Lane),
    Reverse(Lane),
    Steps(i8),
    Auto,
    Wait(bool),
    Retrigger,
    Reset,
    Graph(Lane),
    Strip,
}

use ArpTarget::*;
use Lane::*;

pub fn inside(x: f64, y: f64) -> bool {
    (LEFT..RIGHT).contains(&x) && (TOP..TOP + DEPTH).contains(&y)
}

/// Centres and sizes in drawing units.
pub fn rect(t: ArpTarget) -> (f64, f64, f64, f64) {
    match t {
        Tab(b, i) => {
            let (x, y) = b.tab(i);
            (x, y, TAB.0, TAB.1)
        }
        Readout(i) => {
            let (x, y, w, h) = readout(i);
            (x + w / 2., y + h / 2., w, h)
        }
        Steps(by) => (
            2914. + f64::from(by) * 100.,
            ROW - 35.,
            if by == 0 { 112. } else { 70. },
            60.,
        ),
        Auto => (2914., ROW + 35., 270., 60.),
        Draw => (143., TOP + 274., 172., 56.),
        Pattern => (330., TOP + 274., 184., 56.),
        Preset(i) => (563. + i as f64 * 221., TOP + 274., 210., 56.),
        Invert(l) => (143., TOP + if l == Pitch { 460. } else { 647. }, 172., 56.),
        Reverse(l) => (330., TOP + if l == Pitch { 460. } else { 647. }, 184., 56.),
        Wait(wait) => (
            if wait { 330. } else { 143. },
            TOP + 782.,
            if wait { 184. } else { 172. },
            56.,
        ),
        Retrigger => (2676., TOP + 274., 248., 56.),
        Reset => (2926., TOP + 274., 224., 56.),
        Graph(l) => {
            let (top, h) = l.bounds();
            (GRAPH_X + GRAPH_W / 2., top + h / 2., GRAPH_W + 26., h + 26.)
        }
        Strip => (GRAPH_X + GRAPH_W / 2., STEP_Y, GRAPH_W, STEP_H),
    }
}

pub fn centre(t: ArpTarget) -> (f64, f64) {
    let (x, y, ..) = rect(t);
    (x, y)
}

pub fn targets() -> impl Iterator<Item = ArpTarget> {
    ArpBank::ALL
        .into_iter()
        .flat_map(|b| (0..b.words().len()).map(move |i| Tab(b, i)))
        .chain((0..4).map(Readout))
        .chain((0..5).map(Preset))
        .chain([
            Steps(-1),
            Steps(0),
            Steps(1),
            Auto,
            Draw,
            Pattern,
            Invert(Pitch),
            Reverse(Pitch),
            Invert(Velocity),
            Reverse(Velocity),
            Wait(false),
            Wait(true),
            Retrigger,
            Reset,
            Graph(Pitch),
            Graph(Velocity),
            Strip,
        ])
}

pub fn hit(x: f64, y: f64) -> Option<ArpTarget> {
    targets().find(|t| {
        let (cx, cy, w, h) = rect(*t);
        (cx - x).abs() <= w / 2. && (cy - y).abs() <= h / 2.
    })
}

pub fn step_at(x: f64, n: usize) -> usize {
    (((x - GRAPH_X) / GRAPH_W * n as f64) as usize).min(n - 1)
}

#[derive(Clone, Debug, PartialEq)]
pub struct ArpScene {
    pub on: bool,
    pub latch: bool,
    pub direction: usize,
    pub readouts: [(String, bool); 4],
    pub knobs: [f64; 4],
    pub hover: Option<ArpTarget>,
    pub pattern: Settings,
    pub records: Records,
    pub revision: u64,
    pub ranks: usize,
    pub levels: Vec<f64>,
    pub active: Option<usize>,
}

impl Default for ArpScene {
    fn default() -> Self {
        Self {
            on: false,
            latch: false,
            direction: 0,
            readouts: std::array::from_fn(|_| (String::new(), true)),
            knobs: [0.; 4],
            hover: None,
            pattern: Settings::default(),
            records: Records::default(),
            revision: 0,
            ranks: 0,
            levels: vec![0.; 8],
            active: None,
        }
    }
}

impl ArpScene {
    pub fn total(&self) -> usize {
        self.levels.len()
    }
    pub fn source_step(&self, i: usize) -> usize {
        if self.pattern.pitch_reverse {
            self.total() - 1 - i
        } else {
            i
        }
    }
    pub fn kind(&self, i: usize) -> StepKind {
        self.records.step_states[self.source_step(i)]
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Lettering, Renderer, Skin};
    #[test]
    fn every_target_is_inside_and_reachable_without_overlap() {
        for t in targets() {
            let (x, y, w, h) = rect(t);
            assert_eq!(hit(x, y), Some(t));
            assert!(
                inside(x - w / 2., y - h / 2.) && inside(x + w / 2., y + h / 2.),
                "{t:?}"
            );
            for other in targets().filter(|o| *o != t) {
                let (a, b, c, d) = rect(other);
                assert!(
                    (x - a).abs() >= (w + c) / 2. || (y - b).abs() >= (h + d) / 2.,
                    "{t:?} vs {other:?}"
                );
            }
        }
        for n in 1..=64 {
            for i in 0..n {
                assert_eq!(
                    step_at(GRAPH_X + (i as f64 + 0.5) * GRAPH_W / n as f64, n),
                    i
                );
            }
        }
    }
    /// The drawer drawn in parts is the drawer drawn whole: tabs lit and let go, the pointer
    /// over a tab, a readout changed and a knob turned, at the window's opening scale and a
    /// Retina screen's, in both skins.
    #[test]
    fn drawn_in_parts_it_is_drawn_whole() {
        for (scale, skin) in [(0.44, Skin::Worn), (0.87, Skin::Drawn)] {
            let mut panel = Renderer::with_skin(skin, scale, 1.0);
            let mut r = ArpRenderer::new(scale, skin, Lettering::Standard);
            let mut scene = ArpScene {
                readouts: [
                    ("16".into(), true),
                    ("2".into(), true),
                    ("50".into(), true),
                    ("0".into(), true),
                ],
                knobs: [0.75, 1.0 / 3.0, 0.5, 0.0],
                ..ArpScene::default()
            };
            assert!(r.render(&scene, &mut panel));
            let steps: [&dyn Fn(&mut ArpScene); 9] = [
                &|s| s.on = true,
                &|s| s.direction = 4,
                &|s| s.hover = Some(ArpTarget::Tab(ArpBank::Arp, 1)),
                &|s| s.readouts[0] = ("16t".into(), true),
                &|s| s.knobs[2] = 0.8,
                &|s| s.readouts[2] = ("100".into(), true),
                &|s| s.readouts[2] = ("1".into(), true),
                &|s| s.readouts[3] = ("75".into(), true),
                &|s| {
                    s.latch = true;
                    s.hover = None;
                },
            ];
            for step in steps {
                step(&mut scene);
                assert!(r.render(&scene, &mut panel));
                assert!(r.damage().is_some());
                let mut whole = ArpRenderer::new(scale, skin, Lettering::Standard);
                whole.render(&scene, &mut panel);
                assert!(
                    r.frame() == whole.frame(),
                    "{scale} {skin:?}: {scene:?} drawn in parts"
                );
            }
            assert!(!r.render(&scene, &mut panel), "nothing changed");
        }
    }
}
