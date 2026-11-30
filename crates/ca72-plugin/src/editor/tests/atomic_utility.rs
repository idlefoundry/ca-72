use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::Arrangement;
use ca72_panel::arrangement::hit_bounds;
use ca72_panel::fonts::Fonts;
use serde::Deserialize;

use super::*;

const MANIFEST: &str = include_str!("../../../../../design/controls.toml");
const UPPER_LAYOUT: &str = include_str!("../../../../../design/skin-pack/layout.toml");

#[derive(Deserialize)]
struct Manifest {
    excluded: BTreeMap<String, String>,
    controls: Vec<Placement>,
}

#[derive(Deserialize)]
struct Placement {
    id: String,
    kind: String,
    param: Vec<String>,
    surface: String,
    element: String,
    states: Vec<String>,
    pos: [f64; 2],
    hit: [f64; 4],
}

#[test]
fn atomic_utility_completeness() {
    let manifest: Manifest = toml::from_str(MANIFEST).expect("Atomic Utility control manifest");
    let host: BTreeSet<_> = Ca72Params::default()
        .param_map()
        .into_iter()
        .map(|(id, ..)| id)
        .collect();

    let mut placements = BTreeMap::new();
    let mut elements = BTreeSet::new();
    let mut accounted_for = BTreeSet::new();
    let mut errors = Vec::new();

    for (id, why) in &manifest.excluded {
        if why.trim().is_empty() {
            errors.push(format!("exclusion {id} has no explanation"));
        }
        accounted_for.insert(id.clone());
    }
    for entry in &manifest.controls {
        let id = &entry.id;
        if placements.insert(id.as_str(), entry).is_some() {
            errors.push(format!("duplicate control {id}"));
        }
        if !elements.insert(&entry.element) {
            errors.push(format!("duplicate element {} ({id})", entry.element));
        }
        if [id, &entry.kind, &entry.surface, &entry.element]
            .into_iter()
            .any(|part| part.trim().is_empty())
            || entry.states.is_empty()
            || entry.states.iter().any(|state| state.trim().is_empty())
        {
            errors.push(format!("unmapped control {id}"));
        }
        let [x, y] = entry.pos;
        let [l, t, r, b] = entry.hit;
        if ![x, y, l, t, r, b].into_iter().all(f64::is_finite)
            || !(l < x && x < r && t < y && y < b)
        {
            errors.push(format!("invalid centre or extent for {id}"));
        }
        for parameter in &entry.param {
            if !accounted_for.insert(parameter.clone()) {
                errors.push(format!("duplicate parameter {parameter} at {id}"));
            }
        }
    }
    errors.extend(
        host.difference(&accounted_for)
            .map(|id| format!("missing host parameter {id}")),
    );
    errors.extend(
        accounted_for
            .difference(&host)
            .map(|id| format!("unknown host parameter {id}")),
    );

    for control in CONTROLS {
        if !placements.contains_key(control.param) {
            errors.push(format!("missing panel control {}", control.param));
        }
    }
    for i in 1..=keyboard::KEYS {
        let id = format!("key.{i}");
        if !placements.contains_key(id.as_str()) {
            errors.push(format!("missing keyboard control {id}"));
        }
    }
    assert!(errors.is_empty(), "{}", errors.join("\n"));

    let mut report = Default::default();
    let arrangement = Arrangement::read(UPPER_LAYOUT, &mut report)
        .unwrap_or_else(|| panic!("Atomic Utility upper layout: {report}"));
    let layout = art::Layout::measure_in(&Fonts::new(), Lettering::Standard, &arrangement);
    let top = arrangement.panel.top();
    for (i, control) in arrangement.controls.iter().enumerate() {
        if control.place != DrawerPlace::Panel {
            continue;
        }
        let entry = placements[control.param];
        let (x, y) = control.centre();
        assert_eq!(entry.surface, "upper", "{}", entry.id);
        assert_eq!(entry.pos, [x, y - top], "{}", entry.id);
        let [l, t, r, b] = hit_bounds(&control.kind);
        let [hit_l, hit_t, hit_r, hit_b] = entry.hit;
        assert!(
            hit_l <= x + l + 1e-8
                && hit_t <= y - top + t + 1e-8
                && hit_r >= x + r - 1e-8
                && hit_b >= y - top + b - 1e-8,
            "hit area shrank for {}",
            entry.id,
        );
        assert_eq!(
            interact::hit(&layout, &arrangement, x, y),
            Some(Target::Control(i)),
            "{}",
            entry.id
        );
    }
    let (x, y) = arrangement.power_at();
    assert_eq!(placements["power"].pos, [x, y - top]);
    assert_eq!(
        interact::hit(&layout, &arrangement, x, y),
        Some(Target::Power)
    );

    let parameter_controls = manifest
        .controls
        .iter()
        .filter(|c| !c.param.is_empty())
        .count();
    eprintln!(
        "{} host parameters ({} excluded), {} panel controls, {} parameter-bearing placements, {} other placements, 0 missing or duplicate in the checked sets",
        host.len(),
        manifest.excluded.len(),
        CONTROLS.len(),
        parameter_controls,
        manifest.controls.len() - parameter_controls,
    );
}
