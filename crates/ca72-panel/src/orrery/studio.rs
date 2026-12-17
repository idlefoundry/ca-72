//! Orthographic instruments. The exporter measures everything, including hits,
//! in native face pixels. Only this boundary converts to drawing coordinates.
mod motion;
mod paint;

use super::{Input, Stage, cache::Cache, crew, raster, val};
use crate::{
    Arrangement, Look, Pixmap, Scene, Target, art, controls, keyboard, presets::BarTarget, skin,
};
use serde::Deserialize;
use std::{
    collections::BTreeMap,
    sync::{Arc, OnceLock},
    time::Instant,
};

pub(crate) use paint::Movement;

const UNIT: f64 = art::W / 3840.;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Instrument {
    MarbleRun,
    PneumaticWorks,
    LigneClaire,
}

use Instrument::*;

struct Pack {
    manifest: Manifest,
    plate: &'static [u8],
    sheet: &'static [u8],
    cache: Cache<Decoded>,
}

#[derive(Deserialize)]
struct Manifest {
    height: u32,
    controls: Vec<Part>,
    sprites: BTreeMap<String, Cell>,
    tracks: BTreeMap<String, Vec<[f64; 2]>>,
}
#[derive(Deserialize)]
struct Cell {
    at: [u32; 2],
    cell: [u32; 2],
    cols: u32,
    count: u32,
}
#[derive(Deserialize, PartialEq, Eq)]
#[serde(rename_all = "lowercase")]
enum Kind {
    Dial,
    Wheel,
    Switch,
    Button,
    Lamp,
    Key,
    Screen,
    Fixed,
}

#[derive(Deserialize)]
struct Part {
    id: String,
    kind: Kind,
    pos: [f64; 2],
    size: [f64; 2],
    #[serde(default)]
    span: f64,
    #[serde(default)]
    zero: f64,
    sheet: Option<String>,
    #[serde(default)]
    note: u8,
}

type Frames = BTreeMap<&'static str, Vec<Arc<Pixmap>>>;
struct Decoded {
    face: Arc<Pixmap>,
    frames: Frames,
}

macro_rules! pack {
    ($name:literal) => {{
        static PACK: OnceLock<Pack> = OnceLock::new();
        PACK.get_or_init(|| Pack {
            manifest: serde_json::from_str(include_str!(concat!(
                "../../assets/",
                $name,
                "/manifest.json"
            )))
            .expect("embedded instrument"),
            plate: include_bytes!(concat!("../../assets/", $name, "/plate.png")),
            sheet: include_bytes!(concat!("../../assets/", $name, "/sprites.png")),
            cache: Cache::new(),
        })
    }};
}

impl Instrument {
    pub const ALL: [Self; 3] = [MarbleRun, PneumaticWorks, LigneClaire];
    pub fn id(self) -> &'static str {
        match self {
            MarbleRun => "com.idlefoundry.ca72.marble-run",
            PneumaticWorks => "com.idlefoundry.ca72.pneumatic-works",
            LigneClaire => "com.idlefoundry.ca72.ligne-claire",
        }
    }
    pub fn name(self) -> &'static str {
        match self {
            MarbleRun => "MARBLE RUN",
            PneumaticWorks => "PNEUMATIC WORKS",
            LigneClaire => "LIGNE CLAIRE",
        }
    }
    pub fn from_id(id: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|f| f.id() == id)
    }
    fn pack(self) -> &'static Pack {
        match self {
            MarbleRun => pack!("marble-run"),
            PneumaticWorks => pack!("pneumatic-works"),
            LigneClaire => pack!("ligne-claire"),
        }
    }
    fn manifest(self) -> &'static Manifest {
        &self.pack().manifest
    }
    pub fn height(self) -> u32 {
        self.manifest().height
    }
    fn panel(self) -> art::Panel {
        art::Panel {
            wood: 0.,
            face: f64::from(self.height()) * UNIT,
        }
    }
    fn centre(self, [x, y]: [f64; 2]) -> (f64, f64) {
        (x * UNIT, self.panel().top() + y * UNIT)
    }

    /// Which part of the native rail to mark for preset navigation or ARP.
    pub fn rail_centre(self, key: BarTarget) -> Option<(f64, f64)> {
        self.rail_bounds(key).map(|(x, y, _, _)| (x, y))
    }

    pub(crate) fn rail_bounds(self, key: BarTarget) -> Option<(f64, f64, f64, f64)> {
        let id = match key {
            BarTarget::Prev => "rail.prev",
            BarTarget::Next => "rail.next",
            BarTarget::Arp => "rail.arp",
            BarTarget::Keyboard => "rail.keys",
            BarTarget::Global => "rail.global",
            BarTarget::Lfo => "rail.lfo",
            BarTarget::Mpe => "rail.exp",
            BarTarget::Fx => "rail.fx",
            BarTarget::Panel => "rail.panel",
            _ => return None,
        };
        self.manifest()
            .controls
            .iter()
            .find(|p| p.id == id)
            .map(|p| {
                let (x, y) = self.centre(p.pos);
                (x, y, p.size[0] * UNIT, p.size[1] * UNIT)
            })
    }

    pub(crate) fn arrangement(self) -> Arc<Arrangement> {
        let mut a = (*Arrangement::official()).clone();
        a.panel = self.panel();
        a.lines.clear();
        a.texts.clear();
        a.screws.clear();
        a.titles.clear();
        a.phones = None;
        for p in &self.manifest().controls {
            let (x, y) = self.centre(p.pos);
            let xy = (x, y - art::TOP);
            match p.id.as_str() {
                "power" => a.power = xy,
                "power_lamp" => a.lamp = xy,
                "overload" => a.overload = xy,
                "quality_indicator" => a.ultra = xy,
                _ => {}
            }
            if let Some(i) = controls::index(&p.id)
                && a.controls[i].place == controls::Place::Panel
            {
                (a.controls[i].x, a.controls[i].y) = xy;
            }
        }
        Arc::new(a)
    }
    /// The upper keyboard is independent of which page the lower strip shows.
    /// Its depth maps into the native key so both beds have the same velocity law.
    pub fn hit(self, x: f64, y: f64, root: u8) -> Option<Action> {
        let (x, y) = (x / UNIT, (y - self.panel().top()) / UNIT);
        for p in self.manifest().controls.iter().rev() {
            let [w, h] = p.size;
            let [cx, cy] = p.pos;
            let (dx, dy) = (x - cx, y - cy);
            if p.kind == Kind::Dial {
                if dx.hypot(dy) > w / 2. + 7. {
                    continue;
                }
            } else if dx.abs() > w / 2. || dy.abs() > h / 2. {
                continue;
            }
            let id = p.id.as_str();
            if p.kind == Kind::Key {
                let note = root.checked_add(p.note).filter(|n| *n <= 127)?;
                let [_, top, _, bottom] = keyboard::rect(root, note)?;
                return Some(Action::Piano(
                    keyboard::Target::Note(note),
                    top + (0.5 + dy / h) * (bottom - top),
                ));
            }
            let action = match id {
                "power" => Action::Target(Target::Power),
                "octave_up" => Action::Piano(keyboard::Target::Up, 0.),
                "octave_down" => Action::Piano(keyboard::Target::Down, 0.),
                "standalone.tempo" => Action::Tempo,
                "standalone.midi" => Action::TempoKey(art::TempoKey::Midi),
                "standalone.typing" => Action::TempoKey(art::TempoKey::Typing),
                "standalone.panic" => Action::TempoKey(art::TempoKey::Panic),
                _ if id.starts_with("rail.") => Action::Rail(match id {
                    "rail.star" => BarTarget::Star,
                    "rail.prev" => BarTarget::Prev,
                    "rail.next" => BarTarget::Next,
                    "rail.save" => BarTarget::Save,
                    "rail.name" => BarTarget::Name,
                    "rail.panel" => BarTarget::Panel,
                    "rail.macro" => BarTarget::Macro,
                    "rail.global" => BarTarget::Global,
                    "rail.keys" => BarTarget::Keyboard,
                    "rail.lfo" => BarTarget::Lfo,
                    "rail.arp" => BarTarget::Arp,
                    "rail.exp" => BarTarget::Mpe,
                    "rail.fx" => BarTarget::Fx,
                    "rail.settings" => BarTarget::Settings,
                    _ => continue,
                }),
                _ => Action::Target(Target::Control(controls::index(id)?)),
            };
            return Some(action);
        }
        None
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Action {
    Target(Target),
    Rail(BarTarget),
    Piano(keyboard::Target, f64),
    Tempo,
    TempoKey(art::TempoKey),
}

/// Editor snapshots only. No references into the engine or host.
#[derive(Debug, Clone, PartialEq)]
pub struct Performance {
    pub output: f64,
    pub tempo: f64,
    pub preset: String,
    pub root: u8,
    pub held: [u64; 2],
}

impl Default for Performance {
    fn default() -> Self {
        Self {
            output: 0.,
            tempo: 120.,
            preset: "INIT PATCH".into(),
            root: 41,
            held: [0; 2],
        }
    }
}

fn bpm(scene: &Scene) -> String {
    scene
        .tempo
        .as_deref()
        .and_then(|s| s.split_whitespace().next())
        .map(str::to_owned)
        .unwrap_or_else(|| format!("{:.0}", scene.performance.tempo.clamp(1., 999.)))
}

pub(crate) fn displays(instrument: Instrument, scene: &Scene) -> [art::Layer; 6] {
    let mut out = std::array::from_fn(|_| art::Layer::default());
    let live = &scene.performance;
    for p in &instrument.manifest().controls {
        if p.kind != Kind::Screen || !scene.power {
            continue;
        }
        let (i, text) = match p.id.as_str() {
            "standalone.tempo" if instrument == MarbleRun => (0, format!("{} BPM", bpm(scene))),
            "rail.name" => (1, live.preset.to_uppercase()),
            "keyboard_range" => (
                2,
                format!(
                    "{} - {}",
                    keyboard::label(live.root),
                    keyboard::label(live.root.saturating_add(43))
                ),
            ),
            _ => continue,
        };
        let [w, h] = p.size.map(|v| v * UNIT);
        out[i] = art::Layer {
            origin: instrument.centre(p.pos),
            bounds: [-w / 2., -h / 2., w / 2., h / 2.],
            screen: Some(art::Screen {
                window: (-w * 0.45, -h * 0.4, w * 0.9, h * 0.8),
                text,
            }),
            ..Default::default()
        };
    }
    out
}

impl Look {
    pub fn instrument(&self) -> Option<Instrument> {
        Instrument::from_id(&self.id)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn controls_and_every_piano_key_hit_their_own_centres() {
        for face in Instrument::ALL {
            let parts = &face.manifest().controls;
            for c in controls::CONTROLS
                .iter()
                .filter(|c| c.place == controls::Place::Panel)
            {
                assert!(
                    parts.iter().any(|p| p.id == c.param),
                    "{face:?} missing {}",
                    c.param
                );
            }
            for p in parts {
                let (x, y) = face.centre(p.pos);
                let hit = face.hit(x, y, 41);
                match p.kind {
                    Kind::Dial | Kind::Switch | Kind::Wheel if p.id != "power" => {
                        let i = controls::index(&p.id).expect("known control");
                        assert_eq!(
                            hit,
                            Some(Action::Target(Target::Control(i))),
                            "{face:?} {}",
                            p.id
                        );
                    }
                    Kind::Key => {
                        assert!(
                            matches!(hit, Some(Action::Piano(keyboard::Target::Note(n), _)) if n == p.note + 41),
                            "{}",
                            p.id
                        );
                    }
                    _ => {}
                }
            }
        }
    }
}
