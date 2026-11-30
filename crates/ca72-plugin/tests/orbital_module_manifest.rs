//! Check the concept's parameter mapping against the live plug-in. The scene and native
//! interaction checks belong to the preview exporter and harness.
use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::CONTROLS;
use ca72_plugin::params::Ca72Params;
use nih_plug::prelude::Params;
use serde::Deserialize;

#[derive(Deserialize)]
struct Manifest {
    excluded: BTreeMap<String, String>,
    controls: Vec<Placement>,
}

#[derive(Deserialize)]
struct Placement {
    id: String,
    param: Vec<String>,
    surface: String,
    element: String,
    states: Vec<String>,
}

#[test]
fn orbital_module_maps_live_parameters_and_panel_controls() {
    let input = std::env::var_os("CA72_ORBITAL_MANIFEST")
        .map(std::fs::read_to_string)
        .transpose()
        .expect("read the manifest override");
    let manifest: Manifest = toml::from_str(
        input
            .as_deref()
            .unwrap_or(include_str!("../../../design/controls.toml")),
    )
    .expect("read Orbital Module control manifest");

    let mut ids = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut parameters = BTreeSet::new();
    let mut unmapped = Vec::new();
    let mut duplicates = Vec::new();
    for c in &manifest.controls {
        if c.id.is_empty()
            || c.surface.is_empty()
            || c.element.is_empty()
            || c.states.is_empty()
            || c.states.iter().any(|state| state.is_empty())
        {
            unmapped.push(c.id.as_str());
        }
        if !ids.insert(c.id.as_str()) {
            duplicates.push(format!("control {}", c.id));
        }
        if !elements.insert(c.element.as_str()) {
            duplicates.push(format!("element {}", c.element));
        }
        for id in &c.param {
            if !parameters.insert(id.clone()) {
                duplicates.push(format!("parameter {id}"));
            }
        }
    }

    assert!(
        manifest
            .excluded
            .values()
            .all(|reason| !reason.trim().is_empty()),
        "every exclusion needs a reason"
    );
    let live: BTreeSet<_> = Ca72Params::default()
        .param_map()
        .into_iter()
        .map(|(id, ..)| id)
        .collect();
    let excluded: BTreeSet<_> = manifest.excluded.into_keys().collect();
    let expected: BTreeSet<_> = live.difference(&excluded).cloned().collect();
    let missing: Vec<_> = expected.difference(&parameters).collect();
    let extra: Vec<_> = parameters.difference(&expected).collect();
    let obsolete_exclusions: Vec<_> = excluded.difference(&live).collect();
    let panel_missing: Vec<_> = CONTROLS
        .iter()
        .filter(|c| !ids.contains(c.param))
        .map(|c| c.param)
        .collect();
    assert!(
        unmapped.is_empty()
            && duplicates.is_empty()
            && missing.is_empty()
            && extra.is_empty()
            && obsolete_exclusions.is_empty()
            && panel_missing.is_empty(),
        "missing parameters: {missing:?}; extra parameters: {extra:?}; missing panel controls:          {panel_missing:?}; obsolete exclusions: {obsolete_exclusions:?}; duplicates:          {duplicates:?}; unmapped controls: {unmapped:?}"
    );
    assert!(
        ids.contains("standalone_settings.refresh"),
        "Audio & MIDI must include Refresh"
    );
    let non_parameters = manifest
        .controls
        .iter()
        .filter(|c| c.param.is_empty())
        .count();
    println!(
        "{} parameters, {} panel controls, {} parameter-free placements, {} total placements",
        parameters.len(),
        CONTROLS.len(),
        non_parameters,
        manifest.controls.len()
    );
}
