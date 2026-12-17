//! Brass Orrery. The fixed shafts live in the orthographic camera's coordinates.
//! A positive turn is clockwise from twelve. The zero-frame angles are already
//! cut into each wheel. Only the displacement is applied at run time.
mod cache;
mod crew;
pub(crate) mod raster;
pub mod studio;

use crate::controls::Place;
use crate::panel3d::{self, FaceRect, LampSpec};
use crate::render::WAVEFORMS;
use crate::{Arrangement, Pixmap, Scene, Target, art, controls, skin};
use resvg::tiny_skia::{PixmapPaint, Transform};
use serde::Deserialize;
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, OnceLock};
use std::time::Instant;

pub const ID: &str = "com.idlefoundry.ca72.brass-orrery";
pub const RAIL: f64 = 180.0;
const AUX_Y: f64 = art::PANEL_H - RAIL * 0.5;

#[derive(Deserialize)]
struct Face {
    size: [f64; 2],
}
#[derive(Deserialize)]
struct Gear {
    sprite: String,
    pivot: [f64; 2],
    teeth: f64,
    sign: f64,
    inner: f64,
    #[cfg(test)]
    phase: f64,
    #[cfg(test)]
    pitch: f64,
}
impl Gear {
    fn displacement(&self, sun: f64) -> f64 {
        self.sign * sun * book().gears[0].teeth / self.teeth
    }
}

#[derive(Deserialize)]
struct Arm {
    sprite: String,
    pivot: [f64; 2],
    centre: [f64; 2],
    ratio: f64,
}
#[derive(Deserialize)]
struct Part {
    id: String,
    kind: String,
    param: String,
    pos: [f64; 2],
    size: [f64; 2],
    #[serde(default)]
    legends: Vec<[f64; 2]>,
    #[serde(default)]
    travel: f64,
}
#[derive(Deserialize)]
struct Cell {
    cell: [u32; 2],
    anchor: [f64; 2],
    cols: u32,
    frames: u32,
    angles: Option<Vec<f64>>,
    body: Option<f64>,
}
#[derive(Deserialize)]
struct Drive {
    cutoff_sweep: f64,
    drift_deg_s: f64,
    frequency_deg_s: f64,
    mod_deg_s: f64,
    response_ms: f64,
    orbit_per_sun: f64,
}
#[derive(Deserialize)]
struct Manifest {
    face: Face,
    gears: Vec<Gear>,
    arms: Vec<Arm>,
    drive: Drive,
    controls: Vec<Part>,
    sprites: BTreeMap<String, Cell>,
    damage: [f64; 4],
}

fn book() -> &'static Manifest {
    static M: OnceLock<Manifest> = OnceLock::new();
    M.get_or_init(|| {
        serde_json::from_str(include_str!("../assets/brass-orrery/manifest.json"))
            .expect("embedded orrery")
    })
}

fn units() -> f64 {
    art::W / book().face.size[0]
}

fn panel() -> art::Panel {
    art::Panel {
        wood: 0.,
        face: book().face.size[1] * units() + RAIL,
    }
}

fn centre([x, y]: [f64; 2]) -> (f64, f64) {
    (x * units(), panel().top() + y * units())
}

fn part(id: &str) -> &'static Part {
    book()
        .controls
        .iter()
        .find(|p| p.id == id)
        .expect("face control")
}

/// The remaining current CA-72 controls sit below the 2026 study. The strip
/// stays at its usual drawing coordinates, including its own wheel controls.
pub(crate) fn arrangement() -> Arc<Arrangement> {
    let mut a = (*Arrangement::official()).clone();
    a.panel = panel();
    a.lines.clear();
    a.texts.clear();
    a.screws.clear();
    a.titles.clear();
    a.phones = None;
    let xy = |id| {
        let (x, y) = centre(part(id).pos);
        (x, y - art::TOP)
    };
    a.power = xy("power");
    a.lamp = xy("power_lamp");
    a.overload = xy("overload");
    a.plate = (
        art::W - 2360. - art::PLATE_W,
        AUX_Y - art::PLATE_H / 2. - art::TOP,
    );
    for c in &mut a.controls {
        if c.place != Place::Panel {
            continue;
        }
        if let Some(p) = book().controls.iter().find(|p| p.param == c.param) {
            (c.x, c.y) = xy(&p.id);
        } else {
            c.x = match c.param {
                "filter_mode" => 170.,
                "filter_poles" => 415.,
                "quality" => 665.,
                "osc2_timed" => 1000.,
                "osc3_timed" => 1240.,
                "osc1_shape_mod" => 1580.,
                "osc2_shape_mod" => 1820.,
                "osc3_shape_mod" => 2060.,
                _ => continue,
            };
            c.y = AUX_Y + 12. - art::TOP;
        }
    }
    Arc::new(a)
}

/// Extra legends for controls added to the synth after the study.
pub(crate) fn rail() -> String {
    let mut svg = format!(
        "<rect y='{}' width='{}' height='{RAIL}' fill='#102436'/>",
        art::PANEL_H - RAIL,
        art::W
    );
    for (x, y, text) in [
        (170., 67., "FILTER MODE"),
        (415., 67., "POLES"),
        (684., -60., "QUALITY"),
        (755., -25., "ULTRA"),
        (755., 12., "HI"),
        (755., 49., "LO"),
        (1000., -44., "OSC 2 SYNC"),
        (1240., -44., "OSC 3 SYNC"),
        (1580., -44., "OSC 1 MOD"),
        (1820., -44., "OSC 2 MOD"),
        (2060., -44., "OSC 3 MOD"),
    ] {
        svg.push_str(&format!("<text x='{x}' y='{}' fill='#ffdda5' font-size='25' font-weight='bold' text-anchor='middle'>{text}</text>",AUX_Y+y+8.));
    }
    for x in [550, 865, 1405, 2240] {
        svg.push_str(&format!(
            "<path d='M{x} {} v124' stroke='#b38c4f' stroke-width='2'/>",
            AUX_Y - 62.
        ));
    }
    svg
}

/// The extra controls on the wooden instrument duplicate existing strip actions.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Action {
    Control(Target),
    Mode,
    Voices(i32),
    Amount(bool),
    Slider(usize, f64),
}

pub fn hit(x: f64, y: f64) -> Option<Action> {
    let (x, y) = (x / units(), (y - panel().top()) / units());
    for p in &book().controls {
        let [cx, cy] = p.pos;
        let (dx, dy) = (x - cx, y - cy);
        let index = controls::index(&p.param);
        if let Some(i) = index
            && let Some(n) = p
                .legends
                .iter()
                .position(|[u, v]| (x - u).abs() <= 20. && (y - v).abs() <= 18.)
        {
            return Some(Action::Control(Target::Legend(i, n)));
        }
        let inside = match p.kind.as_str() {
            "knob" | "selector" => dx.hypot(dy) <= p.size[0] / 2. + 5.,
            "slider" => dx.abs() <= p.size[0] / 2. + 12. && dy.abs() <= 44.,
            _ => dx.abs() <= p.size[0] / 2. && dy.abs() <= p.size[1] / 2.,
        };
        if !inside {
            continue;
        }
        return Some(match p.id.as_str() {
            "power" => Action::Control(Target::Power),
            "poly" => Action::Mode,
            "voices_down" => Action::Voices(-1),
            "voices_up" => Action::Voices(1),
            "analog_on" | "spread_on" => Action::Amount(p.id == "analog_on"),
            "analog" | "spread" => Action::Slider(index?, (0.5 + dx / p.travel).clamp(0., 1.)),
            "resize" => Action::Control(Target::Grip),
            _ => Action::Control(Target::Control(index?)),
        });
    }
    None
}

pub fn slider_travel() -> f64 {
    part("analog").travel * units()
}

fn val(scene: &Scene, id: &str) -> f64 {
    scene.values[controls::index(id).expect("orrery parameter")].clamp(0., 1.)
}

#[derive(Default, Clone, Copy, Debug, PartialEq)]
pub struct Input {
    /// Additional cutoff travel measured at the voice, including the modulation bus.
    pub filter: f64,
    /// MONO, POLY, UNISON.
    pub mode: usize,
}

#[derive(Default)]
struct Clock {
    last: Option<Instant>,
    drift: f64,
    modulation: f64,
    sun: f64,
    orbit: f64,
}

impl Clock {
    fn step(&mut self, scene: &Scene, input: Input, now: Instant) {
        let dt = self.last.replace(now).map_or(0., |last| {
            now.saturating_duration_since(last).as_secs_f64().min(0.1)
        });
        let d = &book().drive;
        let wheel = art::wheel_shown(false, val(scene, "mod_wheel"), scene.midi.1);
        let rate = val(scene, "osc3_frequency");
        let range = val(scene, "osc3_range");
        if scene.power {
            let mix = val(scene, "mod_mix");
            let speed = d.drift_deg_s
                + d.frequency_deg_s * rate * (0.5 + range)
                + d.mod_deg_s * wheel * (1. - 0.5 * mix);
            self.drift += dt * speed;
            // The voice's extra travel is in the knob's units, so it turns the
            // sun on FILTER CUTOFF's own scale, at most one full sweep either way.
            let filter = if input.filter.is_nan() {
                0.
            } else {
                input.filter.clamp(-1., 1.)
            };
            let target = filter * d.cutoff_sweep;
            self.modulation +=
                (target - self.modulation) * (1. - (-dt * 1000. / d.response_ms).exp());
        }
        let turn = d.cutoff_sweep * val(scene, "cutoff") + self.modulation;
        self.sun = turn + self.drift;
        self.orbit = turn * d.orbit_per_sun + self.drift;
    }
}

/// The face and its sheets at one scale: read-only, shared with the crew.
struct Sheets {
    _originals: Arc<Originals>,
    clean: Pixmap,
    sprites: BTreeMap<&'static str, raster::Atlas>,
}

/// The box every turning part stays inside, a band of rows per lane. It holds
/// the moving pixels between frames, so the background never changes and the
/// frame is restored from here without another copy.
struct Stage {
    left: usize,
    top: usize,
    width: usize,
    height: usize,
    rows: usize,
    interleaved: bool,
    stripes: Vec<Vec<[u8; 4]>>,
}

impl Stage {
    fn new(bg: &Pixmap, [x0, y0, x1, y1]: [i32; 4], lanes: usize) -> Self {
        let (left, top) = (x0.max(0) as usize, y0.max(0) as usize);
        let width = (x1.min(bg.width() as i32) as usize).saturating_sub(left);
        let height = (y1.min(bg.height() as i32) as usize).saturating_sub(top);
        let rows = height.div_ceil(lanes.max(1)).max(1);
        let src = bg.data().as_chunks::<4>().0;
        let stride = bg.width() as usize;
        let stripes = (top..top + height)
            .step_by(rows)
            .map(|y| {
                (y..(y + rows).min(top + height))
                    .flat_map(|y| &src[y * stride + left..y * stride + left + width])
                    .copied()
                    .collect()
            })
            .collect();
        Self {
            left,
            top,
            width,
            height,
            rows,
            interleaved: false,
            stripes,
        }
    }

    // Different moving pieces may all lie on the same horizontal line. Give
    // each lane every nth row so even a short dirty box uses the entire crew.
    fn interleaved(bg: &Pixmap, height: usize, lanes: usize) -> Self {
        let width = bg.width() as usize;
        let data = bg.data().as_chunks::<4>().0;
        let stripes = (0..lanes)
            .map(|i| {
                (i..height)
                    .step_by(lanes)
                    .flat_map(|y| &data[y * width..(y + 1) * width])
                    .copied()
                    .collect()
            })
            .collect();
        Self {
            left: 0,
            top: 0,
            width,
            height,
            rows: height.div_ceil(lanes),
            interleaved: true,
            stripes,
        }
    }
    fn row(&self, y: usize) -> Option<&[[u8; 4]]> {
        let i = y.checked_sub(self.top).filter(|&i| i < self.height)?;
        if self.interleaved {
            let n = self.stripes.len();
            let at = i / n * self.width;
            return Some(&self.stripes[i % n][at..at + self.width]);
        }
        let at = i % self.rows * self.width;
        Some(&self.stripes[i / self.rows][at..at + self.width])
    }
}

/// One frame's sheet positions, for every stripe.
struct Plan {
    rects: Vec<[i32; 4]>,
    gears: Vec<(&'static str, [f64; 2], f64, f64)>,
    fixtures: Vec<(&'static str, [f64; 2])>,
    arms: Vec<(&'static str, [f64; 2], f64)>,
}

pub(crate) struct Movement {
    scale: f64,
    sheets: Arc<Sheets>,
    crew: crew::Crew,
    stage: Stage,
    rects: Vec<[i32; 4]>,
    cache: Vec<(Stamp, Pixmap)>,
    clock: Clock,
    shown: Option<(f64, f64)>,
}

macro_rules! sheets {
    ($($name:literal),* $(,)?) => {
        [$(($name, include_bytes!(concat!("../assets/brass-orrery/", $name, ".png")) as &[u8])),*]
    };
}

/// The embedded Cycles renders: the plate, then every transparent sheet.
static SHEETS: [(&str, &[u8]); 28] = sheets!(
    "face-4k",
    "sun",
    "annulus",
    "pinion-0",
    "pinion-1",
    "pinion-2",
    "pinion-3",
    "pinion-4",
    "pinion-5",
    "index-left",
    "index-right",
    "fork-left",
    "fork-right",
    "arm-0",
    "arm-1",
    "arm-2",
    "bed",
    "bezel",
    "glass",
    "stops",
    "crown",
    "pot",
    "selector",
    "wheel",
    "rocker",
    "slider",
    "power",
    "toggle",
);

type Originals = BTreeMap<&'static str, Pixmap>;

fn decoded() -> Arc<Originals> {
    static PIXELS: cache::Cache<Originals> = cache::Cache::new();
    PIXELS.get(|| {
        let decode = |&(name, bytes): &(&'static str, &[u8])| {
            (
                name,
                Pixmap::decode_png(bytes).expect("embedded Cycles render"),
            )
        };
        // The plate is over half the bytes: inflate it beside the sheets.
        let (plate, sheets) = SHEETS.split_first().expect("plate");
        std::thread::scope(|scope| {
            let face = scope.spawn(|| decode(plate));
            let mut all: BTreeMap<_, _> = sheets.iter().map(decode).collect();
            let (name, pix) = face.join().expect("plate decode");
            all.insert(name, pix);
            all
        })
    })
}

/// Fits the plate and every sheet to a new scale. A resize or a look switch
/// waits on this, so idle cores share the sheets; the plate goes first.
fn resample_all(w: u32, h: u32, scale: f64) -> Sheets {
    let raw = decoded();
    let sheet = |name: &str| &raw[name];
    let plate = || {
        let raw = sheet("face-4k");
        if raw.width() == w && raw.height() == h {
            raw.clone()
        } else {
            skin::resample(raw, w, h)
        }
    };
    // The largest sheets first, so the crown's frames don't start last.
    let mut order: Vec<&str> = SHEETS[1..].iter().map(|&(name, _)| name).collect();
    order.sort_by_key(|&name| std::cmp::Reverse(sheet(name).data().len()));
    let next = AtomicUsize::new(0);
    let fit = || {
        let mut done = Vec::new();
        while let Some(&name) = order.get(next.fetch_add(1, Ordering::Relaxed)) {
            done.push((name, raster::Atlas::new(name, sheet(name), scale)));
        }
        done
    };
    let workers = std::thread::available_parallelism().map_or(1, |n| n.get().clamp(1, 8));
    std::thread::scope(|scope| {
        let face = scope.spawn(plate);
        let helpers: Vec<_> = (1..workers).map(|_| scope.spawn(fit)).collect();
        let mut sprites: BTreeMap<_, _> = fit().into_iter().collect();
        for h in helpers {
            sprites.extend(h.join().expect("sheet resample"));
        }
        Sheets {
            _originals: Arc::clone(&raw),
            clean: face.join().expect("plate resample"),
            sprites,
        }
    })
}

impl Movement {
    pub(crate) fn drawer_knob(&self, value: f64, diameter: f64) -> Pixmap {
        let pot = &self.sheets.sprites["pot"];
        pot.fit(pot.frame(value, true), diameter * 240. / 178.)
    }

    /// `old`, the movement this one replaces at a new scale, lends its crew.
    pub(crate) fn new(scale: f64, bg: &mut Pixmap, old: Option<Movement>) -> Self {
        let scale = scale * units();
        let [w, h] = book().face.size.map(|n| (n * scale).round().max(1.) as u32);
        let lanes = if w >= 2000 {
            std::thread::available_parallelism().map_or(1, |n| n.get().min(8))
        } else {
            1
        };
        let mut sheets = resample_all(w, h, scale);
        let pivot = book().gears[0].pivot.map(|x| x * scale);
        let bed = sheets.sprites["bed"].fixed(pivot);
        for (y, row) in sheets
            .clean
            .data_mut()
            .as_chunks_mut::<4>()
            .0
            .chunks_mut(w as usize)
            .enumerate()
        {
            bed.row(row, y);
        }
        bg.draw_pixmap(
            0,
            0,
            sheets.clean.as_ref(),
            &PixmapPaint::default(),
            Transform::identity(),
            None,
        );
        let rects = damage(scale);
        let bounds = rects.iter().copied().reduce(|a, b| {
            [
                a[0].min(b[0]),
                a[1].min(b[1]),
                a[2].max(b[2]),
                a[3].max(b[3]),
            ]
        });
        let crew = match old {
            Some(m) if m.crew.lanes() == lanes => m.crew,
            _ => crew::Crew::new(lanes),
        };
        Self {
            scale,
            stage: Stage::new(bg, bounds.unwrap_or_default(), crew.lanes()),
            crew,
            rects,
            sheets: Arc::new(sheets),
            cache: Vec::new(),
            clock: Clock::default(),
            shown: None,
        }
    }

    pub(crate) fn restore(&self, frame: &mut Pixmap, bg: &Pixmap, clip: [i32; 4]) {
        self.stage.restore(frame, bg, clip);
    }

    pub(crate) fn draw(&mut self, scene: &Scene, input: Input, now: Instant) -> Vec<[i32; 4]> {
        self.clock.step(scene, input, now);
        let state = (self.clock.sun, self.clock.orbit);
        let mut changes = Vec::new();
        self.controls(scene, input, &mut changes);
        if self.shown.replace(state) == Some(state) {
            return changes;
        }
        let m = book();
        let s = self.scale;
        let mut plan = Plan {
            rects: self.rects.clone(),
            gears: Vec::with_capacity(m.gears.len()),
            fixtures: Vec::with_capacity(4),
            arms: Vec::with_capacity(m.arms.len()),
        };
        for g in &m.gears {
            let pivot = g.pivot.map(|x| x * s);
            if g.sprite.starts_with("index-") {
                let fork = if g.sprite == "index-left" {
                    "fork-left"
                } else {
                    "fork-right"
                };
                plan.fixtures.push((fork, pivot));
            }
            let sprite = self.sheets.sprites.get_key_value(g.sprite.as_str());
            let name = *sprite.expect("gear sheet").0;
            plan.gears
                .push((name, pivot, g.displacement(self.clock.sun), g.inner * s));
        }
        let pivot = m.gears[0].pivot.map(|x| x * s);
        plan.fixtures.push(("stops", pivot));
        plan.fixtures.push(("bezel", pivot));
        for a in &m.arms {
            let angle = self.clock.orbit * a.ratio;
            let (sin, cos) = angle.to_radians().sin_cos();
            let [x, y] = a.pivot;
            let (u, v) = (a.centre[0] - x, a.centre[1] - y);
            let at = [(x + u * cos - v * sin) * s, (y + v * cos + u * sin) * s];
            let name = *self
                .sheets
                .sprites
                .get_key_value(a.sprite.as_str())
                .expect("arm sheet")
                .0;
            plan.arms.push((name, at, angle));
        }
        let (sheets, plan) = (Arc::clone(&self.sheets), Arc::new(plan));
        let st = &self.stage;
        let (left, top, rows, width) = (st.left, st.top, st.rows, st.width);
        let work: crew::Work<Vec<[u8; 4]>> = Arc::new(move |i, pixels| {
            let sprite = |name: &str| &sheets.sprites[name];
            let at = |[x, y]: [f64; 2]| [x - left as f64, y];
            let gears: Vec<_> = plan
                .gears
                .iter()
                .map(|&(name, pivot, angle, inner)| sprite(name).turn(at(pivot), angle, inner))
                .collect();
            let fixtures: Vec<_> = plan
                .fixtures
                .iter()
                .map(|&(name, pivot)| sprite(name).fixed(pivot).shift(left))
                .collect();
            let arms: Vec<_> = plan
                .arms
                .iter()
                .map(|&(name, pivot, angle)| sprite(name).turn(at(pivot), angle, 0.))
                .collect();
            raster::animate(
                pixels,
                width,
                [left, top + i * rows],
                &sheets.clean,
                &plan.rects,
                &gears,
                &fixtures,
                &arms,
            );
        });
        let stripes = std::mem::take(&mut self.stage.stripes);
        self.stage.stripes = self.crew.run(stripes, &work);
        let mut damage = self.rects.clone();
        damage.extend(changes);
        damage
    }
}

/// Where the turning parts can paint at `scale`: the train and both indexes.
fn damage(s: f64) -> Vec<[i32; 4]> {
    let m = book();
    let mut rects = vec![m.damage.map(|x| (x * s).round() as i32)];
    for g in m.gears.iter().filter(|g| g.sprite.starts_with("index-")) {
        let [x, y] = g.pivot.map(|v| v * s);
        let r = 104. * s + 2.;
        rects.push([
            (x - r) as i32,
            (y - r) as i32,
            (x + r).ceil() as i32,
            (y + r).ceil() as i32,
        ]);
    }
    rects
}

#[derive(Clone, Copy, PartialEq)]
struct Stamp {
    name: &'static str,
    at: [f64; 2],
    width: f64,
    value: f64,
    smooth: bool,
}

impl Stamp {
    fn rect(self, p: &Pixmap, s: f64) -> [i32; 4] {
        let [x, y] = self.at;
        let w = p.width() as i32;
        let h = p.height() as i32;
        let x = (x * s - f64::from(w) * 0.5).round() as i32;
        let y = (y * s - f64::from(h) * 0.5).round() as i32;
        [x, y, x + w, y + h]
    }
}

impl Movement {
    fn pixels(&self, stamp: Stamp) -> Pixmap {
        if stamp.name == "overload" {
            let dim = (160. * self.scale).round() as i32;
            let [x, y] = stamp
                .at
                .map(|v| (v * self.scale - f64::from(dim) * 0.5).round() as i32);
            let rect = resvg::tiny_skia::IntRect::from_xywh(x, y, dim as u32, dim as u32)
                .expect("lamp rect");
            let mut p = self.sheets.clean.clone_rect(rect).expect("lamp");
            let lamp = LampSpec {
                id: String::new(),
                name: String::new(),
                pos: [dim as f32 / 2.; 2],
                dome_r: 27. * self.scale as f32,
                bezel_outer_r: 41. * self.scale as f32,
                color_srgb: [237, 41, 9],
                core_srgb: [255, 183, 65],
                faceted: true,
                default_drive: 0.,
            };
            panel3d::render_lamp_with_radius(
                78. * self.scale as f32,
                &mut p,
                &lamp,
                stamp.value as f32,
                FaceRect {
                    x0: 0,
                    y0: 0,
                    x1: dim,
                    y1: dim,
                },
            );
            return p;
        }
        let atlas = &self.sheets.sprites[stamp.name];
        let frame = if stamp.smooth && atlas.spec.cell_w > 190 && self.crew.lanes() > 1 {
            self.knob(stamp.name, stamp.value)
        } else {
            atlas.frame(stamp.value, stamp.smooth)
        };
        atlas.fit(frame, stamp.width * self.scale)
    }

    /// A large knob's smooth frame, its rows shared with the crew.
    fn knob(&self, name: &'static str, value: f64) -> Pixmap {
        let spec = &self.sheets.sprites[name].spec;
        let (w, h) = (spec.cell_w as usize, spec.cell_h as usize);
        let rows = h.div_ceil(self.crew.lanes());
        let stripes = (0..h)
            .step_by(rows)
            .map(|y| vec![0u8; rows.min(h - y) * w * 4])
            .collect();
        let sheets = Arc::clone(&self.sheets);
        let work: crew::Work<Vec<u8>> = Arc::new(move |i, pixels| {
            let atlas = &sheets.sprites[name];
            let knob = panel3d::KnobRows::new(&atlas.pix, &atlas.spec, value as f32, 1.);
            for (n, line) in pixels.chunks_exact_mut(w * 4).enumerate() {
                knob.row(line, (i * rows + n) as i32);
            }
        });
        let mut out = Pixmap::new(w as u32, h as u32).expect("knob cell");
        let mut at = 0;
        for stripe in self.crew.run(stripes, &work) {
            out.data_mut()[at..at + stripe.len()].copy_from_slice(&stripe);
            at += stripe.len();
        }
        out
    }

    fn controls(&mut self, scene: &Scene, input: Input, damage: &mut Vec<[i32; 4]>) {
        let mut i = 0;
        let mut place = |stamp: Stamp| {
            if let Some((old, p)) = self.cache.get(i) {
                if *old == stamp {
                    i += 1;
                    return;
                }
                damage.push(old.rect(p, self.scale));
            }
            let p = self.pixels(stamp);
            damage.push(stamp.rect(&p, self.scale));
            if i == self.cache.len() {
                self.cache.push((stamp, p))
            } else {
                self.cache[i] = (stamp, p)
            }
            i += 1;
        };
        for p in &book().controls {
            let mut at = p.pos;
            let mut smooth = false;
            let (name, width, value) = match p.kind.as_str() {
                "knob" => {
                    smooth = true;
                    let large = p.id == "cutoff";
                    let span = if large {
                        book().drive.cutoff_sweep
                    } else {
                        280.
                    };
                    let (name, ratio) = if large {
                        ("crown", 384. / 294.)
                    } else {
                        ("pot", 240. / 178.)
                    };
                    (
                        name,
                        p.size[0] * ratio,
                        0.5 + (val(scene, &p.param) - 0.5) * span / 300.,
                    )
                }
                "selector" => {
                    let value = if let Some(n) = WAVEFORMS.iter().position(|id| *id == p.param)
                        && scene.shape[n].continuous
                    {
                        smooth = true;
                        // Frame seven extends the six detents through the
                        // last 0.95 step of continuous pulse-width travel.
                        scene.shape[n].at / 6.
                    } else {
                        val(scene, &p.param) * 5. / 6.
                    };
                    ("selector", p.size[0] * (208. / 154.), value)
                }
                "switch" => {
                    let on = match p.id.as_str() {
                        "power" => scene.power,
                        "poly" => input.mode == 1,
                        "analog_on" | "spread_on" => val(scene, &p.param) > 0.,
                        _ => val(scene, &p.param) >= 0.5,
                    };
                    ("rocker", 160., f64::from(on))
                }
                "slider" => {
                    at[0] += (val(scene, &p.param) - 0.5) * p.travel;
                    ("slider", 104., 0.)
                }
                "wheel" => {
                    let pitch = p.param == "pitch_wheel";
                    let midi = if pitch { scene.midi.0 } else { scene.midi.1 };
                    (
                        "wheel",
                        208.,
                        art::wheel_shown(pitch, val(scene, &p.param), midi),
                    )
                }
                "lamp" if p.id == "overload" => ("overload", 160., scene.overload),
                "lamp" => ("power", 144., f64::from(scene.power)),
                _ => continue,
            };
            place(Stamp {
                name,
                at,
                width,
                value,
                smooth,
            });
        }
        place(Stamp {
            name: "glass",
            at: book().gears[0].pivot,
            width: 480.,
            value: 0.,
            smooth: false,
        });
        place(Stamp {
            name: "toggle",
            at: [665. / units(), (AUX_Y + 12. - panel().top()) / units()],
            width: 92.,
            value: val(scene, "quality"),
            smooth: false,
        });
    }

    pub(crate) fn composite(&self, patch: &mut Pixmap, [x0, y0, x1, y1]: [i32; 4]) {
        for (stamp, p) in &self.cache {
            if stamp.name == "power" && stamp.value == 0. {
                continue;
            }
            let [x, y, r, b] = stamp.rect(p, self.scale);
            if x < x1 && r > x0 && y < y1 && b > y0 {
                raster::blit(patch, p, x, y, [x0, y0, x1, y1]);
            }
        }
    }
}

pub(crate) fn displays(scene: &Scene, input: Input) -> [art::Layer; 4] {
    let text = |id: &str, t: String, size: f64| {
        let p = part(id);
        let [w, h] = p.size.map(|x| x * units() / 2.);
        art::Layer {
            origin: centre(p.pos),
            bounds: [-w, -h, w, h],
            body: format!(
                "<text text-anchor='middle' y='{}' font-size='{size}' fill='#ffe4ac' font-weight='bold'>{t}</text>",
                size * 0.35
            ),
            ..Default::default()
        }
    };
    let percent = |id: &str| format!("{} %", (100. * val(scene, id)).round());
    [
        text(
            "voice_count",
            format!("{}", 2 + (8. * val(scene, "voices")).round() as u32),
            36.,
        ),
        text(
            "realtime_status",
            ["MONO", "POLY", "UNISON"][input.mode.min(2)].into(),
            26.,
        ),
        text("analog_value", percent("entropy"), 25.),
        text("spread_value", percent("spread"), 25.),
    ]
}

impl Stage {
    /// Restores the frame inside `clip` from the background, with the moving
    /// box from the stage.
    fn restore(&self, frame: &mut Pixmap, bg: &Pixmap, [x0, y0, x1, y1]: [i32; 4]) {
        let st = self;
        let stride = frame.width() as usize;
        let out = frame.data_mut().as_chunks_mut::<4>().0;
        let back = bg.data().as_chunks::<4>().0;
        let (x0, x1) = (x0 as usize, x1 as usize);
        let (lo, hi) = (x0.max(st.left), x1.min(st.left + st.width));
        for y in y0 as usize..y1 as usize {
            let line = &mut out[y * stride..(y + 1) * stride];
            let from = &back[y * stride..(y + 1) * stride];
            match st.row(y).filter(|_| lo < hi) {
                Some(staged) => {
                    line[x0..lo].copy_from_slice(&from[x0..lo]);
                    line[lo..hi].copy_from_slice(&staged[lo - st.left..hi - st.left]);
                    line[hi..x1].copy_from_slice(&from[hi..x1]);
                }
                None => line[x0..x1].copy_from_slice(&from[x0..x1]),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Lettering, Look, Renderer};
    use std::time::Duration;

    #[test]
    fn both_pitch_contacts_keep_a_tooth_opposite_a_space() {
        let g = &book().gears;
        let (sun, ring) = (&g[0], &g[1]);
        assert_eq!(sun.pivot, ring.pivot);
        assert_eq!(sun.sign, 1.);
        for p in &g[2..8] {
            let dx = p.pivot[0] - sun.pivot[0];
            let dy = sun.pivot[1] - p.pivot[1];
            let a = dx.atan2(dy).to_degrees();
            assert!((dx.hypot(dy) - sun.pitch - p.pitch).abs() < 1e-8);
            assert!((dx.hypot(dy) - ring.pitch + p.pitch).abs() < 1e-8);
            for step in -3600..=3600 {
                let phase = |w: &Gear, dir: f64| {
                    (dir - w.phase - w.displacement(f64::from(step) * 0.25)) * w.teeth / 360.
                };
                for contact in [
                    phase(sun, a) + phase(p, a + 180.),
                    phase(ring, a) - phase(p, a),
                ] {
                    assert!(
                        (contact.rem_euclid(1.) - 0.5).abs() < 1e-9,
                        "{} at quarter-degree step {step}",
                        p.sprite
                    );
                }
            }
        }
    }

    #[test]
    fn brass_orrery_restores_the_same_frame_at_fractional_scale() {
        let mut r = Renderer::with_pack(
            Look::brass_orrery(),
            Lettering::Standard,
            1001. / art::W,
            1.,
        );
        let mut s = Scene::default();
        let now = Instant::now();
        let input = Input::default();
        assert!(r.render_at(&s, input, now));
        let original = r.frame().data().to_vec();
        assert!(!r.render_at(&s, input, now));
        let before = s.clone();
        for name in [
            "cutoff",
            "mod_wheel",
            "entropy",
            "spread",
            "filter_mod",
            "contour_amount",
        ] {
            s.values[controls::index(name).unwrap()] = 0.81;
        }
        s.overload = 1.;
        assert!(r.render_at(&s, input, now));
        assert!(r.damages().iter().all(|d| d[2] - d[0] < 1001));
        assert!(original != r.frame().data());
        assert!(r.render_at(&before, input, now));
        assert!(
            original == r.frame().data(),
            "a dirty edge left pixels behind"
        );
        assert!(r.render_at(&before, input, now + Duration::from_millis(16)));
    }

    #[test]
    fn brass_orrery_clock_tracks_the_voice_and_stops_when_off() {
        let mut scene = Scene::default();
        let now = Instant::now();
        let tick = Duration::from_millis(55);
        let mut clock = Clock::default();
        let input = Input {
            filter: 0.5,
            mode: 0,
        };
        clock.step(&scene, input, now);
        clock.step(&scene, input, now + tick);
        assert!((clock.modulation - 136. * (1. - (-1.0_f64).exp())).abs() < 1e-9);
        assert!(clock.drift > 0.);
        scene.power = false;
        let before = (clock.sun, clock.orbit);
        clock.step(&scene, Input::default(), now + 2 * tick);
        assert_eq!(before, (clock.sun, clock.orbit));
    }

    #[test]
    fn filter_modulation_turns_the_sun_on_the_cutoff_knobs_scale() {
        let scene = Scene::default();
        let now = Instant::now();
        let sweep = book().drive.cutoff_sweep;
        let settle = |filter: f64| {
            let mut clock = Clock::default();
            let input = Input { filter, mode: 0 };
            for n in 0..200 {
                clock.step(&scene, input, now + Duration::from_millis(50) * n);
            }
            clock.modulation
        };
        // A quarter of the knob's travel from the voice turns the sun as a quarter turn of the knob.
        assert!((settle(0.25) - 0.25 * sweep).abs() < 1e-6);
        assert!((settle(-0.25) + 0.25 * sweep).abs() < 1e-6);
        // At most one full sweep either way, and never a runaway or NaN angle.
        assert!((settle(7.) - sweep).abs() < 1e-6);
        assert!((settle(f64::NEG_INFINITY) + sweep).abs() < 1e-6);
        assert_eq!(settle(f64::NAN), 0.);
    }
}
