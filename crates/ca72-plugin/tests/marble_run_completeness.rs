//! Stage 1 manifest contract for the Marble Run concept.
use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::art::{self, Layout, PLATE_X, PLATE_Y, POWER};
use ca72_panel::fonts::Fonts;
use ca72_panel::interact::{self, Target};
use ca72_panel::strip::{self, Amount, StripTarget};
use ca72_panel::{CONTROLS, Kind};
use ca72_plugin::params::Ca72Params;
use nih_plug::prelude::Params;
use serde::Deserialize;

#[derive(Deserialize)]
struct Manifest {
    size: [f64; 2],
    #[serde(default)]
    exclusions: BTreeMap<String, String>,
    #[serde(default)]
    control: Vec<Control>,
}

#[derive(Deserialize)]
struct Control {
    id: String,
    param: Option<String>,
    operates: Option<String>,
    surface: String,
    element: String,
    kind: String,
    states: Vec<String>,
    pos: [f64; 2],
    hit: [f64; 2],
    #[serde(default)]
    legend_hits: Vec<[f64; 4]>,
}

struct Expected<'a> {
    param: Option<&'a str>,
    operates: Option<&'a str>,
    kind: &'a str,
    surface: &'a str,
    states: &'a [&'a str],
    min_hit: [f64; 2],
}

fn panel_kind(kind: Kind) -> (&'static str, &'static [&'static str], [f64; 2]) {
    match kind {
        Kind::Knob { big, .. } => {
            let size = if big { art::BIG } else { art::STD };
            ("knob", &["continuous"], [2.0 * (size.skirt + 8.0); 2])
        }
        Kind::Selector(_) => ("selector", &["0", "1", "2", "3", "4", "5"], [120.0; 2]),
        Kind::Rocker { w, h, .. } => ("rocker", &["off", "on"], [w + 8.0, h + 8.0]),
        Kind::Wheel { detent, .. } => {
            let states: &[_] = if detent {
                &["continuous", "centre_detent", "midi_bend"]
            } else {
                &["continuous", "midi_modulation"]
            };
            (
                "wheel",
                states,
                [72.0 * art::WHEEL_SCALE, 158.0 * art::WHEEL_SCALE],
            )
        }
    }
}

fn editor_targets(layout: &Layout) -> BTreeMap<&'static str, Expected<'static>> {
    let mut targets = BTreeMap::new();
    let mut add = |id, param, operates, kind, surface, states, min_hit| {
        assert!(
            targets
                .insert(
                    id,
                    Expected {
                        param,
                        operates,
                        kind,
                        surface,
                        states,
                        min_hit
                    }
                )
                .is_none(),
            "duplicate source control {id}"
        );
    };

    for (i, control) in CONTROLS.iter().enumerate() {
        let (x, y) = control.centre();
        let (kind, states, min_hit) = panel_kind(control.kind);
        let surface = match control.place {
            ca72_panel::controls::Place::Panel => "face",
            ca72_panel::controls::Place::Column => "performance",
        };
        assert_eq!(interact::hit(layout, x, y), Some(Target::Control(i)));
        add(
            control.param,
            Some(control.param),
            None,
            kind,
            surface,
            states,
            min_hit,
        );
    }

    // Witnesses for the hits outside CONTROLS, from interact::hit and strip::hit.
    let [x0, y0, x1, y1] = art::POWER_BOUNDS;
    let [gx0, gy0, gx1, gy1] = art::GRIP;
    let face_hits = [
        (art::COL + POWER.0, art::TOP + POWER.1, Target::Power),
        (PLATE_X + 10.0, PLATE_Y + 10.0, Target::Plate),
        (art::W - 5.0, art::H - 5.0, Target::Grip),
    ];
    for (x, y, target) in face_hits {
        assert_eq!(interact::hit(layout, x, y), Some(target));
        match target {
            Target::Power => add(
                "power",
                Some("bypass"),
                None,
                "rocker",
                "face",
                &["off", "on"],
                [x1 - x0, y1 - y0],
            ),
            Target::Plate => add(
                "nameplate",
                None,
                None,
                "plate",
                "face",
                &["ca72", "turning", "model_deez"],
                [layout.plate_w, art::PLATE_H],
            ),
            Target::Grip => add(
                "resize",
                None,
                None,
                "grip",
                "face",
                &["idle", "resizing"],
                [gx1 - gx0, gy1 - gy0],
            ),
            Target::Control(_) | Target::Legend(_, _) => unreachable!("handled by CONTROLS"),
        }
    }

    let strip_hits = [
        (480.0, StripTarget::Poly),
        (880.0, StripTarget::Fewer),
        (1000.0, StripTarget::More),
        (2000.0, StripTarget::Slider(Amount::Analog)),
        (2430.0, StripTarget::Switch(Amount::Analog)),
        (2900.0, StripTarget::Slider(Amount::Spread)),
        (3330.0, StripTarget::Switch(Amount::Spread)),
    ];
    let toggle_states: &[_] = &["zero", "restored"];
    let button_states: &[_] = &["released", "pressed"];
    for (x, target) in strip_hits {
        assert_eq!(strip::hit(x, strip::STRIP_H / 2.0), Some(target));
        match target {
            StripTarget::Poly => add(
                "poly",
                Some("poly"),
                None,
                "rocker",
                "strip",
                &["off", "on"],
                [92.0, 56.0],
            ),
            StripTarget::Fewer => add(
                "voices_down",
                None,
                Some("voices"),
                "button",
                "strip",
                button_states,
                [46.0, 56.0],
            ),
            StripTarget::More => add(
                "voices_up",
                None,
                Some("voices"),
                "button",
                "strip",
                button_states,
                [46.0, 56.0],
            ),
            StripTarget::Slider(Amount::Analog) => add(
                "analog",
                Some("analog"),
                None,
                "slider",
                "strip",
                &["continuous"],
                [434.0, 50.0],
            ),
            StripTarget::Slider(Amount::Spread) => add(
                "spread",
                Some("spread"),
                None,
                "slider",
                "strip",
                &["continuous"],
                [434.0, 50.0],
            ),
            StripTarget::Switch(Amount::Analog) => add(
                "analog_restore",
                None,
                Some("analog"),
                "rocker",
                "strip",
                toggle_states,
                [92.0, 56.0],
            ),
            StripTarget::Switch(Amount::Spread) => add(
                "spread_restore",
                None,
                Some("spread"),
                "rocker",
                "strip",
                toggle_states,
                [92.0, 56.0],
            ),
        }
    }

    // Draw-only targets in render::layers and strip::body, with no pointer hit.
    add(
        "power_lamp",
        None,
        None,
        "lamp",
        "face",
        &["dark", "lit"],
        [0.0; 2],
    );
    add(
        "overload_lamp",
        None,
        None,
        "lamp",
        "face",
        &["dark", "proportional"],
        [0.0; 2],
    );
    add(
        "voices",
        Some("voices"),
        None,
        "display",
        "strip",
        &["2", "3", "4", "5", "6", "7", "8", "9", "10", "warning"],
        [0.0; 2],
    );
    add(
        "capacity",
        None,
        None,
        "display",
        "strip",
        &["unknown", "fits", "dropout"],
        [0.0; 2],
    );
    add(
        "tooltip",
        None,
        None,
        "overlay",
        "overlay",
        &["hidden", "control_value"],
        [0.0; 2],
    );
    targets
}

#[test]
fn marble_run_completeness() {
    let manifest: Manifest = toml::from_str(include_str!("../../../design/controls.toml"))
        .expect("parse design/controls.toml");
    let layout = Layout::measure(&Fonts::new());
    let expected = editor_targets(&layout);
    let params = Ca72Params::default().param_map();
    let param_ids: BTreeSet<_> = params.iter().map(|(id, _, _)| id.as_str()).collect();
    assert_eq!(
        params.len(),
        param_ids.len(),
        "duplicate host parameter IDs"
    );

    let exclusions = BTreeMap::from([(
        "midi_bend_range",
        "Host parameter without an editor hit or display at the pinned base revision.",
    )]);
    let mut missing = BTreeSet::new();
    let mut duplicate = BTreeSet::new();
    let mut unmapped = BTreeSet::new();
    let mut ids = BTreeSet::new();
    let mut mapped_params = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut hits = Vec::new();

    // The editor and source art may use different units. Compare at equal window width.
    let scale = manifest.size[0] / art::W;
    for control in &manifest.control {
        let id = control.id.as_str();
        if !ids.insert(id) {
            duplicate.insert(format!("control {id}"));
        }
        if control.element.is_empty() {
            unmapped.insert(format!("element for {id}"));
        } else if !elements.insert(control.element.as_str()) {
            duplicate.insert(format!("element {}", control.element));
        }
        if let Some(param) = control.param.as_deref() {
            if !mapped_params.insert(param) {
                duplicate.insert(format!("parameter {param}"));
            }
            if !param_ids.contains(param) || exclusions.contains_key(param) {
                unmapped.insert(format!("parameter {param} from {id}"));
            }
        }

        let Some(source) = expected.get(id) else {
            unmapped.insert(format!("extra control {id}"));
            continue;
        };
        if control.param.as_deref() != source.param
            || control.operates.as_deref() != source.operates
            || control.kind != source.kind
            || control.surface != source.surface
            || control.states != source.states
        {
            unmapped.insert(format!("incorrect role, mapping or states for {id}"));
        }
        if control
            .hit
            .iter()
            .zip(source.min_hit)
            .any(|(actual, min)| *actual < min * scale)
            || control
                .hit
                .iter()
                .any(|size| *size < 0.0 || !size.is_finite())
            || (source.min_hit == [0.0; 2] && control.hit != [0.0; 2])
        {
            unmapped.insert(format!("invalid hit size for {id}"));
        }
        if control.legend_hits.len()
            != if control.kind == "selector" {
                art::SIX.len()
            } else {
                0
            }
        {
            unmapped.insert(format!("selector legend hits for {id}"));
        }
        let circular = matches!(control.kind.as_str(), "knob" | "selector");
        if control.hit != [0.0; 2] {
            hits.push((id.to_owned(), control.pos, control.hit, circular));
        }
        for (i, &[x, y, w, h]) in control.legend_hits.iter().enumerate() {
            if w < 36.0 * scale || h < 28.0 * scale {
                unmapped.insert(format!("small legend {i} for {id}"));
            }
            hits.push((format!("{id} legend {i}"), [x, y], [w, h], false));
        }
    }

    for &id in expected.keys() {
        if !ids.contains(id) {
            missing.insert(format!("control {id}"));
        }
    }
    for &id in &param_ids {
        if !mapped_params.contains(id) && !exclusions.contains_key(id) {
            missing.insert(format!("parameter {id}"));
        }
    }
    for (id, reason) in exclusions {
        if !param_ids.contains(id) || manifest.exclusions.get(id).is_none_or(|r| r != reason) {
            unmapped.insert(format!("invalid exclusion for {id}"));
        }
    }
    for id in manifest.exclusions.keys() {
        if id != "midi_bend_range" {
            unmapped.insert(format!("extra exclusion {id}"));
        }
    }

    for (i, (id, pos, size, circle)) in hits.iter().enumerate() {
        if (0..2).any(|axis| {
            let r = size[axis] / 2.0;
            !pos[axis].is_finite() || pos[axis] - r < 0.0 || pos[axis] + r > manifest.size[axis]
        }) {
            unmapped.insert(format!("out-of-bounds hit {id}"));
        }
        for (other, other_pos, other_size, other_circle) in &hits[..i] {
            let dx = (pos[0] - other_pos[0]).abs();
            let dy = (pos[1] - other_pos[1]).abs();
            let [a, b] = size.map(|v| v / 2.0);
            let [c, d] = other_size.map(|v| v / 2.0);
            let overlaps = match (*circle, *other_circle) {
                (true, true) => dx.hypot(dy) < a + c,
                (true, false) => (dx - c).max(0.0).hypot((dy - d).max(0.0)) < a,
                (false, true) => (dx - a).max(0.0).hypot((dy - b).max(0.0)) < c,
                (false, false) => dx < a + c && dy < b + d,
            };
            if overlaps {
                unmapped.insert(format!("overlapping hits {id} and {other}"));
            }
        }
    }

    println!(
        "{} host parameters ({} mapped, {} excluded), {} panel controls, {} non-parameter entries, {} hit areas. {} missing, {} duplicate, {} unmapped",
        param_ids.len(),
        mapped_params.len(),
        manifest.exclusions.len(),
        CONTROLS.len(),
        manifest
            .control
            .iter()
            .filter(|c| c.param.is_none())
            .count(),
        hits.len(),
        missing.len(),
        duplicate.len(),
        unmapped.len()
    );
    assert!(
        missing.is_empty() && duplicate.is_empty() && unmapped.is_empty(),
        "missing: {missing:?}\nduplicate: {duplicate:?}\nunmapped: {unmapped:?}"
    );
}
