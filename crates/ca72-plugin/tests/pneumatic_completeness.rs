//! Stage 1 inventory checked against the editor at the concept's base revision.
use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::art::{self, Layout};
use ca72_panel::controls::{CONTROLS, Kind, Place};
use ca72_panel::fonts::Fonts;
use ca72_panel::interact::{self, Target};
use ca72_panel::strip::{self, Amount, StripTarget};
use ca72_plugin::params::Ca72Params;
use nih_plug::prelude::Params;
use serde::{Deserialize, Serialize};

type Rect = [f64; 4];

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Control {
    id: String,
    label: String,
    kind: String,
    param: Option<String>,
    surface: String,
    element: String,
    states: Vec<String>,
    pos: [f64; 2],
    hit: Rect,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    detents: Vec<[f64; 2]>,
}

#[derive(Default, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
struct Manifest {
    controls: Vec<Control>,
    excluded: BTreeMap<String, String>,
}

fn translated([l, t, r, b]: Rect, [x, y]: [f64; 2]) -> Rect {
    [l + x, t + y, r + x, b + y]
}

fn outset(x: f64, y: f64) -> Rect {
    [-x, -y, x, y]
}

fn extent([l, t, r, b]: Rect) -> [f64; 2] {
    [r - l, b - t]
}

impl Manifest {
    #[allow(clippy::too_many_arguments)]
    fn add(
        &mut self,
        id: &str,
        label: &str,
        kind: &str,
        surface: &str,
        pos: [f64; 2],
        offsets: Rect,
        states: &[&str],
    ) -> &mut Control {
        self.controls.push(Control {
            id: id.into(),
            label: label.into(),
            kind: kind.into(),
            param: None,
            surface: surface.into(),
            element: format!("{surface}.{id}"),
            states: states.iter().map(|s| (*s).into()).collect(),
            pos,
            hit: translated(offsets, pos),
            detents: Vec::new(),
        });
        self.controls.last_mut().expect("the control just pushed")
    }
}

#[allow(unsafe_code)]
fn inventory() -> Manifest {
    let params = Ca72Params::default();
    let mut host: BTreeMap<_, _> = params
        .param_map()
        .into_iter()
        .map(|(id, ptr, _)| {
            // SAFETY: all pointers belong to params, which is kept alive throughout this walk.
            let states = unsafe {
                match ptr.step_count() {
                    Some(n) if n > 0 => (0..=n)
                        .map(|i| ptr.normalized_value_to_string(i as f32 / n as f32, false))
                        .collect::<Vec<_>>(),
                    _ => ["minimum", "interpolated", "maximum"]
                        .map(String::from)
                        .to_vec(),
                }
            };
            (id, states)
        })
        .collect();
    let mut out = Manifest::default();
    assert!(host.remove("midi_bend_range").is_some());
    out.excluded.insert(
        "midi_bend_range".into(),
        "The host exposes MIDI bend range. The editor has no hit target or readout for it.".into(),
    );
    let layout = Layout::measure(&Fonts::new());
    for (index, control) in CONTROLS.iter().enumerate() {
        let (x, y) = control.centre();
        assert_eq!(interact::hit(&layout, x, y), Some(Target::Control(index)));
        let (kind, bounds) = match control.kind {
            Kind::Knob { big, .. } => {
                let r = if big { art::BIG.skirt } else { art::STD.skirt } + 8.0;
                (if big { "large_knob" } else { "knob" }, outset(r, r))
            }
            Kind::Selector(_) => ("selector", outset(60.0, 60.0)),
            Kind::Rocker { w, h, .. } => {
                let kind = if w < h { "vertical_switch" } else { "switch" };
                (kind, outset(w / 2.0 + 4.0, h / 2.0 + 4.0))
            }
            Kind::Wheel { .. } => (
                "wheel",
                outset(36.0 * art::WHEEL_SCALE, 79.0 * art::WHEEL_SCALE),
            ),
        };
        let surface = if control.place == Place::Panel {
            "upper"
        } else {
            "wheels"
        };
        let entry = out.add(
            control.param,
            control.label,
            kind,
            surface,
            [x, y],
            bounds,
            &[],
        );
        entry.param = Some(control.param.into());
        entry.states = host.remove(control.param).expect(control.param);
        match control.kind {
            Kind::Selector(set) => {
                entry.detents = (0..art::SIX.len())
                    .map(|i| {
                        let (dx, dy) = layout.legend_at(set, i);
                        assert_eq!(
                            interact::hit(&layout, x + dx, y + dy),
                            Some(Target::Legend(index, i))
                        );
                        [dx, dy]
                    })
                    .collect();
            }
            Kind::Wheel { detent, .. } => {
                entry.states.push("MIDI driven".into());
                if detent {
                    entry.states.push("centre detent".into());
                }
            }
            _ => {}
        }
    }

    let power = [art::COL + art::POWER.0, art::TOP + art::POWER.1];
    assert_eq!(
        interact::hit(&layout, power[0], power[1]),
        Some(Target::Power)
    );
    let entry = out.add(
        "power",
        "Power",
        "vertical_switch",
        "power",
        power,
        art::POWER_BOUNDS,
        &["off", "on"],
    );
    entry.param = Some("bypass".into());
    assert!(host.remove("bypass").is_some());
    let lamp = art::lamp(false);
    let overload = art::overload(0.0);
    out.add(
        "power_lamp",
        "Power lamp",
        "lamp",
        "power",
        [lamp.origin.0, lamp.origin.1],
        lamp.bounds,
        &["dark", "lit"],
    );
    out.add(
        "overload",
        "Overload",
        "gauge",
        "upper",
        [overload.origin.0, overload.origin.1],
        outset(55.0, 55.0),
        &["dark", "rising", "peak"],
    );

    for (id, label, surface, pos, r) in [
        (
            "phones",
            "Phones",
            "upper",
            [art::COL + 2855.0, art::TOP + 581.0],
            34.0,
        ),
        (
            "glide_jack",
            "Glide jack",
            "wheels",
            [art::LH_X + 46.0, art::TOP + 150.0],
            22.0,
        ),
        (
            "decay_jack",
            "Decay jack",
            "wheels",
            [art::LH_X + 46.0, art::TOP + 230.0],
            22.0,
        ),
    ] {
        assert_eq!(interact::hit(&layout, pos[0], pos[1]), None, "{id}");
        out.add(
            id,
            label,
            "socket",
            surface,
            pos,
            outset(r, r),
            &["passive"],
        );
    }

    let (px, py) = (
        art::PLATE_X + layout.plate_w / 2.0,
        art::PLATE_Y + art::PLATE_H / 2.0,
    );
    assert_eq!(interact::hit(&layout, px, py), Some(Target::Plate));
    out.add(
        "nameplate",
        "CA-72",
        "plate",
        "header",
        [px, py],
        outset(layout.plate_w / 2.0, art::PLATE_H / 2.0),
        &[art::PLATE_NAMES[0], "turning", art::PLATE_NAMES[1]],
    );
    let [l, t, r, b] = art::GRIP;
    let grip = [(l + r) / 2.0, (t + b) / 2.0];
    assert_eq!(interact::hit(&layout, grip[0], grip[1]), Some(Target::Grip));
    out.add(
        "resize",
        "Resize",
        "grip",
        "strip",
        grip,
        outset((r - l) / 2.0, (b - t) / 2.0),
        &["rest", "hover", "drag"],
    );
    out.add(
        "tooltip",
        "Control value",
        "tooltip",
        "tooltip",
        [0.0, 0.0],
        outset(152.0, 32.0),
        &["hidden", "hover", "drag", "scroll"],
    );

    // The stock strip has no public bounds catalogue. Probe the source hits at the
    // centre and just inside/outside each edge, then retain the same footprint.
    let strip_y = strip::STRIP_H / 2.0;
    for (id, label, kind, target, x, rx, ry, param, states) in [
        (
            "poly",
            "Poly",
            "switch",
            StripTarget::Poly,
            516.,
            46.,
            28.,
            Some("poly"),
            &[][..],
        ),
        (
            "voices_fewer",
            "−",
            "button",
            StripTarget::Fewer,
            893.,
            23.,
            28.,
            None,
            &["decrement voices", "at limit"][..],
        ),
        (
            "voices_more",
            "+",
            "button",
            StripTarget::More,
            1009.,
            23.,
            28.,
            None,
            &["increment voices", "at limit"][..],
        ),
        (
            "analog",
            "Analog",
            "slider",
            StripTarget::Slider(Amount::Analog),
            2080.,
            217.,
            25.,
            Some("analog"),
            &[][..],
        ),
        (
            "spread",
            "Spread",
            "slider",
            StripTarget::Slider(Amount::Spread),
            2980.,
            217.,
            25.,
            Some("spread"),
            &[][..],
        ),
        (
            "analog_switch",
            "Analog on/off",
            "switch",
            StripTarget::Switch(Amount::Analog),
            2466.,
            46.,
            28.,
            None,
            &["zero analog", "restore analog"][..],
        ),
        (
            "spread_switch",
            "Spread on/off",
            "switch",
            StripTarget::Switch(Amount::Spread),
            3366.,
            46.,
            28.,
            None,
            &["zero spread", "restore spread"][..],
        ),
    ] {
        for (dx, dy) in [
            (0., 0.),
            (rx - 0.01, 0.),
            (-rx + 0.01, 0.),
            (0., ry - 0.01),
            (0., -ry + 0.01),
        ] {
            assert_eq!(strip::hit(x + dx, strip_y + dy), Some(target), "{id}");
        }
        for (dx, dy) in [
            (rx + 0.01, 0.),
            (-rx - 0.01, 0.),
            (0., ry + 0.01),
            (0., -ry - 0.01),
        ] {
            assert_ne!(strip::hit(x + dx, strip_y + dy), Some(target), "{id}");
        }
        let entry = out.add(
            id,
            label,
            kind,
            "strip",
            [x, art::H + strip_y],
            outset(rx, ry),
            states,
        );
        if let Some(param) = param {
            entry.param = Some(param.into());
            entry.states = host.remove(param).expect(param);
        }
    }
    let count = out.add(
        "voices",
        "Voices",
        "display",
        "strip",
        [951.0, art::H + strip_y],
        outset(32.0, 24.0),
        &["mono dim", "poly", "over budget"],
    );
    count.param = Some("voices".into());
    count.states.extend(host.remove("voices").expect("voices"));
    for (id, label, x) in [
        ("analog_value", "Analog value", 2350.0),
        ("spread_value", "Spread value", 3250.0),
    ] {
        out.add(
            id,
            label,
            "display",
            "strip",
            [x, art::H + strip_y],
            outset(48.0, 24.0),
            &["0 %", "live percentage"],
        );
    }
    out.add(
        "realtime_hint",
        "Real-time capacity",
        "display",
        "strip",
        [1372.0, art::H + strip_y],
        outset(310.0, 24.0),
        &["unknown", "fits", "expect dropouts"],
    );
    assert!(host.is_empty(), "unassigned host parameters: {host:?}");
    out
}

fn geometry(i: &Control) -> impl Iterator<Item = Rect> + '_ {
    std::iter::once(i.hit).chain(
        i.detents
            .iter()
            .map(|[x, y]| translated(outset(18.0, 14.0), [i.pos[0] + x, i.pos[1] + y])),
    )
}

fn overlaps(a: Rect, b: Rect) -> bool {
    a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1]
}

#[test]
fn pneumatic_manifest_covers_the_live_editor() {
    let expected = inventory();
    if std::env::var_os("CA72_CONCEPT_DUMP").is_some() {
        println!(
            "BEGIN INVENTORY\n{}END INVENTORY",
            toml::to_string(&expected).expect("serialize source inventory")
        );
        return;
    }
    let checked_in = concat!(env!("CARGO_MANIFEST_DIR"), "/../../design/controls.toml");
    let path = std::env::var("CA72_CONCEPT_MANIFEST").unwrap_or_else(|_| checked_in.into());
    let contents = std::fs::read_to_string(&path).unwrap_or_else(|error| panic!("{path}: {error}"));
    let actual: Manifest =
        toml::from_str(&contents).unwrap_or_else(|error| panic!("{path}: {error}"));
    let source: BTreeMap<_, _> = expected
        .controls
        .iter()
        .map(|c| (c.id.as_str(), c))
        .collect();
    assert_eq!(
        source.len(),
        expected.controls.len(),
        "duplicated source IDs"
    );
    let mut ids = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut params = BTreeSet::new();
    let mut duplicates = Vec::new();
    let mut unmapped = Vec::new();
    for (index, c) in actual.controls.iter().enumerate() {
        if !ids.insert(c.id.as_str())
            || !elements.insert(c.element.as_str())
            || c.param.as_ref().is_some_and(|p| !params.insert(p.as_str()))
        {
            duplicates.push(c.id.as_str());
        }
        let [x, y] = c.pos;
        let [l, t, r, b] = c.hit;
        let valid_geometry = l < x
            && x < r
            && t < y
            && y < b
            && geometry(c).all(|[l, t, r, b]| l >= 0.0 && t >= 0.0 && r <= art::W && b <= 1200.0);
        let same_binding = source.get(c.id.as_str()).is_some_and(|s| {
            c.param == s.param
                && c.kind == s.kind
                && c.surface == s.surface
                && c.states == s.states
                && c.detents == s.detents
                && c.element == s.element
                && extent(c.hit)
                    .into_iter()
                    .zip(extent(s.hit))
                    .all(|(a, b)| a + 1e-8 >= b)
        });
        if !same_binding || !valid_geometry || c.label.trim().is_empty() {
            unmapped.push(c.id.as_str());
        }
        if c.kind != "tooltip" {
            for neighbor in &actual.controls[..index] {
                if neighbor.kind != "tooltip"
                    && geometry(c).any(|a| geometry(neighbor).any(|b| overlaps(a, b)))
                {
                    unmapped.push(c.id.as_str());
                    eprintln!("overlap: {} and {}", c.id, neighbor.id);
                }
            }
        }
    }
    let missing: Vec<_> = source.keys().filter(|id| !ids.contains(**id)).collect();
    println!(
        "{} panel controls, {} visible parameters, {} non-parameter controls, {} excluded, {} missing, {} duplicate, {} unmapped",
        CONTROLS.len(),
        params.len(),
        actual.controls.iter().filter(|c| c.param.is_none()).count(),
        actual.excluded.len(),
        missing.len(),
        duplicates.len(),
        unmapped.len()
    );
    assert!(
        missing.is_empty()
            && duplicates.is_empty()
            && unmapped.is_empty()
            && actual.excluded == expected.excluded,
        "missing: {missing:?}; duplicates: {duplicates:?}; unmapped: {unmapped:?}; exclusions: {:?}",
        actual.excluded
    );
}
