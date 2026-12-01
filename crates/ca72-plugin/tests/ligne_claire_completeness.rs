use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::controls::{CONTROLS, Kind};
use ca72_panel::interact::Target;
use ca72_panel::strip::{Amount, StripTarget};
use ca72_plugin::params::Ca72Params;
use nih_plug::prelude::Params;
use serde::Deserialize;

#[derive(Deserialize)]
struct Manifest {
    width: f64,
    height: f64,
    excluded: BTreeMap<String, String>,
    controls: Vec<Control>,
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
    hit: Option<[f64; 2]>,
}

fn panel_id(target: Target) -> &'static str {
    match target {
        Target::Control(i) | Target::Legend(i, _) => CONTROLS[i].param,
        Target::Power => "bypass",
        Target::Plate => "nameplate",
        Target::Grip => "resize_grip",
    }
}

fn strip_id(target: StripTarget) -> &'static str {
    match target {
        StripTarget::Poly => "poly",
        StripTarget::Fewer => "voices_down",
        StripTarget::More => "voices_up",
        StripTarget::Slider(Amount::Analog) => "analog",
        StripTarget::Slider(Amount::Spread) => "spread",
        StripTarget::Switch(Amount::Analog) => "analog_switch",
        StripTarget::Switch(Amount::Spread) => "spread_switch",
    }
}

#[test]
fn ligne_claire_completeness() {
    let manifest: Manifest =
        serde_json::from_str(include_str!("../../../design/manifest.json")).expect("read manifest");
    let param_map = Ca72Params::default().param_map();
    let param_count = param_map.len();
    let params: BTreeSet<_> = param_map.into_iter().map(|(id, _, _)| id).collect();
    assert_eq!(
        param_count,
        params.len(),
        "duplicate ids in Params::param_map()"
    );
    // These two hit maps and the renderer add the editor elements outside CONTROLS.
    let panel = [Target::Power, Target::Plate, Target::Grip];
    let strip = [
        StripTarget::Poly,
        StripTarget::Fewer,
        StripTarget::More,
        StripTarget::Slider(Amount::Analog),
        StripTarget::Switch(Amount::Analog),
        StripTarget::Slider(Amount::Spread),
        StripTarget::Switch(Amount::Spread),
    ];
    let fixtures = [
        "voices",
        "voice_capacity",
        "analog_readout",
        "spread_readout",
        "overload_lamp",
        "power_lamp",
        "phones_jack",
        "glide_jack",
        "decay_jack",
        "value_tip",
    ];
    let mut expected: BTreeSet<_> = panel
        .into_iter()
        .map(panel_id)
        .chain(strip.into_iter().map(strip_id))
        .chain(fixtures)
        .chain(CONTROLS.iter().map(|c| c.param))
        .collect();
    expected.extend(
        params
            .iter()
            .filter(|p| !manifest.excluded.contains_key(*p))
            .map(String::as_str),
    );
    assert_eq!(
        manifest
            .excluded
            .keys()
            .map(String::as_str)
            .collect::<Vec<_>>(),
        ["midi_bend_range"],
        "only the host-only bend range may be excluded"
    );
    for (id, reason) in &manifest.excluded {
        assert!(
            params.contains(id) && !reason.trim().is_empty(),
            "invalid exclusion {id}"
        );
    }
    let mut panel_ids = BTreeSet::new();
    for control in CONTROLS {
        assert!(
            params.contains(control.param),
            "no host parameter for {}",
            control.param
        );
        assert!(
            panel_ids.insert(control.param),
            "duplicate CONTROLS id {}",
            control.param
        );
    }
    let mut ids = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut bindings = BTreeSet::new();
    let mut duplicates = Vec::new();
    let mut unmapped = Vec::new();
    for c in &manifest.controls {
        if !ids.insert(c.id.as_str()) || !elements.insert(c.element.as_str()) {
            duplicates.push(c.id.as_str());
        }
        let needs_param = params.contains(&c.id);
        if needs_param && !bindings.insert(c.param.as_deref()) {
            duplicates.push(c.id.as_str());
        }
        let linked = match c.id.as_str() {
            "voices_down" | "voices_up" => Some("voices"),
            "analog_switch" => Some("analog"),
            "spread_switch" => Some("spread"),
            _ => None,
        };
        let kind_ok = CONTROLS
            .iter()
            .find(|original| original.param == c.id)
            .is_none_or(|original| match original.kind {
                Kind::Knob { .. } => c.kind == "knob",
                Kind::Selector(_) => c.kind == "selector" && c.states.len() == 6,
                Kind::Rocker { .. } => c.kind == "rocker" && c.states.len() == 2,
                Kind::Wheel { .. } => c.kind == "wheel",
            });
        if c.param.as_deref() != needs_param.then_some(c.id.as_str())
            || c.operates.as_deref() != linked
            || c.element != format!("control.{}", c.id)
            || c.surface.is_empty()
            || c.states.is_empty()
            || c.states.iter().any(String::is_empty)
            || c.states.iter().collect::<BTreeSet<_>>().len() != c.states.len()
            || !kind_ok
        {
            unmapped.push(c.id.as_str());
        }
    }
    let missing: Vec<_> = expected.difference(&ids).copied().collect();
    let extra: Vec<_> = ids.difference(&expected).copied().collect();
    assert!(
        missing.is_empty() && extra.is_empty() && duplicates.is_empty() && unmapped.is_empty(),
        "missing {missing:?}; extra {extra:?}; duplicate {duplicates:?}; unmapped {unmapped:?}"
    );
    for c in &manifest.controls {
        let [x, y] = c.pos;
        let [hw, hh] = c.hit.unwrap_or([0.0, 0.0]).map(|v| v / 2.0);
        assert!(
            x - hw >= 0.0 && x + hw <= manifest.width && y - hh >= 0.0 && y + hh <= manifest.height,
            "{} lies outside the face",
            c.id
        );
        if c.hit.is_some() {
            assert!(hw > 0.0 && hh > 0.0, "{} has an empty hit area", c.id);
            for other in &manifest.controls {
                if let Some([ow, oh]) = other.hit
                    && c.id < other.id
                {
                    assert!(
                        (x - other.pos[0]).abs() >= hw + ow / 2.0
                            || (y - other.pos[1]).abs() >= hh + oh / 2.0,
                        "{} and {} overlap",
                        c.id,
                        other.id
                    );
                }
            }
        }
    }
    println!(
        "{} host parameters, {} visible parameter bindings, {} CONTROLS entries, {} non-parameter elements, 0 missing, 0 duplicate, 0 unmapped",
        params.len(),
        bindings.len(),
        CONTROLS.len(),
        ids.len() - bindings.len()
    );
}
