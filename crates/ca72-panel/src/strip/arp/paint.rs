use super::hardware::Cabinet;
use super::*;
use crate::{
    Lettering, Renderer, Skin, art,
    fonts::{Fonts, Weight},
    orrery::studio::Instrument,
    strip::{lfo, worn},
    svg::{Svg, colour},
};
use resvg::tiny_skia::{Paint, PathBuilder, Pixmap, PixmapPaint, Rect, Transform};
use std::fmt::Write;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(super) struct Finish {
    pub cabinet: Cabinet,
    pub ink: &'static str,
    pub trim: &'static str,
    pub pitch: &'static str,
    pub velocity: &'static str,
    pub lamp: (u8, u8, u8),
}

fn rgb(hex: &str) -> [u8; 3] {
    let [_, r, g, b] = u32::from_str_radix(&hex[1..], 16)
        .expect("phosphor")
        .to_be_bytes();
    [r, g, b]
}

fn lay(dst: &mut Pixmap, src: &Pixmap, x: i32, y: i32) {
    dst.draw_pixmap(
        x,
        y,
        src.as_ref(),
        &PixmapPaint::default(),
        Transform::identity(),
        None,
    );
}

struct Plate<'a> {
    svg: String,
    f: Finish,
    fonts: &'a Fonts,
    size: f64,
    scale: f64,
    dst: &'a mut Pixmap,
}

impl Plate<'_> {
    fn text(&mut self, x: f64, y: f64, label: &str, size: f64, width: f64, color: &str) {
        let size = size * self.size;
        let size =
            size.min(size * width / self.fonts.advance(label, size, Weight::Bold, 0.).max(1.));
        let y = self.fonts.baseline_for_centre(label, size, Weight::Bold, y);
        let label = crate::svg::escape(label);
        let _ = write!(
            self.svg,
            "<text x='{x}' y='{y}' text-anchor='middle' font-weight='600' font-size='{size}' fill='{color}'>{label}</text>"
        );
    }

    fn cap(&mut self, (x, y, w, h): (f64, f64, f64, f64), on: bool) {
        self.f
            .cabinet
            .button(self.dst, self.scale, (x, y, w, h), on);
    }

    fn key(&mut self, t: ArpTarget, label: &str, on: bool) {
        let (x, y, w, h) = rect(t);
        let y = y - TOP;
        self.cap((x, y, w, h), on);
        self.text(
            x,
            y - 1.,
            label,
            if matches!(t, Steps(_)) { 32. } else { 20. },
            w - 22.,
            self.key_ink(on),
        );
    }

    fn key_ink(&self, on: bool) -> &'static str {
        match self.f.cabinet {
            Cabinet::Classic | Cabinet::Realistic if !on => "#fff0cf",
            Cabinet::Classic | Cabinet::Realistic => worn::TAB_PRINT,
            _ => "#0c1720",
        }
    }

    fn sockets(&mut self, lettering: Lettering, options: &resvg::usvg::Options<'_>) {
        let mut print = Svg(String::new(), lettering);
        let f = self.f;
        let _ = write!(
            print.0,
            "<path d='M45 230H3063 M271 40V203 M1223 40V203 M2758 40V203' stroke='{}' stroke-width='3' fill='none' opacity='.8'/>",
            f.trim
        );
        for (i, dial) in [
            crate::controls::Dial::ArpRate,
            crate::controls::Dial::ArpOctaves,
            crate::controls::Dial::Percent,
            crate::controls::Dial::Percent,
        ]
        .into_iter()
        .enumerate()
        {
            let cx = UNITS[i] + super::super::UNIT_KNOB;
            art::draw_dial(&mut print, cx, ROW - TOP, dial);
        }
        let body = print.0.replace(colour::LEGEND, f.ink);
        let body = if f.cabinet == Cabinet::Realistic {
            crate::panel3d::realistic::silkscreen(&body)
        } else {
            body
        };
        let mut sockets = Svg::default();
        sockets.0.push_str("<defs><linearGradient id='socket' x2='0' y2='1'><stop stop-color='#747470'/><stop offset='.08' stop-color='#1e1e1b'/><stop offset='.9' stop-color='#080808'/><stop offset='1' stop-color='#494943'/></linearGradient></defs>");
        if f.cabinet == Cabinet::Realistic {
            sockets.0.push_str("<defs><linearGradient id='shade' x2='0' y2='1'><stop stop-opacity='.6'/><stop offset='1' stop-opacity='0'/></linearGradient></defs><rect x='15' y='0' width='3078' height='38' fill='url(#shade)'/>");
        }
        let displays = (0..4).map(Readout).chain([Steps(0)]);
        for t in displays.clone() {
            let (x, y, w, h) = rect(t);
            let (x, y) = (x - w / 2., y - TOP - h / 2.);
            let _ = write!(
                sockets.0,
                "<rect x='{}' y='{}' width='{}' height='{}' rx='7' fill='#000' opacity='.5'/><rect x='{}' y='{}' width='{}' height='{}' rx='7' fill='url(#socket)'/>",
                x - 3.,
                y - 1.,
                w + 10.,
                h + 10.,
                x - 4.,
                y - 4.,
                w + 8.,
                h + 8.
            );
        }
        for (i, l) in [Pitch, Velocity].into_iter().enumerate() {
            lfo::bezel(&mut sockets, i, scope(l));
        }
        worn::svg_over(options, self.dst, self.scale, &sockets.0);
        for t in displays {
            let (x, y, w, h) = rect(t);
            hardware::window(self.dst, self.scale, (x - w / 2., y - TOP - h / 2., w, h));
        }
        for (lane, color) in [(Pitch, f.pitch), (Velocity, f.velocity)] {
            let (x, y, w, h) = scope(lane);
            let inset = lfo::GLASS_IN;
            let size = (w - 2. * inset, h - 2. * inset);
            let px = |n: f64| (n * self.scale).round() as i32;
            let (face, glass) = lfo::scope_glass(
                self.scale,
                rgb(color),
                (px(size.0) as u32, px(size.1) as u32),
                size,
            );
            for layer in [&face, &glass] {
                lay(self.dst, layer, px(x + inset), px(y + inset));
            }
        }
        worn::svg_over(options, self.dst, self.scale, &body);
    }

    fn legend(&mut self) {
        let f = self.f;
        let (bg, line, ink) = ("#10161b", f.trim, f.pitch);
        self.svg = format!(
            "<rect width='3110' height='120' fill='{bg}'/><path d='M30 10H3078 M30 106H3078' stroke='{line}' stroke-width='3'/><path d='M56 77L102 41L149 65L198 32L247 59L298 47' fill='none' stroke='{ink}' stroke-width='5'/>"
        );
        self.text(570., 58., "ARPEGGIATOR", 46., 460., ink);
        self.text(1690., 58., "CLICK A STEP TO CYCLE", 29., 530., ink);
        for (i, (label, color, icon)) in [
            ("NOTE", ink, "M0 0h38"),
            ("REST", "#c7bdb0", "M0 0h9m18 0h9"),
            ("TIE", f.velocity, "M0 6q19 -24 38 0"),
        ]
        .iter()
        .enumerate()
        {
            let x = 2080 + i * 340;
            let _ = write!(
                self.svg,
                "<path d='{icon}' transform='translate({x} 58)' stroke='{color}' stroke-width='7' stroke-linecap='round' fill='none'/>"
            );
            self.text(x as f64 + 128., 58., label, 32., 160., color);
        }
    }

    fn panel(&mut self, s: &ArpScene) {
        let f = self.f;
        let ink = f.ink;
        for (x, title) in [(152., "ARP"), (748., "SHAPE"), (2914., "STEPS")] {
            self.text(x, 43., title, 25., 220., ink);
        }
        for b in ArpBank::ALL {
            for (i, label) in b.words().iter().enumerate() {
                let on = match b {
                    ArpBank::Arp => [s.on, s.latch][i],
                    ArpBank::Direction => s.direction == i,
                };
                self.key(Tab(b, i), label, on);
            }
        }
        for (i, label) in ["RATE", "OCTAVES", "GATE", "SWING"].iter().enumerate() {
            self.text(UNITS[i] + UNIT_READOUT, 55., label, 21., 164., ink);
            if i >= 2 {
                self.text(UNITS[i] + UNIT_READOUT, 200., "%", 19., 80., ink);
            }
        }
        self.key(Steps(-1), "−", false);

        self.key(Steps(1), "+", false);
        self.key(Auto, "AUTO", s.pattern.auto_steps);
        self.key(Draw, "DRAW", s.direction == DRAWN);
        self.key(Pattern, "PATTERN", s.direction != DRAWN);
        for (i, label) in ["TIDE", "RISE", "FALL", "ARCH", "ZIGZAG"]
            .iter()
            .enumerate()
        {
            self.key(
                Preset(i),
                label,
                s.direction == DRAWN
                    && !s.records.pitch_edited
                    && arp_contour::PRESETS[i].0 == s.records.pitch_preset,
            );
        }
        self.text(
            2050.,
            274.,
            "CLICK TO ADD    /    DRAG TO MOVE    /    RIGHT CLICK TO REMOVE",
            21.,
            907.,
            ink,
        );
        self.key(Retrigger, "RETRIGGER", false);
        self.key(Reset, "ALL NOTES", false);
        for (lane, title, y, invert, reverse) in [
            (
                Pitch,
                "PITCH",
                385.,
                s.pattern.pitch_invert,
                s.pattern.pitch_reverse,
            ),
            (
                Velocity,
                "VELOCITY",
                577.,
                s.pattern.velocity_invert,
                s.pattern.velocity_reverse,
            ),
        ] {
            self.text(239., y, title, 32., 324., ink);
            self.key(Invert(lane), "INVERT", invert);
            self.key(Reverse(lane), "REVERSE", reverse);
        }
        self.text(239., 720., "RESTS & TIES", 26., 340., ink);
        self.key(Wait(false), "SKIP", !s.pattern.wait);
        self.key(Wait(true), "WAIT", s.pattern.wait);
        self.graphs(s);
    }

    fn graphs(&mut self, s: &ArpScene) {
        let n = s.total();
        let w = GRAPH_W / n as f64;
        for (lane, color) in [(Pitch, self.f.pitch), (Velocity, self.f.velocity)] {
            let (top, h) = lane.bounds();
            let y = top - TOP;
            for i in 0..=n {
                let x = GRAPH_X + i as f64 * w;
                let opacity = if i % 4 == 0 { 0.35 } else { 0.15 };
                let _ = write!(
                    self.svg,
                    "<path d='M{x} {y}v{h}' stroke='{color}' stroke-width='2' opacity='{opacity}'/>"
                );
                if i < n && s.kind(i) == StepKind::Rest {
                    let _ = write!(
                        self.svg,
                        "<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{color}' opacity='.09'/>"
                    );
                }
            }
        }
        for i in 0..n {
            let x = GRAPH_X + (i as f64 + 0.5) * w;
            let k = s.kind(i);
            let on = k != StepKind::Rest;
            let ink = self.key_ink(on);
            let (label, mark) = match k {
                StepKind::Note => ("NOTE", "•"),
                StepKind::Rest => ("REST", "–"),
                StepKind::Tie => ("TIE", "~"),
            };
            let y = STEP_Y - TOP;
            let width = w - 8.;
            self.cap((x, y, width, STEP_H), on);
            self.text(x, y - 15., &format!("{:02}", i + 1), 23., width - 10., ink);
            self.text(
                x,
                y + 10.,
                if w >= 82. { label } else { mark },
                18.,
                width - 12.,
                ink,
            );
            let lamp = match k {
                StepKind::Note => self.f.pitch,
                StepKind::Rest => "#171615",
                StepKind::Tie => self.f.velocity,
            };
            let width = width * 0.46;
            let _ = write!(
                self.svg,
                "<rect x='{}' y='{}' width='{width}' height='6' rx='3' fill='{lamp}' stroke='#131413' stroke-width='2'/>",
                x - width / 2.,
                y + 22.
            );
        }
    }
}

fn scope(lane: Lane) -> (f64, f64, f64, f64) {
    let (top, h) = lane.bounds();
    (GRAPH_X - 31., top - TOP - 26., GRAPH_W + 62., h + 52.)
}

fn traces(dst: &mut Pixmap, scale: f64, f: Finish, s: &ArpScene) {
    let w = GRAPH_W / s.total() as f64;
    let px = |n: f64| (n * scale) as f32;
    for (l, points, color) in [
        (Pitch, &s.records.pitch_points, f.pitch),
        (Velocity, &s.records.velocity_points, f.velocity),
    ] {
        let (top, h) = l.bounds();
        let bottom = top - TOP + h;
        let mut path = PathBuilder::new();
        let mut nodes = PathBuilder::new();
        if l == Pitch && s.direction != DRAWN {
            for (i, v) in s.levels.iter().enumerate() {
                let x = GRAPH_X + w * i as f64;
                let y = px(bottom - h * v);
                path.move_to(px(x + 5.), y);
                path.line_to(px(x + w - 5.), y);
            }
        } else if points.is_empty() {
            let y = px(if s.pattern.velocity_invert {
                bottom - h * 0.01
            } else {
                bottom - h
            });
            path.move_to(px(GRAPH_X), y);
            path.line_to(px(GRAPH_X + GRAPH_W), y);
        } else {
            for (i, p) in points.iter().enumerate() {
                let (a, b) = l.transform(&s.pattern, p.x, p.y);
                let (x, y) = (px(GRAPH_X + a * GRAPH_W), px(bottom - b * h));
                if i == 0 {
                    path.move_to(x, y);
                } else {
                    path.line_to(x, y);
                }
                nodes.push_circle(x, y, px(7.));
            }
        }
        let color = rgb(color);
        lfo::stroke_trace(dst, scale, color, path, PathBuilder::new());
        if let Some(nodes) = nodes.finish() {
            let [r, g, b] = color;
            let mut paint = Paint::default();
            paint.set_color_rgba8(r, g, b, 255);
            dst.fill_path(
                &nodes,
                &paint,
                resvg::tiny_skia::FillRule::Winding,
                Transform::identity(),
                None,
            );
            paint.set_color_rgba8(255, 252, 231, 255);
            let stroke = resvg::tiny_skia::Stroke {
                width: px(2.),
                ..Default::default()
            };
            dst.stroke_path(&nodes, &paint, &stroke, Transform::identity(), None);
        }
    }
}

fn same_plate(a: &ArpScene, b: &ArpScene) -> bool {
    a.on == b.on
        && a.latch == b.latch
        && a.direction == b.direction
        && a.total() == b.total()
        && a.pattern == b.pattern
        && a.records.pitch_preset == b.records.pitch_preset
        && a.records.pitch_edited == b.records.pitch_edited
        && a.records.step_states == b.records.step_states
}

#[derive(Debug)]
pub struct ArpRenderer {
    scale: f64,
    skin: Skin,
    lettering: Lettering,
    finish: Option<Finish>,
    shown: Option<ArpScene>,
    header: Option<Pixmap>,
    plate: Pixmap,
    base: Pixmap,
    frame: Pixmap,
    damage: Option<[i32; 4]>,
}

impl ArpRenderer {
    pub fn new(scale: f64, skin: Skin, lettering: Lettering) -> Self {
        let frame = Pixmap::new(1, 1).expect("pixel");
        Self {
            scale,
            skin,
            lettering,
            finish: None,
            shown: None,
            header: None,
            plate: frame.clone(),
            base: frame.clone(),
            frame,
            damage: None,
        }
    }
    pub fn rescale(&mut self, scale: f64) {
        if self.scale != scale {
            self.scale = scale;
            self.shown = None;
        }
    }
    pub fn set_look(&mut self, skin: Skin, lettering: Lettering) {
        if (self.skin, self.lettering) != (skin, lettering) {
            self.skin = skin;
            self.lettering = lettering;
            self.shown = None;
        }
    }
    /// Cabinets whose face already supplies the navigation keys use this
    /// space for a step legend instead of a second live row of keys.
    pub fn header(&self) -> Option<&Pixmap> {
        self.header.as_ref()
    }

    pub fn frame(&self) -> &Pixmap {
        &self.frame
    }
    pub fn shadow(&self) -> Option<&Pixmap> {
        None
    }
    pub fn damage(&self) -> Option<[i32; 4]> {
        self.damage
    }

    pub fn render(&mut self, scene: &ArpScene, panel: &mut Renderer) -> bool {
        self.damage = None;
        let f = Cabinet::for_panel(panel).finish();
        if self.finish == Some(f) && self.shown.as_ref() == Some(scene) {
            return false;
        }
        let old = self.shown.as_ref();
        let rebuild = self.finish != Some(f) || old.is_none_or(|was| !same_plate(was, scene));
        let scale = self.scale;
        let options = resvg::usvg::Options::default();
        let lamp = worn::Lamp::of(f.lamp);
        if rebuild {
            self.finish = Some(f);
            let (w, h) = super::super::lower::size_at(scale, DEPTH);
            self.plate = Pixmap::new(w, h).expect("drawer");
            f.cabinet.face(&mut self.plate, scale);
            let lettered = resvg::usvg::Options {
                fontdb: panel.fonts().database(),
                font_family: crate::fonts::FAMILY.into(),
                ..Default::default()
            };
            let mut plate = Plate {
                svg: String::new(),
                f,
                fonts: panel.fonts(),
                size: self.lettering.strip_legend() / 21.,
                scale,
                dst: &mut self.plate,
            };
            plate.sockets(self.lettering, &lettered);
            plate.panel(scene);
            worn::svg_over(&lettered, plate.dst, scale, &plate.svg);
            self.header = panel.look().instrument().map(|_| {
                let height = (super::super::RAIL * scale).ceil() as u32 + 1;
                let mut band = Pixmap::new(w, height).expect("legend");
                plate.legend();
                worn::svg_over(&lettered, &mut band, scale, &plate.svg);
                band
            });
            let (x, y, w0, h0) = rect(Steps(0));
            if let Some(v) = worn::readout_cells(
                &options,
                scale,
                (x - w0 / 2., y - TOP - h0 / 2., w0, h0),
                2,
                &scene.total().to_string(),
                true,
                &lamp,
            ) {
                lay(&mut self.plate, &v.patch, v.left, v.top);
            }
            self.base = self.plate.clone();
            self.frame = Pixmap::new(w, h).expect("frame");
        }
        // A dragged node changes only the scopes. Keep the glass displays
        // and metalwork in the top row, and vice versa for a knob gesture.
        let width = self.base.width() as i32;
        let split = (230. * scale).round() as i32;
        for (i, id) in KNOB_PARAMS.iter().enumerate() {
            if !rebuild
                && old.is_some_and(|was| {
                    was.knobs[i] == scene.knobs[i] && was.readouts[i] == scene.readouts[i]
                })
            {
                continue;
            }
            let left = ((UNITS[i] - 189.) * scale).round() as i32;
            let right = ((UNITS[i] + 191.) * scale).round() as i32;
            worn::copy(&mut self.base, &self.plate, [left, 0, right, split]);
            if let Some((x, y, knob)) =
                crate::controls::index(id).and_then(|k| panel.paint_arp_knob(k, scene.knobs[i]))
            {
                lay(&mut self.base, &knob, x, y - top_px(scale));
            }
            let (x, y, w, h) = readout(i);
            let (text, lit) = &scene.readouts[i];
            if let Some(v) =
                worn::readout_patch(&options, scale, (x, y - TOP, w, h), text, *lit, &lamp)
            {
                lay(&mut self.base, &v.patch, v.left, v.top);
            }
        }
        if rebuild
            || old.is_none_or(|was| was.records != scene.records || was.levels != scene.levels)
        {
            let h = self.base.height() as i32;
            worn::copy(&mut self.base, &self.plate, [0, split, width, h]);
            traces(&mut self.base, scale, f, scene);
        }
        self.shown = Some(scene.clone());
        self.frame.data_mut().copy_from_slice(self.base.data());
        let (r, g, b) = f.lamp;
        let mut paint = Paint::default();
        let scale = self.scale as f32;
        let mut fill = |x: f64, y: f64, w: f64, h: f64, alpha: u8| {
            paint.set_color_rgba8(r, g, b, alpha);
            if let Some(r) = Rect::from_xywh(x as f32, y as f32, w as f32, h as f32) {
                self.frame
                    .fill_rect(r, &paint, Transform::from_scale(scale, scale), None);
            }
        };
        if let Some(i) = scene.active.filter(|&i| i < scene.total()) {
            let w = GRAPH_W / scene.total() as f64;
            let x = GRAPH_X + i as f64 * w;
            fill(x, 326., w, 367., 40);
            fill(x, 326., 4., 367., 245);
            fill(x + w * 0.2, 711., w * 0.6, 8., 255);
            fill(x + 3., 727., w - 6., 81., 65);
        }
        if let Some(t) = scene.hover.filter(|t| !matches!(t, Graph(_) | Strip)) {
            let (x, y, w, h) = rect(t);
            fill(x - w / 2., y - TOP + h / 2. - 4., w, 4., 230);
        }
        self.damage = Some([0, 0, self.frame.width() as i32, self.frame.height() as i32]);
        true
    }
}

/// The built-in cabinets have their own page keys. Light the original ARP
/// key in place. On the orrery, keep the shared rail's relief and legends
/// while tinting its charcoal caps to match the enamel around them.
pub fn mark_rail(frame: &mut Pixmap, panel: &Renderer, [x0, y0, x1, y1]: [i32; 4]) {
    let scale = panel.scale();
    let origin = panel.top_px();
    let look = panel.look();
    let w = frame.width() as i32;
    let h = frame.height() as i32;
    if let Some(instrument) = look.instrument() {
        let Some((x, y, width, height)) = instrument.rail_bounds(crate::presets::BarTarget::Arp)
        else {
            return;
        };
        let color = match instrument {
            Instrument::MarbleRun => [223, 59, 24, 255],
            Instrument::PneumaticWorks => [255, 194, 91, 255],
            Instrument::LigneClaire => [255, 121, 65, 255],
        };
        let left = x0.max(((x - width * 0.39) * scale).round() as i32).max(0);
        let right = x1.min(((x + width * 0.39) * scale).round() as i32).min(w);
        let base = ((y + height * 0.37) * scale).round() as i32 - origin;
        for row in (base - (7. * scale).ceil() as i32).max(y0).max(0)..base.min(y1).min(h) {
            for col in left..right {
                let i = ((row * w + col) * 4) as usize;
                frame.data_mut()[i..i + 4].copy_from_slice(&color);
            }
        }
    } else if look.id == crate::orrery::ID {
        let start = panel.strip_row().max(y0).max(0);
        let end = ((TOP * scale).round() as i32 - origin).min(y1).min(h);
        for row in start..end {
            for col in x0.max(0)..x1.min(w) {
                let i = ((row * w + col) * 4) as usize;
                let pixel = &mut frame.data_mut()[i..i + 4];
                if pixel[0].abs_diff(pixel[2]) <= 18 && pixel[0] < 160 {
                    let v = u16::from(pixel[1]);
                    pixel[0] = (v * 6 / 10) as u8;
                    pixel[1] = (v * 9 / 10) as u8;
                    pixel[2] = (v * 12 / 10).min(255) as u8;
                }
            }
        }
    }
}
