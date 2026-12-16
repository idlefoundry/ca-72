//! Poses are absolute. A skipped UI tick can advance the escapement, but
//! cannot change a knob's reading, a valve's centre or a needle's pivot.
use super::*;

#[derive(Clone, Copy, PartialEq)]
pub(super) struct Pose {
    pub name: &'static str,
    pub at: [f64; 2],
    pub frame: f64,
    pub turn: Option<f64>,
    pub zoom: f64,
    pub bottom: f64,
    pub visible: bool,
}

impl Pose {
    fn new(name: &'static str, at: [f64; 2]) -> Self {
        Self {
            name,
            at,
            frame: 0.,
            turn: None,
            zoom: 1.,
            bottom: f64::INFINITY,
            visible: true,
        }
    }
    fn rotate(mut self, deg: f64) -> Self {
        self.turn = Some(deg);
        self
    }
}

#[derive(Default)]
pub(super) struct Clock {
    last: Option<Instant>,
    cycles: f64,
    filter: f64,
    level: f64,
    drive: f64,
}

impl Clock {
    pub(super) fn poses(
        &mut self,
        face: Instrument,
        s: &Scene,
        input: Input,
        now: Instant,
    ) -> Vec<Pose> {
        let elapsed = self
            .last
            .replace(now)
            .map(|t| now.saturating_duration_since(t).as_secs_f64().min(0.1));
        let dt = elapsed.unwrap_or_default();
        let follow = |old: f64, target: f64, tau: f64| {
            let v = if s.power && target.is_finite() {
                target
            } else {
                0.
            };
            if elapsed.is_none() || (v - old).abs() < 1e-5 {
                v
            } else {
                v + (old - v) * (-dt / tau).exp()
            }
        };
        self.filter = follow(self.filter, input.filter.clamp(-1., 1.), 0.055);
        self.level = follow(self.level, s.performance.output.clamp(0., 1.), 0.075);
        self.drive = follow(self.drive, s.overload.clamp(0., 1.), 0.044);
        let mut plan = Vec::with_capacity(160);
        let cutoff = (val(s, "cutoff") + self.filter).clamp(0., 1.);
        let q = val(s, "emphasis");
        match face {
            MarbleRun => {
                if s.power {
                    let wheel = art::wheel_shown(false, val(s, "mod_wheel"), s.midi.1);
                    self.cycles = (self.cycles + dt * (0.085 + 0.08 * wheel)).rem_euclid(1.);
                }
                self.marble(&mut plan, face.manifest(), s, cutoff);
            }
            PneumaticWorks => {
                // The two Bourdon dials have opposing scales, both 254 degrees.
                let pressure = (0.62 * self.level + 0.72 * self.drive).min(1.);
                let vacuum = (0.73 * q + 0.27 * (1. - cutoff)) * f64::from(s.power);
                plan.push(
                    Pose::new("overload", [1858., 716.]).rotate(-127. + 254. * pressure - 57.),
                );
                plan.push(Pose::new("vacuum", [1008., 852.]).rotate(127. - 254. * vacuum + 54.));
                let digits = bpm(s);
                for i in 0..3 {
                    let mut p = Pose::new("digit", [2765. + 68. * f64::from(i), 194.]);
                    let digit = digits
                        .chars()
                        .rev()
                        .nth(2 - i as usize)
                        .and_then(|c| c.to_digit(10));
                    p.frame = f64::from(digit.unwrap_or(0));
                    p.visible = s.power && digit.is_some();
                    plan.push(p);
                }
            }
            LigneClaire => {
                plan.push(Pose::new("vca", [3064., 616.]).rotate(-63. + 126. * self.level + 23.));
                // A mechanical spectrum: the silhouette of the original casting
                // under a moving low-pass response and a resonance peak.
                for (i, rest) in [
                    11., 18., 25., 39., 48., 43., 32., 23., 27., 34., 19., 14., 8.,
                ]
                .into_iter()
                .enumerate()
                {
                    let x = i as f64 / 12.;
                    let low = 1. / (1. + ((x - cutoff) * 11.).exp());
                    let peak = (-((x - cutoff) * 9.).powi(2)).exp() * q;
                    let h = if s.power {
                        (rest * (0.2 + 0.95 * self.level * (0.18 + low)) + 22. * peak * self.level)
                            .min(52.)
                    } else {
                        3.
                    };
                    // The full-height extrusion recedes into the slot. Its top
                    // bevel keeps the same thickness at every extension.
                    let mut p =
                        Pose::new("bars", [(1062. + 19. * i as f64) * 2.56, (103. - h) * 2.56]);
                    p.bottom = 198.;
                    p.frame = (i / 4) as f64;
                    plan.push(p);
                }
            }
        }
        for part in &face.manifest().controls {
            if let Some(pose) = part.pose(s) {
                plan.push(pose)
            }
        }
        plan
    }

    fn marble(&self, plan: &mut Vec<Pose>, m: &'static Manifest, s: &Scene, cutoff: f64) {
        let a = self.cycles * 360.;
        let mut ball = |color, point, spin: f64, size: f64| {
            let mut p = Pose::new(color, point);
            p.frame = (spin * 32.).rem_euclid(32.);
            if size < 1. {
                p.visible = size > 0.02;
                p.zoom = size;
                p.turn = Some(0.);
                p.frame = p.frame.floor();
            }
            plan.push(p);
        };
        // Six separate cubic paths from the milling drawing. Travel at
        // constant distance along the rails, including the S-bend.
        for (name, colors, phase, periods) in [
            ("osc1", &["scarlet"][..], 0.42, 2.),
            ("osc2", &["azure"][..], 0.24, 2.),
            ("osc3", &["honey"][..], 0.5, 2.),
            ("noise", &["clay"][..], 0.43, 2.),
            ("ext", &["scarlet", "honey"][..], 0.2, 2.),
            ("main", &["honey", "azure", "scarlet"][..], 0.12, 1.),
        ] {
            let path = &rails(m)[name];
            for (j, &color) in colors.iter().enumerate() {
                let t = (phase + self.cycles * periods + j as f64 / colors.len() as f64).fract();
                // Leave room for the four balls on the drum and the larger
                // one in the cup. The feeds rise and sink at the two ends.
                let (start, end) = if name == "main" {
                    (82., 116.)
                } else {
                    (44., 80.)
                };
                let distance = start + t * (path.length - start - end);
                let at = path.at(distance);
                let u = (t.min(1. - t) * 14.).min(1.);
                let size = u * u * (3. - 2. * u);
                ball(color, at, distance / (std::f64::consts::TAU * 43.), size);
            }
        }
        for (offset, color) in [
            (11., "honey"),
            (71., "clay"),
            (191., "scarlet"),
            (311., "azure"),
        ] {
            let (sin, cos) = (a + offset).to_radians().sin_cos();
            ball(
                color,
                [1934. + 217. * sin, 763. - 217. * cos],
                self.cycles * 5.,
                1.,
            );
        }
        let mut cup = Pose::new("scarlet", [3600., 763.]).rotate(0.);
        cup.frame = (self.cycles * 64.).floor() % 32.;
        cup.zoom = 67. / 43.;
        plan.push(cup);
        plan.push(Pose::new("rotor", [1934., 763.]).rotate(a));
        let contour = val(s, "contour_amount");
        for (i, (name, at)) in [
            ("gate0", [1548., 352.]),
            ("gate1", [1548., 702.]),
            ("gate2", [1548., 1174.]),
            ("gate3", [1548., 1314.]),
            ("gate4", [1548., 1591.]),
            ("gate5", [2582., 678.]),
            ("gate6", [3155., 848.]),
        ]
        .into_iter()
        .enumerate()
        {
            let open = match i {
                0 | 3 => cutoff,
                1 | 4 => (contour + self.filter).clamp(0., 1.),
                2 | 6 => self.level,
                _ => (cutoff + contour * self.filter).clamp(0., 1.),
            };
            let deg = match i {
                2 | 4 => 32. * open,
                5 => 18. - 51. * open,
                6 => 51. * open - 18.,
                _ => 32. * (1. - open),
            };
            plan.push(Pose::new(name, at).rotate(deg));
        }
    }
}

impl Part {
    fn pose(&'static self, s: &Scene) -> Option<Pose> {
        let name = self.id.as_str();
        let mut p = Pose::new(self.sheet.as_deref().unwrap_or(name), self.pos);
        match self.kind {
            Kind::Dial => {
                let angle = if let Some(i) =
                    crate::render::WAVEFORMS.iter().position(|&id| id == name)
                    && s.shape[i].continuous
                {
                    indicators::continuous_angle(self.span, s.shape[i].at)
                } else {
                    ((val(s, name) - 0.5) * self.span).clamp(-150., 150.)
                };
                if self.sheet.is_some() {
                    // Use the closest lit pose, then rotate only the residual
                    // fraction of a step. The witness never jumps a frame.
                    p.frame = ((angle + 150.) / 6.25).round();
                    p.turn = Some(angle + 150. - p.frame * 6.25);
                    p.zoom = self.size[0] / 168.;
                } else {
                    p.turn = Some(angle - self.zero);
                }
            }
            Kind::Wheel => {
                let pitch = name == "pitch_wheel";
                let midi = if pitch { s.midi.0 } else { s.midi.1 };
                p.frame = 32. * art::wheel_shown(pitch, val(s, name), midi).clamp(0., 1.);
            }
            Kind::Switch => {
                let value = if name == "power" {
                    f64::from(s.power)
                } else if super::super::inert(s, name) {
                    0.
                } else {
                    val(s, name)
                };
                p.frame = if matches!(name, "quality" | "note_priority") {
                    (2. * value).round()
                } else {
                    value.round()
                };
            }
            Kind::Key => {
                let note = usize::from(s.performance.root) + usize::from(self.note);
                p.visible =
                    note < 128 && s.performance.held[note / 64] & (1u64 << (note % 64)) != 0;
            }
            Kind::Lamp => {
                p.frame = match name {
                    "power_lamp" => f64::from(s.power),
                    "quality_indicator" if s.opening.hidden || !s.power => 0.,
                    "quality_indicator" => val(s, "quality"),
                    "overload" => s.overload.clamp(0., 1.),
                    _ => f64::from(
                        name.strip_prefix("velocity_lamp.")?.parse::<usize>().ok()?
                            <= s.velocity_lit,
                    ),
                };
            }
            Kind::Fixed => {}
            Kind::Screen | Kind::Button => return None,
        }
        Some(p)
    }
}

struct Rail {
    points: Vec<(f64, [f64; 2])>,
    length: f64,
}
fn rails(m: &Manifest) -> &'static BTreeMap<String, Rail> {
    static RAILS: OnceLock<BTreeMap<String, Rail>> = OnceLock::new();
    RAILS.get_or_init(|| {
        m.tracks
            .iter()
            .map(|(name, path)| (name.clone(), Rail::new(path)))
            .collect()
    })
}

impl Rail {
    fn new(path: &[[f64; 2]]) -> Self {
        let mut last = path[0];
        let mut length = 0.;
        let mut points = vec![(length, last)];
        for segment in path.windows(4).step_by(3) {
            for k in 1..=64 {
                let t = f64::from(k) / 64.;
                let u = 1. - t;
                let next = [0, 1].map(|i| {
                    u * u * u * segment[0][i]
                        + 3. * t * u * u * segment[1][i]
                        + 3. * t * t * u * segment[2][i]
                        + t * t * t * segment[3][i]
                });
                length += (last[0] - next[0]).hypot(last[1] - next[1]);
                points.push((length, next));
                last = next;
            }
        }
        Self { points, length }
    }
    fn at(&self, d: f64) -> [f64; 2] {
        let i = self.points.partition_point(|(n, _)| *n < d);
        let (a, p) = self.points[i - 1];
        let (b, q) = self.points[i];
        [0, 1].map(|k| p[k] + (q[k] - p[k]) * (d - a) / (b - a))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn continuous_witness_matches_the_engraved_sweep_including_the_last_step() {
        for face in Instrument::ALL {
            for (n, id) in crate::render::WAVEFORMS.into_iter().enumerate() {
                let p = face
                    .manifest()
                    .controls
                    .iter()
                    .find(|p| p.id == id)
                    .expect("waveform");
                let mut scene = Scene::default();
                scene.shape[n].continuous = true;
                for at in [
                    0.,
                    1.,
                    2.5,
                    art::SHAPE_PLACES / 2.,
                    5.,
                    5.7,
                    art::SHAPE_PLACES,
                ] {
                    scene.shape[n].at = at;
                    let pose = p.pose(&scene).expect("dial");
                    let zero = if p.sheet.is_some() {
                        pose.frame * 6.25 - 150.
                    } else {
                        p.zero
                    };
                    let witness = zero + pose.turn.expect("rotating pointer");
                    let target = -p.span / 2. + p.span * at / art::SHAPE_PLACES;
                    assert!(
                        (witness - target).abs() < 1e-8,
                        "{face:?} {id} {at}: {witness}"
                    );
                }
            }
        }
    }
}
