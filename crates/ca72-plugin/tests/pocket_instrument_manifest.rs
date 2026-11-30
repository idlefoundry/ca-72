use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::{CONTROLS, keyboard, strip};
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
    pos: Option<[toml::Value; 2]>,
    hit: Option<[toml::Value; 4]>,
    anchor: Option<String>,
}

#[test]
fn pocket_instrument_maps_the_live_parameters_and_panel_controls() {
    let manifest: Manifest =
        toml::from_str(include_str!("../../../design/controls.toml")).expect("theme manifest");
    let live: BTreeSet<_> = Ca72Params::default()
        .param_map()
        .into_iter()
        .map(|(id, _, _)| id)
        .collect();

    let mut ids = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut bound = BTreeSet::new();
    for c in &manifest.controls {
        assert!(ids.insert(c.id.as_str()), "duplicate control {}", c.id);
        assert!(
            !c.element.is_empty() && elements.insert(c.element.as_str()),
            "missing or duplicate element for {}",
            c.id
        );
        assert!(
            !c.states.is_empty() && c.states.iter().all(|s| !s.is_empty()),
            "missing state for {}",
            c.id
        );
        let placed = c.pos.is_some() && c.hit.is_some() && c.anchor.is_none();
        let anchored = c.pos.is_none()
            && c.hit.is_none()
            && c.anchor.as_ref().is_some_and(|anchor| !anchor.is_empty());
        assert!(placed || anchored, "missing geometry for {}", c.id);
        for p in &c.param {
            assert!(bound.insert(p.clone()), "duplicate parameter {p}");
        }
    }

    for (id, reason) in &manifest.excluded {
        assert!(
            !reason.trim().is_empty(),
            "missing exclusion reason for {id}"
        );
        assert!(bound.insert(id.clone()), "{id} is mapped and excluded");
    }
    let missing: Vec<_> = live.difference(&bound).collect();
    let extra: Vec<_> = bound.difference(&live).collect();
    assert!(
        missing.is_empty() && extra.is_empty(),
        "missing parameter IDs {missing:?}; extra parameter IDs {extra:?}"
    );

    let missing_panel: Vec<_> = CONTROLS
        .iter()
        .filter(|c| !ids.contains(c.param))
        .map(|c| c.param)
        .collect();
    assert!(
        missing_panel.is_empty(),
        "missing panel IDs {missing_panel:?}"
    );

    for key in 1..=keyboard::KEYS {
        assert!(
            ids.contains(format!("key.{key}").as_str()),
            "missing key {key}"
        );
    }
    let count = |surface: &str| {
        manifest
            .controls
            .iter()
            .filter(|c| c.surface == surface)
            .count()
    };
    assert_eq!(count("keys"), keyboard::KEYS + 3, "piano and octave header");
    assert_eq!(
        count("rail"),
        strip::Rail::Effects.keys().len() + 1,
        "rail and name glass"
    );
}
