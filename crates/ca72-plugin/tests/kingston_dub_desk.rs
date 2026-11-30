//! Compare the Kingston Dub Desk draft with the running plug-in's canonical tables.
use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::{
    CONTROLS,
    arrangement::{Arrangement, hit_bounds},
    controls::Place,
    keyboard::{self, Scene, Target},
};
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
    pos: [f64; 2],
    hit: [f64; 4],
    source_hit: [f64; 4],
}

const MANIFEST: &str = include_str!("../../../design/controls.toml");
const LAYOUT: &str = include_str!("../../../design/layout.toml");

#[test]
fn kingston_dub_desk_maps_live_parameters_and_panel_controls() {
    let manifest: Manifest = toml::from_str(MANIFEST).expect("the drawing manifest parses");
    let mut rows = BTreeMap::new();
    let mut elements = BTreeSet::new();
    let mut mapped = BTreeMap::new();
    for row in &manifest.controls {
        assert!(
            rows.insert(row.id.as_str(), row).is_none(),
            "duplicate ID {}",
            row.id
        );
        assert!(
            elements.insert(row.element.as_str()),
            "duplicate element {}",
            row.element
        );
        assert!(
            !row.element.is_empty() && !row.states.is_empty(),
            "unmapped {}",
            row.id
        );
        let [a, b, c, d] = row.hit;
        assert!(
            (a..c).contains(&row.pos[0]) && (b..d).contains(&row.pos[1]),
            "centre outside {}",
            row.id,
        );
        for param in &row.param {
            if let Some(other) = mapped.insert(param.as_str(), row.id.as_str()) {
                panic!("parameter {param} appears on {other} and {}", row.id);
            }
        }
    }
    for (id, reason) in &manifest.excluded {
        assert!(!reason.is_empty(), "missing exclusion reason for {id}");
        assert!(
            !mapped.contains_key(id.as_str()),
            "excluded parameter {id} is mapped"
        );
    }
    let params = Ca72Params::default();
    let canonical: BTreeSet<_> = params
        .param_map()
        .into_iter()
        .map(|(id, _, _)| id)
        .collect();
    let declared: BTreeSet<_> = mapped
        .keys()
        .copied()
        .chain(manifest.excluded.keys().map(String::as_str))
        .collect();
    let canonical: BTreeSet<_> = canonical.iter().map(String::as_str).collect();
    assert_eq!(canonical, declared, "missing or extra live parameters");

    // Reuse the arrangement check for panel control placements and their source hit sizes.
    let mut report = Default::default();
    let arrangement = Arrangement::read(LAYOUT, &mut report);
    let Some(arrangement) = arrangement else {
        panic!("the draft layout must pass Arrangement::read");
    };
    let missing: Vec<_> = CONTROLS
        .iter()
        .filter(|c| !rows.contains_key(c.param))
        .map(|c| c.param)
        .collect();
    assert!(missing.is_empty(), "unmapped panel controls {missing:?}");
    for control in arrangement
        .controls
        .iter()
        .filter(|c| c.place == Place::Panel)
    {
        let row = rows[control.param];
        assert_eq!(row.surface, "upper");
        // Undo the remap to the official face and include the new header.
        assert_eq!(
            row.pos,
            [control.x, control.y + 120.0 - arrangement.panel.shift()],
            "{}",
            control.param
        );
        let [x0, y0, x1, y1] = hit_bounds(&control.kind);
        let width = row.hit[2] - row.hit[0];
        let height = row.hit[3] - row.hit[1];
        assert!(
            width + 1e-6 >= x1 - x0 && height + 1e-6 >= y1 - y0,
            "contracted hit {}",
            row.id
        );
    }
    let root = Scene::default().root;
    for relative in 0..keyboard::KEYS {
        let note = root + relative as u8;
        let id = format!("key.{}", relative + 1);
        let row = rows[id.as_str()];
        let bounds = keyboard::rect(root, note).expect("visible key");
        for (expected, actual) in bounds.into_iter().zip(row.source_hit) {
            assert!(
                (expected - actual).abs() < 1e-5,
                "source key bounds changed for {id}"
            );
        }
        assert_eq!(
            keyboard::hit(root, row.pos[0], row.pos[1] - 60.0),
            Some(Target::Note(note)),
            "{id}"
        );
    }
    let refresh = rows["standalone_settings.refresh"];
    assert_eq!(refresh.surface, "standalone_settings");
    assert_eq!(refresh.source_hit, [405.0, 1510.0, 690.0, 1585.0]);
    println!(
        "{} live parameter IDs, {} mapped, {} panel controls, {} placements",
        canonical.len(),
        mapped.len(),
        CONTROLS.len(),
        rows.len()
    );
}
