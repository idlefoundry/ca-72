//! Source gate for an editor-wide 3D concept. CA72_3D_MANIFEST checks a TOML file;
//! CA72_3D_DUMP writes a seed manifest to stdout. The source arrangement is the shipped geometry.
use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use ca72_panel::controls::{Kind, Place};
use ca72_panel::{Arrangement, Layout, Lettering, Target, fonts::Fonts, interact};
use serde::{Deserialize, Serialize};

#[path = "panel_3d/dialog_geometry.rs"]
mod dialog_geometry;
#[path = "panel_3d/inventory.rs"]
mod inventory;

#[derive(Debug, Default, Deserialize, Serialize)]
#[serde(default, deny_unknown_fields)]
struct Manifest {
    excluded: BTreeMap<String, String>,
    controls: Vec<Control>,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Control {
    id: String,
    label: String,
    kind: String,
    param: Vec<String>,
    surface: String,
    element: String,
    states: Vec<String>,
    pos: [f64; 2],
    hit: [f64; 4],
}

fn check(expected: &Manifest, actual: &Manifest) -> Result<String, String> {
    let index: BTreeMap<_, _> = expected
        .controls
        .iter()
        .map(|c| (c.id.as_str(), c))
        .collect();
    let mut ids = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut parameters = BTreeSet::new();
    let mut duplicate = Vec::new();
    let mut extra = Vec::new();
    let mut unmapped = Vec::new();
    for c in &actual.controls {
        if !ids.insert(c.id.as_str()) {
            duplicate.push(format!("id {}", c.id));
        }
        if !elements.insert(c.element.as_str()) {
            duplicate.push(format!("element {}", c.element));
        }
        for param in &c.param {
            if !parameters.insert(param.as_str()) {
                duplicate.push(format!("parameter {param}"));
            }
        }
        let Some(source) = index.get(c.id.as_str()) else {
            extra.push(c.id.as_str());
            continue;
        };
        let [x0, y0, x1, y1] = c.hit;
        let [x, y] = c.pos;
        let valid_geometry =
            c.hit.iter().all(|n| n.is_finite()) && x0 < x && x < x1 && y0 < y && y < y1;
        // Keep the source geometry, including templates for dynamic rows.
        let matches_layout = c.hit == source.hit && c.pos == source.pos;
        if c.element.trim().is_empty()
            || c.label.trim().is_empty()
            || c.param != source.param
            || c.kind != source.kind
            || c.surface != source.surface
            || c.states != source.states
            || !valid_geometry
            || !matches_layout
        {
            unmapped.push(c.id.as_str());
        }
    }
    let missing: Vec<_> = index.keys().filter(|id| !ids.contains(**id)).collect();
    let bad_exclusions = actual.excluded != expected.excluded;
    let counts = format!(
        "{} controls, {} mapped parameters, {} non-parameter controls, {} missing, {} duplicate, {} extra, {} unmapped",
        actual.controls.len(),
        parameters.len(),
        actual
            .controls
            .iter()
            .filter(|c| c.param.is_empty())
            .count(),
        missing.len(),
        duplicate.len(),
        extra.len(),
        unmapped.len()
    );
    if missing.is_empty()
        && duplicate.is_empty()
        && extra.is_empty()
        && unmapped.is_empty()
        && !bad_exclusions
    {
        Ok(counts)
    } else {
        Err(format!(
            "{counts}\nmissing: {missing:?}\nduplicate: {duplicate:?}\nextra: {extra:?}\nunmapped: {unmapped:?}\nexclusions differ: {bad_exclusions}"
        ))
    }
}

#[test]
fn panel_3d_manifest_covers_the_live_editor() {
    let design = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../design");
    let dump = std::env::var_os("CA72_3D_DUMP").is_some();
    let checked_in = design.join("controls.toml");
    let arrangement = Arrangement::official();
    let letters = Layout::measure_in(&Fonts::default(), Lettering::Standard, &arrangement);
    let official = Arrangement::official();
    for (i, control) in arrangement.controls.iter().enumerate() {
        if control.place != Place::Panel {
            continue;
        }
        let (x, y) = control.centre();
        assert_eq!(
            interact::hit(&letters, &arrangement, x, y),
            Some(Target::Control(i)),
            "{}",
            control.param
        );
        if let Kind::Selector(set) = control.kind {
            for place in set.places() {
                let (dx, dy) = letters.legend_at(set, place);
                assert_eq!(
                    interact::hit(&letters, &arrangement, x + dx, y + dy),
                    Some(Target::Legend(i, place)),
                    "{} legend {place}",
                    control.param,
                );
            }
        }
        let dimensions = |kind| {
            let [l, t, r, b] = ca72_panel::arrangement::hit_bounds(kind);
            (r - l, b - t)
        };
        let (w, h) = dimensions(&control.kind);
        let (original_w, original_h) = dimensions(&official.controls[i].kind);
        assert!(
            w >= original_w && h >= original_h,
            "smaller hit target: {}",
            control.param
        );
    }
    let (x, y) = arrangement.power_at();
    assert_eq!(
        interact::hit(&letters, &arrangement, x, y),
        Some(Target::Power)
    );

    for key in ca72_panel::art::TempoKey::ALL {
        let (x, y) = ca72_panel::art::tempo_key_at(&arrangement, key);
        assert_eq!(
            ca72_panel::art::tempo_key_hit(&arrangement, x, y),
            Some(key)
        );
        let half_hit = ca72_panel::art::TEMPO_KEY.0 / 2.0 + 4.0;
        assert!(
            x - half_hit >= 0.0 && x + half_hit <= ca72_panel::art::W,
            "{key:?}"
        );
    }

    let expected = inventory::read(&arrangement);
    assert!(check(&expected, &expected).is_ok());
    let mut fixtures = BTreeMap::new();
    for control in expected.controls.iter().filter(|c| c.param.is_empty()) {
        *fixtures.entry(control.kind.as_str()).or_insert(0) += 1;
    }
    println!("non-parameter fixtures by kind: {fixtures:?}");
    if dump {
        println!(
            "\nBEGIN CA72 MANIFEST\n{}END CA72 MANIFEST",
            toml::to_string(&expected).expect("write seed manifest")
        );
    }
    let manifest = std::env::var_os("CA72_3D_MANIFEST")
        .map(PathBuf::from)
        .or_else(|| (!dump).then_some(checked_in));
    if let Some(path) = manifest {
        let manifest = std::fs::read_to_string(path).expect("read 3D manifest");
        let actual = toml::from_str(&manifest).expect("read 3D manifest TOML");
        let counts = check(&expected, &actual).unwrap_or_else(|diagnosis| panic!("{diagnosis}"));
        println!("{counts}");
        println!(
            "excluded parameters: {:?}",
            actual.excluded.keys().collect::<Vec<_>>()
        );
        println!(
            "verified IDs: {}",
            actual
                .controls
                .iter()
                .map(|c| c.id.as_str())
                .collect::<Vec<_>>()
                .join(" ")
        );
    }
}

#[test]
fn standalone_action_omission_and_extended_underside_are_rejected() {
    use crate::dialog_geometry::Action;
    let expected = inventory::read(&Arrangement::official());
    let encoded = toml::to_string(&expected).expect("serialize inventory");
    let id = format!("standalone_settings.{}", Action::Refresh.id());
    let mut missing: Manifest = toml::from_str(&encoded).expect("manifest");
    missing.controls.retain(|c| c.id != id);
    let error = check(&expected, &missing).expect_err("omitted refresh must fail");
    assert!(
        error.contains("1 missing") && error.contains(&id),
        "{error}"
    );

    let mut enlarged: Manifest = toml::from_str(&encoded).expect("manifest");
    let action = enlarged
        .controls
        .iter_mut()
        .find(|c| c.id == id)
        .expect("refresh");
    action.hit[3] += 2.0;
    let error = check(&expected, &enlarged).expect_err("underside hit must fail");
    assert!(
        error.contains("1 unmapped") && error.contains(&id),
        "{error}"
    );
}

#[test]
fn ultra_notice_omission_and_visible_box_target_are_rejected() {
    let expected = inventory::read(&Arrangement::official());
    let encoded = toml::to_string(&expected).expect("serialize inventory");
    let id = "notices.ultra_notice_dismiss";
    let mut missing: Manifest = toml::from_str(&encoded).expect("manifest");
    missing.controls.retain(|c| c.id != id);
    let error = check(&expected, &missing).expect_err("omitted ULTRA action must fail");
    assert!(error.contains("1 missing") && error.contains(id), "{error}");

    let mut narrowed: Manifest = toml::from_str(&encoded).expect("manifest");
    let target = narrowed.controls.iter_mut().find(|c| c.id == id).unwrap();
    target.hit[0] = target.pos[0];
    let error = check(&expected, &narrowed).expect_err("a target clipped to the note must fail");
    assert!(
        error.contains("1 unmapped") && error.contains(id),
        "{error}"
    );
}

#[test]
fn stock_rail_variants_and_inert_jacks_keep_their_input_paths() {
    use ca72_panel::strip::{self, Rail, StripTarget};
    for rail in [Rail::Plugin, Rail::Effects] {
        for &(x, width, target) in rail.keys() {
            for dx in [0.0, width / 2.0 + 3.9, -width / 2.0 - 3.9] {
                assert_eq!(
                    strip::hit(rail, x + dx, strip::RAIL_Y + strip::KEY_H / 2.0 + 5.9),
                    Some(StripTarget::Bar(target)),
                    "{rail:?} {target:?} at {dx}"
                );
            }
        }
    }
    let arrangement = Arrangement::official();
    let letters = Layout::measure_in(&Fonts::default(), Lettering::Standard, &arrangement);
    let jacks = ca72_panel::art::jacks(&arrangement);
    for (x, y, _, _) in [jacks[0], jacks[1], jacks[3]] {
        assert_eq!(interact::hit(&letters, &arrangement, x, y), None);
    }
}
