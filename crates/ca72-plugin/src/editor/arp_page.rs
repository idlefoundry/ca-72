//! Editor gestures for the two contour lanes and the step strip.
use super::*;
use arp_contour::{Point, PointEdit, Records, Repeats, StepKind, View, edit_points};
use arp_ui::{Lane, Lane::*};

#[derive(Clone, Copy)]
pub(super) enum ContourDrag {
    Point(Lane, i64),
    Rank,
}

pub(super) fn update_arp_scene(
    p: &Ca72Params,
    values: &[f64; CONTROLS.len()],
    scene: &mut ArpScene,
) {
    scene.on = p.arp_on.value();
    scene.latch = p.arp_latch.value();
    scene.direction = p.arp_direction.value().to_index();
    scene.knobs =
        arp_ui::KNOB_PARAMS.map(|id| ca72_panel::controls::index(id).map_or(0., |i| values[i]));
    scene.readouts = [
        (
            crate::arp::RATES[p.arp_rate.value().to_index()]
                .0
                .to_owned(),
            true,
        ),
        (p.arp_octaves.value().to_string(), true),
        (format!("{:.0}", p.arp_gate.value()), true),
        (format!("{:.0}", p.arp_swing.value()), true),
    ];
    let position = if scene.on {
        p.arp_position.load(Ordering::Relaxed)
    } else {
        0
    };
    scene.active = ((position & 255) as usize).checked_sub(1);
    let ranks = (position >> 8) as usize;
    let revision = p.arp_contours.revision();
    let pattern = p.arp().pattern();
    if scene.revision == revision && scene.pattern == pattern && scene.ranks == ranks {
        return;
    }
    if scene.revision != revision {
        scene.records = p.arp_contours.records();
        scene.revision = revision;
    }
    scene.ranks = ranks;
    scene.pattern = pattern;
    // With no chord, preview a triad across the selected octaves.
    let pool = crate::arp::rank_pool(if ranks == 0 {
        3 * pattern.octaves
    } else {
        ranks
    });
    let v = View::new(&pattern, &scene.records, &pool);
    scene.levels.clear();
    scene.levels.extend((0..v.total()).map(|i| {
        if v.n <= 1 {
            0.5
        } else {
            f64::from(v.rank_for(i as i64)) / (v.n - 1) as f64
        }
    }));
}

impl Editing {
    pub(super) fn set_shape(&mut self, to: ArpDirection) {
        let q = &self.params.arp_direction;
        if q.value() != ArpDirection::Drawn {
            self.last_pattern = q.value();
        }
        if q.unmodulated_plain_value() != to {
            let s = self.setter();
            s.begin_set_parameter(q);
            s.set_parameter(q, to);
            s.end_set_parameter(q);
        }
    }

    pub(super) fn contour_press(&mut self, t: ArpTarget) {
        use ArpTarget::*;
        let p = &self.params;
        let toggle = |q: &BoolParam| self.set_switch(q, !q.value());
        match t {
            Invert(Pitch) => toggle(&p.arp_pitch_invert),
            Reverse(Pitch) => toggle(&p.arp_pitch_reverse),
            Invert(Velocity) => toggle(&p.arp_velocity_invert),
            Reverse(Velocity) => toggle(&p.arp_velocity_reverse),
            Auto => toggle(&p.arp_auto_steps),
            Wait(wait) => self.set_switch(&p.arp_rests_ties, wait),
            Steps(by) => {
                let n = (self.arp_scene.total() as i32 + i32::from(by)).clamp(1, 64);
                let q = &p.arp_steps;
                let s = self.setter();
                s.begin_set_parameter(q);
                s.set_parameter(q, n);
                s.end_set_parameter(q);
                self.set_switch(&p.arp_auto_steps, false);
            }
            Draw => self.set_shape(ArpDirection::Drawn),
            Pattern if p.arp_direction.value() == ArpDirection::Drawn => {
                self.set_shape(self.last_pattern)
            }
            Preset(i) => {
                let mut r = p.arp_contours.records();
                if r.set_pitch_preset(arp_contour::PRESETS[i].0).is_ok() {
                    p.arp_contours.store(&r);
                    self.set_shape(ArpDirection::Drawn);
                }
            }
            Strip => {
                let x = self.in_drawing(self.pointer).0;
                let mut r = p.arp_contours.records();
                let k = &mut r.step_states[self
                    .arp_scene
                    .source_step(arp_ui::step_at(x, self.arp_scene.total()))];
                *k = match k {
                    StepKind::Note => StepKind::Rest,
                    StepKind::Rest => StepKind::Tie,
                    StepKind::Tie => StepKind::Note,
                };
                p.arp_contours.store(&r);
            }
            Reset | Retrigger => {
                let mut s = p.arp().pattern();
                // Repeat detection depends on rank equality, independent of key names.
                let n = if self.arp_scene.ranks == 0 {
                    3 * s.octaves
                } else {
                    self.arp_scene.ranks
                };
                let (keys, len, octaves) = crate::arp::rank_keys(n);
                s.octaves = octaves;
                let action = if t == Reset {
                    Repeats::AllNotes
                } else {
                    Repeats::Retrigger
                };
                if let Ok((r, _)) =
                    arp_contour::apply_repeats(&s, &p.arp_contours.records(), &keys[..len], action)
                {
                    p.arp_contours.store(&r);
                }
            }
            Graph(lane) => self.edit_graph(lane, false),
            _ => {}
        }
    }

    fn graph_xy(&self, lane: Lane) -> (f64, f64) {
        let (x, y) = self.in_drawing(self.pointer);
        lane.source(&self.arp_scene.pattern, x, y)
    }

    fn rank_edit(&self, clear: bool) {
        let (x, _) = self.in_drawing(self.pointer);
        let (_, y) = self.graph_xy(Pitch);
        let s = &self.arp_scene;
        let i = s.source_step(arp_ui::step_at(x, s.total()));
        let mut r = self.params.arp_contours.records();
        r.pitch_edits[i] = (!clear).then_some(y);
        self.params.arp_contours.store(&r);
    }

    pub(super) fn edit_graph(&mut self, lane: Lane, remove: bool) {
        if lane == Pitch && self.arp_scene.direction != arp_ui::DRAWN {
            self.rank_edit(remove);
            self.contour_drag = (!remove).then_some(ContourDrag::Rank);
            return;
        }
        let (x, y) = self.graph_xy(lane);
        let mut r = self.params.arp_contours.records();
        let (points, min) = points(&mut r, lane);
        if points.is_empty() {
            points.extend([
                Point {
                    id: 1,
                    x: 0.,
                    y: 1.,
                },
                Point {
                    id: 2,
                    x: 1.,
                    y: 1.,
                },
            ]);
        }
        let distance = |p: &Point| ((p.x - x) * arp_ui::GRAPH_W).hypot((p.y - y) * lane.bounds().1);
        let near = points
            .iter()
            .min_by(|a, b| distance(a).total_cmp(&distance(b)))
            .filter(|p| distance(p) <= 18. || (p.x - x).abs() < 0.003)
            .map(|p| p.id);
        let edit = match (near, remove) {
            (Some(id), true) => PointEdit::Remove { id },
            (Some(id), false) => PointEdit::Move {
                id,
                x: None,
                y: Some(y),
            },
            (None, true) => return,
            (None, false) => PointEdit::Add { x, y },
        };
        if let Ok(added) = edit_points(points, edit, min) {
            if lane == Pitch {
                r.pitch_edited = true;
            }
            self.params.arp_contours.store(&r);
            if !remove {
                self.contour_drag = added.or(near).map(|id| ContourDrag::Point(lane, id));
            }
        }
    }

    pub(super) fn move_contour(&self, drag: ContourDrag) {
        let ContourDrag::Point(lane, id) = drag else {
            self.rank_edit(false);
            return;
        };
        let (x, y) = self.graph_xy(lane);
        let mut r = self.params.arp_contours.records();
        let (points, min) = points(&mut r, lane);
        if edit_points(
            points,
            PointEdit::Move {
                id,
                x: Some(x),
                y: Some(y),
            },
            min,
        )
        .is_ok()
        {
            self.params.arp_contours.store(&r);
        }
    }
}

fn points(r: &mut Records, l: Lane) -> (&mut Vec<Point>, f64) {
    match l {
        Pitch => (&mut r.pitch_points, arp_contour::PITCH_MIN_Y),
        Velocity => (&mut r.velocity_points, arp_contour::VELOCITY_MIN_Y),
    }
}
