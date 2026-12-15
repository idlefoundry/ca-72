//! Orthographic instruments. The exporter measures everything, including hits,
//! in native face pixels. Only this boundary converts to drawing coordinates.
pub(crate) mod indicators;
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
            // The cabinet already includes the utility keys. Its last rows
            // occupy the reserved rail, keeping every drawer in drawing units.
            face: f64::from(self.height()) * UNIT - crate::strip::RAIL,
        }
    }
    fn centre(self, [x, y]: [f64; 2]) -> (f64, f64) {
        (x * UNIT, self.panel().top() + y * UNIT)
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
                && matches!(p.kind, Kind::Dial | Kind::Wheel | Kind::Switch)
            {
                a.controls[i].place = controls::Place::Panel;
                (a.controls[i].x, a.controls[i].y) = xy;
                // The studios label LO, HI and ULTRA from left to right.
                if p.id == "quality"
                    && let controls::Kind::Toggle { across, .. } = &mut a.controls[i].kind
                {
                    *across = true;
                }
            }
        }
        if self == LigneClaire {
            // The console's unused top rail, between the explorer name and the routing key.
            a.plate = (
                art::W - 1620. - art::PLATE_W,
                self.panel().top() + 118. - art::TOP - art::PLATE_H / 2.,
            );
        }
        Arc::new(a)
    }
    /// The preset controls can live on a separate row from the page keys.
    pub fn rail_centre(self, target: BarTarget) -> Option<(f64, f64)> {
        self.manifest()
            .controls
            .iter()
            .find(|part| rail_target(&part.id) == Some(target))
            .map(|part| self.centre(part.pos))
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
                _ if id.starts_with("rail.") => Action::Rail(rail_target(id)?),
                _ => Action::Target(Target::Control(controls::index(id)?)),
            };
            return Some(action);
        }
        None
    }
}

fn rail_target(id: &str) -> Option<BarTarget> {
    Some(match id {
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
        _ => return None,
    })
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
    pub bar: crate::presets::BarScene,
    pub root: u8,
    pub held: [u64; 2],
}

impl Default for Performance {
    fn default() -> Self {
        Self {
            output: 0.,
            tempo: 120.,
            preset: "INIT PATCH".into(),
            bar: Default::default(),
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
    if instrument == LigneClaire && scene.tempo.is_some() {
        // Reserve the routing legend between the title and the coloured trace.
        out[5] = art::Layer {
            origin: (1610., instrument.panel().top() + 118.),
            bounds: [0., -64., 590., 64.],
            body: "<rect x='3' y='-62' width='584' height='124' rx='9' fill='#17293a' stroke='#0064aa' stroke-width='4'/><rect x='11' y='-42' width='259' height='84' rx='5' stroke='#5687a3' stroke-width='3' fill='#081621'/>".into(),
            ..Default::default()
        };
    }
    let led = match instrument {
        MarbleRun => "#ff6033",
        PneumaticWorks => "#ffca64",
        LigneClaire => "#75ebff",
    };
    for p in &instrument.manifest().controls {
        if p.kind == Kind::Button {
            let key = rail_target(&p.id);
            let bar = &live.bar;
            let mut level = key.map_or(0, |k| crate::strip::key_light_of(bar, k));
            if key == Some(BarTarget::Star) && bar.favorite {
                level = 2;
            }
            if key.is_some() && key == bar.hover {
                level = level.max(1);
            }
            if let Some(t) = scene.tempo_keys {
                let transport = match p.id.as_str() {
                    "standalone.typing" => Some((art::TempoKey::Typing, t.typing)),
                    "standalone.midi" => Some((art::TempoKey::Midi, t.midi)),
                    "standalone.panic" => Some((art::TempoKey::Panic, t.panic)),
                    _ => None,
                };
                if let Some((k, on)) = transport {
                    level = if on { 2 } else { u8::from(t.hover == Some(k)) };
                }
            }
            if level > 0 {
                let (x, y) = instrument.centre(p.pos);
                let [w, h] = p.size.map(|v| v * UNIT);
                let layer = &mut out[if p.pos[1] < 400. { 3 } else { 4 }];
                let y = y + h * 0.31;
                layer.origin = (0., y);
                layer.bounds = [0., -9., art::W, 12.];
                let alpha = if level == 2 { 1. } else { 0.45 };
                layer.body.push_str(&format!("<rect x='{}' y='-3' width='{}' height='7' rx='3' fill='{led}' opacity='{alpha}'/>",x-w*0.31,w*0.62));
            }
        }
        if p.kind != Kind::Screen || !scene.power {
            continue;
        }
        let (i, text) = match p.id.as_str() {
            "standalone.tempo" if instrument == MarbleRun => (0, format!("{} BPM", bpm(scene))),
            "rail.name" => (
                1,
                if live.preset.is_empty() {
                    "NO PRESET".into()
                } else {
                    live.preset.to_uppercase()
                },
            ),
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
    pub fn cabinet_velocity(&self) -> Option<(f64, f64)> {
        let face = self.instrument()?;
        match face {
            MarbleRun => Some(face.centre([151., 2255.])),
            LigneClaire => Some(face.centre([107., 1300.])),
            PneumaticWorks => None,
        }
    }

    pub fn instrument(&self) -> Option<Instrument> {
        Instrument::from_id(&self.id)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn studios_have_one_home_per_parameter_and_one_utility_bar() {
        for face in Instrument::ALL {
            let parts = &face.manifest().controls;
            let a = face.arrangement();
            let quality = &a.controls[controls::index("quality").unwrap()];
            for (dx, want) in [(-25., 0.), (0., 0.5), (25., 1.)] {
                assert_eq!(
                    crate::interact::click(&quality.kind, 0., dx, 0.),
                    Some(want),
                    "{face:?} quality"
                );
            }
            super::super::tests::check_homes(
                &a,
                parts
                    .iter()
                    .filter(|p| {
                        matches!(p.kind, Kind::Dial | Kind::Switch | Kind::Wheel) && p.id != "power"
                    })
                    .map(|p| p.id.as_str()),
            );
            let mut seen = Vec::new();
            for p in parts.iter().filter(|p| p.id.starts_with("rail.")) {
                let target = rail_target(&p.id).expect("utility key label without an action");
                assert!(!seen.contains(&target), "{face:?} duplicate {target:?}");
                let (x, y) = face.centre(p.pos);
                assert_eq!(face.rail_centre(target), Some((x, y)));
                assert_eq!(face.hit(x, y, 41), Some(Action::Rail(target)));
                seen.push(target);
            }
            for &(_, _, t) in crate::strip::Rail::Effects.keys() {
                assert!(seen.contains(&t), "{face:?} missing {t:?}");
            }
        }
    }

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
