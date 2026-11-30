//! Live source inventory gate for the Ligne Claire Explorer preview.
use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use ca72_panel::controls::Place;
use ca72_panel::{Arrangement, Layout, Lettering, Look, Target, fonts::Fonts, interact};
use serde::{Deserialize, Serialize};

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
        // The upper plate is read through Arrangement by Look::open when a pack is supplied.
        // Other pages may move in a theme, so their geometry is only checked for validity here.
        let covers_source_at_same_center = c.pos == source.pos
            && x0 <= source.hit[0]
            && y0 <= source.hit[1]
            && x1 >= source.hit[2]
            && y1 >= source.hit[3];
        let matches_layout = match c.surface.as_str() {
            "upper" => covers_source_at_same_center,
            "standalone" => covers_source_at_same_center,
            "standalone_settings" => c.hit == source.hit && c.pos == source.pos,
            _ => true,
        };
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
    let manifest = std::env::var_os("CA72_3D_MANIFEST")
        .map(PathBuf::from)
        .or_else(|| (!dump).then(|| design.join("controls.toml")));
    let pack = std::env::var_os("CA72_3D_PACK")
        .map(PathBuf::from)
        .or_else(|| manifest.is_some().then(|| design.join("pack")));
    let arrangement = match pack {
        Some(pack) => {
            Look::open(&pack)
                .unwrap_or_else(|report| panic!("{report}"))
                .arrangement
        }
        None => Arrangement::official(),
    };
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
    }
    let expected = inventory::read(&arrangement);
    for control in &expected.controls {
        let [x, y] = control.pos;
        let rail = ca72_panel::strip::Rail::Effects;
        match control.surface.as_str() {
            "rail" => assert!(
                ca72_panel::strip::hit(rail, x, y).is_some(),
                "rail centre: {}",
                control.id
            ),
            "arp" if control.kind != "knob" => assert!(
                ca72_panel::strip::arp::hit(x, y).is_some(),
                "ARP centre: {}",
                control.id
            ),
            "macro" if control.kind != "knob" => assert!(
                ca72_panel::strip::macros::hit(x, y).is_some(),
                "MACRO centre: {}",
                control.id
            ),
            _ => {}
        }
    }
    assert!(check(&expected, &expected).is_ok());
    assert!(
        check(&expected, &Manifest::default())
            .expect_err("the empty manifest must fail")
            .contains("missing: ["),
    );
    if dump {
        println!(
            "\nBEGIN CA72 MANIFEST\n{}END CA72 MANIFEST",
            toml::to_string(&expected).expect("write seed manifest")
        );
    }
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
