//! Live engraving above the cabinet sprites. All radii, trim offsets and
//! angles below are measured in the same 3840-wide space as the manifests.
use super::{Instrument, val};
use crate::{
    Finish::{self, *},
    Look, Pixmap, Scene,
    art::{self, Layer, polar},
    controls,
    panel3d::{self, FaceRect, LampSpec},
    render::{MOD_KEYS, TIMED_DIALS, TIMED_KEYS, WAVEFORMS},
};
use std::fmt::Write;

const UNIT: f64 = super::UNIT;

pub(super) fn continuous_angle(span: f64, at: f64) -> f64 {
    (at.clamp(0., art::SHAPE_PLACES) / art::SHAPE_PLACES - 0.5) * span
}

struct Dial {
    origin: (f64, f64),
    radius: f64,
    span: f64,
    finish: Finish,
}

impl Dial {
    fn new(look: &Look, id: &str) -> Self {
        let (width, span) = if let Some(face) = look.instrument() {
            let part = face
                .manifest()
                .controls
                .iter()
                .find(|p| p.id == id)
                .expect("dial");
            (part.size[0], part.span)
        } else {
            let part = super::super::part(id);
            (part.size[0], 280.)
        };
        Self {
            origin: centre(look, id),
            radius: width / 2.,
            span,
            finish: look.finish().expect("mechanical dial"),
        }
    }

    fn angle(&self, at: f64) -> f64 {
        if self.finish == Brass {
            // Seven cells, -100° through +140°. The last stop is 0.05
            // steps short of cell seven, just as on the physical selector.
            -100. + 40. * at.clamp(0., art::SHAPE_PLACES)
        } else {
            continuous_angle(self.span, at)
        }
    }

    fn track(&self) -> f64 {
        self.radius
            + match self.finish {
                Brass => 8.,
                Marble => 13.,
                Works => 15.,
                Ligne => 10.,
            }
    }

    fn arc(&self, third: bool) -> Layer {
        let palette = self.finish.palette();
        let r = self.track();
        let (start, end) = (self.angle(0.), self.angle(art::SHAPE_PLACES));
        let (x, y) = polar(r, start);
        let (u, v) = polar(r, end);
        let width = (r * 0.045).max(3.);
        let path = format!("M{x} {y}A{r} {r} 0 1 1 {u} {v}");
        let mut body = format!(
            "<path d='{path}' fill='none' stroke='{}' stroke-width='{}' opacity='.7'/><g fill='none' stroke='{}' stroke-width='{width}' stroke-linecap='round'><path d='{path}'/>",
            palette.bezel,
            width + 2.,
            palette.accent
        );
        for angle in [start, end] {
            let (x, y) = polar(r - 4., angle);
            let (u, v) = polar(r + 4., angle);
            write!(body, "<path d='M{x} {y}L{u} {v}'/>").expect("write to string");
        }
        body.push_str("</g>");
        if third {
            // The two old symbols are etched in the face. Reprint just their
            // seats, leaving the ticks and the neighbouring dial untouched.
            let (seats, size) = match self.finish {
                Brass => ([(-88., -51., "#20313c"), (-35., -96., "#20313c")], 1.22),
                Marble => ([(-90., -19., "#d5cfc6"), (-40., -82., "#d5d0c6")], 1.12),
                Works => (
                    [(-128., -41., "#242a27"), (-55., -123., "url(#shade)")],
                    1.65,
                ),
                Ligne => ([(-75., -45., "#d6cfc4"), (-30., -83., "#d7d1c6")], 1.03),
            };
            if self.finish == Works {
                // The upper saw lies in the shadow cast by the MOD key.
                body.push_str("<defs><linearGradient id='shade' x2='0' y2='1'><stop stop-color='#1b201e'/><stop offset='1' stop-color='#252a26'/></linearGradient></defs>");
            }
            for ((x, y, enamel), glyph) in seats.into_iter().zip([art::REVERSE_SHARK, art::REVERSE])
            {
                write!(
                    body,
                    "<g transform='translate({x} {y}) scale({size})'>\
                     <rect x='-14' y='-11' width='28' height='22' rx='4' fill='{enamel}'/>\
                     <path d='{glyph}' stroke='{}' fill='none' stroke-width='2.6' stroke-linejoin='round'/></g>",
                    palette.ink
                )
                .expect("write to string");
            }
        }
        layer(self.origin, r + 64., body)
    }

    fn orb(&self, at: f64, way: art::ModWay) -> Layer {
        let (x, y) = polar(self.track(), self.angle(at));
        let origin = (self.origin.0 + x * UNIT, self.origin.1 + y * UNIT);
        let r = (self.radius * 0.13).max(7.);
        let colour = way.light();
        layer(
            origin,
            3. * r,
            format!(
                "<defs><radialGradient id='bead' fx='.4' fy='.32'><stop stop-color='white'/><stop offset='.68' stop-color='{colour}'/><stop offset='1' stop-color='{colour}' stop-opacity='.25'/></radialGradient></defs><circle r='{}' fill='{colour}' opacity='.26'/><circle r='{r}' fill='url(#bead)' stroke='{colour}' stroke-width='2'/>",
                r * 1.75
            ),
        )
    }

    fn timed(&self, selected: usize) -> Layer {
        let p = self.finish.palette();
        let inner = self.radius + if self.finish == Marble { 7. } else { 1. };
        let width = match self.finish {
            Works => 40.,
            Brass => 25.,
            Marble => 25.,
            Ligne => 27.,
        };
        let r = inner + width;
        let (enamel, foot) = match self.finish {
            Brass => ("#1c3041", self.radius + 12.),
            Works => ("#252a29", 119.),
            Marble => ("#d6cec3", 75.),
            Ligne => ("#dfd7ca", 66.),
        };
        // A D-shaped insert clears the FREQUENCY legend at the foot
        // while covering the old plus/minus marks at the two shoulders.
        let outer = match self.finish {
            Works => 143.,
            Ligne => 84.,
            _ => r + 3.,
        };
        let chord = (outer * outer - foot * foot).sqrt();
        let mut body = format!(
            "<path d='M-{chord} {foot}A{outer} {outer} 0 1 1 {chord} {foot}Z M-{inner} 0a{inner} {inner} 0 1 0 {} 0a{inner} {inner} 0 1 0 -{} 0Z' fill='{enamel}' fill-rule='evenodd' stroke='{}' stroke-width='1.35'/>",
            inner * 2.,
            inner * 2.,
            p.edge
        );
        for i in 0..=controls::TIMED_STEPS {
            let a = (i as f64 / controls::TIMED_STEPS as f64 - 0.5) * self.span;
            let label = art::TIMED_NUMBERS.iter().find(|(k, _)| *k == i);
            let (x, y) = polar(inner + 1., a);
            let (u, v) = polar(inner + width * if label.is_some() { 0.34 } else { 0.2 }, a);
            let (ink, weight) = if selected == i {
                (p.accent, 5.)
            } else {
                (p.ink, 2.)
            };
            write!(
                body,
                "<path d='M{x} {y}L{u} {v}' stroke='{ink}' stroke-width='{weight}'/>"
            )
            .expect("write to string");
            if let Some((_, text)) = label {
                let (x, y) = polar(inner + width * 0.69, a);
                let size = width * 0.59;
                write!(body,"<text x='{x}' y='{}' font-size='{size}' font-weight='700' fill='{ink}' text-anchor='middle'>{text}</text>",y+size*0.34).expect("write to string");
            }
        }
        layer(self.origin, outer + 2., body)
    }
}

fn centre(look: &Look, id: &str) -> (f64, f64) {
    look.arrangement.controls[controls::index(id).expect("control")].centre()
}

fn layer(origin: (f64, f64), extent: f64, body: String) -> Layer {
    let d = extent * UNIT;
    Layer {
        origin,
        bounds: [-d, -d, d, d],
        body: format!("<g transform='scale({UNIT})'>{body}</g>"),
        ..Layer::default()
    }
}

fn key(look: &Look, scene: &Scene, id: &str, colour: &str) -> Layer {
    let inert = super::super::inert(scene, id);
    let lit = !inert && val(scene, id) >= 0.5;
    let (w, h) = if let Some(face) = look.instrument() {
        let part = face
            .manifest()
            .controls
            .iter()
            .find(|p| p.id == id)
            .expect("switch");
        (part.size[0], part.size[1])
    } else {
        (154., 84.)
    };
    let body = if inert {
        format!(
            "<rect x='{}' y='{}' width='{w}' height='{h}' rx='7' fill='#121c27' opacity='.45'/><path d='M-12 {}h24' stroke='#b9c2c8' stroke-width='4'/>",
            -w / 2.,
            -h / 2.,
            h * 0.36
        )
    } else if lit {
        let y = h * 0.38;
        let d = w * 0.28;
        format!(
            "<path d='M-{d} {y}H{d}' stroke='#17202a' stroke-width='10'/><path d='M-{d} {y}H{d}' stroke='{colour}' stroke-width='7'/><path d='M-{d} {y}H{d}' stroke='white' stroke-width='1.6' opacity='.85'/>"
        )
    } else {
        return Layer::default();
    };
    layer(centre(look, id), w * 0.52, body)
}

pub(crate) fn layers(look: &Look, scene: &Scene, out: &mut Vec<Layer>) {
    let finish = look.finish().expect("cabinet");
    let p = finish.palette();
    for (n, id) in WAVEFORMS.into_iter().enumerate() {
        let shape = scene.shape[n];
        let dial = Dial::new(look, id);
        out.push(if shape.continuous {
            dial.arc(n == 2)
        } else {
            Layer::default()
        });
        out.push(
            shape
                .orb
                .filter(|_| shape.continuous)
                .map_or_else(Layer::default, |at| dial.orb(at, shape.way)),
        );
        out.push(key(look, scene, MOD_KEYS[n], shape.way.light()));
    }
    for (n, on) in scene.timed_dials().into_iter().enumerate() {
        out.push(if on {
            Dial::new(look, TIMED_DIALS[n]).timed(scene.timed[n].division)
        } else {
            Layer::default()
        });
        out.push(key(look, scene, TIMED_KEYS[n], p.accent));
    }
    let glide = if scene.glide_long {
        let dial = Dial::new(look, "glide");
        let size = (dial.radius * 0.31).max(19.);
        let origin = (
            dial.origin.0,
            dial.origin.1 + (dial.radius + size * 0.54) * UNIT,
        );
        let body = format!(
            "<text y='{}' font-size='{size}' font-weight='700' text-anchor='middle' fill='{}'>×5</text>",
            size * 0.34,
            p.accent
        );
        layer(origin, size, body)
    } else {
        Layer::default()
    };
    out.push(glide);
}

// The pressure gauge has no overload LED sprite, and the console has an
// ULTRA engraving without a jewel. Light these seats directly on the metal.
#[derive(PartialEq, Clone, Copy)]
pub(crate) struct Pilot {
    at: [f32; 2],
    radius: f32,
    drive: f32,
    red: bool,
}

pub(crate) fn pilots(look: &Look, scene: &Scene, scale: f64) -> impl Iterator<Item = Pilot> {
    let mut lamps = [None; 4];
    let mut seats = lamps.iter_mut();
    let mut add = |at: [f64; 2], radius: f64, drive: f64, red| {
        let scale = scale * UNIT;
        *seats.next().expect("pilot seat") = Some(Pilot {
            at: at.map(|v| (v * scale) as f32),
            radius: (radius * scale) as f32,
            drive: drive as f32,
            red,
        });
    };
    let ultra = if scene.opening.hidden || !scene.power {
        0.
    } else {
        scene.opening.coil * (0.78 + 0.22 * scene.opening.level)
    };
    match look.instrument() {
        None => add([1093., 2111.], 9., ultra, false),
        Some(Instrument::PneumaticWorks) => {
            let on = scene.power && !scene.opening.hidden;
            let setting = (val(scene, "quality") * 2.).round() as usize;
            for (i, at) in [[3441., 1685.], [3554., 1628.], [3679., 1685.]]
                .into_iter()
                .enumerate()
            {
                let drive = if i == 2 {
                    ultra
                } else {
                    f64::from(on && setting == i)
                };
                add(at, 8., drive, false);
            }
            add([1858., 775.], 14., scene.overload, true);
        }
        _ => {}
    }
    lamps.into_iter().flatten()
}

impl Pilot {
    pub(crate) fn rect(self) -> [i32; 4] {
        let [x, y] = self.at;
        let d = (self.radius * 4.).ceil() + 1.;
        [
            (x - d).floor() as i32,
            (y - d).floor() as i32,
            (x + d).ceil() as i32,
            (y + d).ceil() as i32,
        ]
    }

    pub(crate) fn paint(self, frame: &mut Pixmap, [x0, y0, x1, y1]: [i32; 4]) {
        let [l, t, r, b] = self.rect();
        if x1 <= l || x0 >= r || y1 <= t || y0 >= b {
            return;
        }
        // Replace the permanently lit HI lens. The gauge jewel also needs
        // a dark socket under its light, otherwise it washes out on ivory.
        let [cx, cy] = self.at;
        let stride = frame.width() as usize;
        for row in t.max(y0)..b.min(y1) {
            for col in l.max(x0)..r.min(x1) {
                let dx = col as f32 + 0.5 - cx;
                let dy = row as f32 + 0.5 - cy;
                let rho = dx.hypot(dy) / self.radius;
                if rho > 1.33 {
                    continue;
                }
                let colour = if rho > 1.14 {
                    if dx + dy < 0. {
                        [210, 153, 76]
                    } else {
                        [114, 70, 23]
                    }
                } else if rho > 0.97 {
                    [21, 15, 10]
                } else if (dx / self.radius + 0.36).hypot(dy / self.radius + 0.45) < 0.22 {
                    [166, 119, 78]
                } else if self.red {
                    [74, 11, 5]
                } else {
                    [44, 25, 8]
                };
                let index = (row as usize * stride + col as usize) * 4;
                frame.data_mut()[index..index + 3].copy_from_slice(&colour);
            }
        }
        let lamp = LampSpec {
            id: String::new(),
            name: String::new(),
            pos: self.at,
            dome_r: self.radius,
            bezel_outer_r: self.radius * 1.27,
            color_srgb: if self.red {
                [246, 34, 4]
            } else {
                [255, 157, 24]
            },
            core_srgb: if self.red {
                [255, 171, 48]
            } else {
                [255, 241, 171]
            },
            faceted: true,
            default_drive: 0.,
        };
        panel3d::render_lamp_with_radius(
            4. * self.radius,
            frame,
            &lamp,
            self.drive,
            FaceRect { x0, y0, x1, y1 },
        );
    }
}
