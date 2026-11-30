//! Inventory checks for the Kowloon Street-Deck preview design.

use std::collections::{BTreeMap, BTreeSet};

use nih_plug::prelude::Params;
use serde::Deserialize;

use ca72_panel::{Arrangement, CONTROLS, arrangement::hit_bounds, art, controls::Kind};

use crate::params::Ca72Params;

#[derive(Deserialize)]
struct Manifest {
    excluded: BTreeMap<String, String>,
    controls: Vec<Placement>,
}

#[derive(Deserialize)]
struct Placement {
    id: String,
    element: String,
    surface: String,
    param: Vec<String>,
    states: Vec<String>,
    pos: [f64; 2],
    hit: [f64; 4],
}

#[test]
fn kowloon_manifest_covers_live_parameters_and_panel_controls() {
    let manifest: Manifest =
        toml::from_str(include_str!("../../../../design/controls.toml")).expect("theme manifest");
    let expected: BTreeSet<_> = Ca72Params::default()
        .param_map()
        .into_iter()
        .map(|(id, _, _)| id)
        .collect();
    let mut parameters = BTreeMap::new();
    let mut elements = BTreeMap::new();
    let mut placements = BTreeMap::new();
    let mut defects = Vec::new();

    for placement in &manifest.controls {
        for p in &placement.param {
            if let Some(previous) = parameters.insert(p.clone(), placement.id.as_str()) {
                defects.push(format!(
                    "parameter {p} mapped by {previous} and {}",
                    placement.id
                ));
            }
        }
        if placements
            .insert(placement.id.as_str(), placement)
            .is_some()
        {
            defects.push(format!("duplicate placement {}", placement.id));
        }
        if let Some(previous) = elements.insert(&placement.element, &placement.id) {
            defects.push(format!(
                "element {} used by {previous} and {}",
                placement.element, placement.id
            ));
        }
        let [x, y] = placement.pos;
        let [left, top, right, bottom] = placement.hit;
        if placement.element.trim().is_empty()
            || placement.surface.trim().is_empty()
            || placement.states.is_empty()
            || left >= right
            || top >= bottom
            || !(left..=right).contains(&x)
            || !(top..=bottom).contains(&y)
        {
            defects.push(format!("unmapped or invalid placement {}", placement.id));
        }
    }

    let handled: BTreeSet<_> = parameters
        .keys()
        .chain(manifest.excluded.keys())
        .cloned()
        .collect();
    for id in expected.difference(&handled) {
        defects.push(format!("missing host parameter {id}"));
    }
    for id in handled.difference(&expected) {
        defects.push(format!("extra host parameter {id}"));
    }
    for (id, reason) in &manifest.excluded {
        if reason.trim().is_empty() || parameters.contains_key(id) {
            defects.push(format!("invalid exclusion {id}"));
        }
    }

    let arrangement = Arrangement::official();
    for (index, control) in CONTROLS.iter().enumerate() {
        let Some(placement) = placements.get(control.param) else {
            defects.push(format!("missing panel control {}", control.param));
            continue;
        };
        let control = arrangement.control(index);
        let (x, y) = control.centre();
        let [left, top, right, bottom] = match control.kind {
            Kind::Toggle { across: false, .. } => ca72_panel::interact::TOGGLE_HIT,
            Kind::Toggle { across: true, .. } => ca72_panel::interact::TOGGLE_HIT_ACROSS,
            Kind::Wheel { .. } => {
                let (x, y) = (36.0 * art::WHEEL_SCALE, 79.0 * art::WHEEL_SCALE);
                [-x, -y, x, y]
            }
            _ => hit_bounds(&control.kind),
        };
        let source = [x + left, y + top, x + right, y + bottom];
        if (placement.pos[0] - x).abs() > 1e-6
            || (placement.pos[1] - y).abs() > 1e-6
            || placement.hit[0] > source[0] + 1e-6
            || placement.hit[1] > source[1] + 1e-6
            || placement.hit[2] < source[2] - 1e-6
            || placement.hit[3] < source[3] - 1e-6
        {
            defects.push(format!(
                "{} moved or shrank relative to source {source:?}",
                control.param
            ));
        }
    }
    assert!(defects.is_empty(), "{}", defects.join("\n"));
    println!(
        "{} mapped host parameters, {} exclusions, {} source panel controls, {} placements",
        parameters.len(),
        manifest.excluded.len(),
        CONTROLS.len(),
        placements.len()
    );
}

#[test]
fn kowloon_manifest_keeps_source_target_groups() {
    use ca72_panel::{
        keyboard,
        presets::{BarTarget, DRAWER_TOP, DrawerScene, DrawerTarget, PresetKey, drawer_hit},
        strip::{self, Rail, StripTarget, arp, lfo, macros, mpe, velocity},
    };

    let manifest: Manifest =
        toml::from_str(include_str!("../../../../design/controls.toml")).expect("theme manifest");
    let placements: BTreeMap<_, _> = manifest
        .controls
        .iter()
        .map(|p| (p.id.as_str(), p))
        .collect();
    let check = |id: &str, x: f64, y: f64| {
        let [actual_x, actual_y] = placements[id].pos;
        assert!(
            (x - actual_x).abs() < 1e-6 && (y - actual_y).abs() < 1e-6,
            "{id}: source ({x}, {y}), manifest ({actual_x}, {actual_y})"
        );
    };

    let rails = [
        ("macro", BarTarget::Macro),
        ("star", BarTarget::Star),
        ("name", BarTarget::Name),
        ("prev", BarTarget::Prev),
        ("next", BarTarget::Next),
        ("save", BarTarget::Save),
        ("panel", BarTarget::Panel),
        ("global", BarTarget::Global),
        ("keys", BarTarget::Keyboard),
        ("lfo", BarTarget::Lfo),
        ("arp", BarTarget::Arp),
        ("exp", BarTarget::Mpe),
        ("settings", BarTarget::Settings),
    ];
    for (id, target) in rails {
        let target = StripTarget::Bar(target);
        let (x, y) = strip::centre(Rail::Plugin, target);
        check(&format!("rail.{id}"), x, y);
        assert_eq!(strip::hit(Rail::Plugin, x, y), Some(target));
        let (x, y) = strip::centre(Rail::Effects, target);
        assert_eq!(strip::hit(Rail::Effects, x, y), Some(target));
    }
    let fx_target = StripTarget::Bar(BarTarget::Fx);
    let (x, y) = strip::centre(Rail::Effects, fx_target);
    check("rail.fx", x, y);
    assert_eq!(strip::hit(Rail::Effects, x, y), Some(fx_target));

    let root = keyboard::Scene::default().root;
    for offset in 0..keyboard::KEYS {
        let id = format!("key.{}", offset + 1);
        let [x, y] = placements[id.as_str()].pos;
        let note = root + offset as u8;
        let extents = keyboard::rect(root, note).expect("source key");
        for (manifest, source) in placements[id.as_str()].hit.into_iter().zip(extents) {
            assert!(
                (manifest - source).abs() < 1e-6,
                "{id}: {manifest} != {source}"
            );
        }
        assert_eq!(
            keyboard::hit(root, x, y),
            Some(keyboard::Target::Note(note)),
            "{id}"
        );
    }

    for index in 0..macros::MACROS {
        let (x, y) = macros::jack_at(index);
        check(&format!("macro{}.jack", index + 1), x, y);
        assert_eq!(macros::hit(x, y), Some(macros::MacroTarget::Jack(index)));
    }
    for index in 0..4 {
        let p = lfo::places(index);
        check(
            &format!("lfo{}.scope", index + 1),
            p.scope.0 + p.scope.2 / 2.0,
            p.scope.1 + p.scope.3 / 2.0,
        );
        assert_eq!(
            lfo::hit(p.jack.0, p.jack.1),
            Some(lfo::LfoTarget::Jack(index))
        );
        let (x, y, w, h) = arp::readout(index);
        assert_eq!(
            arp::hit(x + w / 2.0, y + h / 2.0),
            Some(arp::ArpTarget::Readout(index))
        );
    }
    for (index, id) in mpe::KNOB_PARAMS.iter().enumerate() {
        let (x, y, w, h) = mpe::readout(index);
        check(&format!("{id}.readout"), x + w / 2.0, y + h / 2.0);
        assert_eq!(
            mpe::hit(x + w / 2.0, y + h / 2.0),
            Some(mpe::MpeTarget::Readout(index))
        );
    }

    let (x, y) = velocity::jack_at();
    check("velocity_jack", x, y);
    assert!(velocity::hit_jack(x, y));
    for (index, (x, y, w, h)) in velocity::lamp_windows().enumerate() {
        check(
            &format!("velocity_lamp.{}", index + 1),
            x + w / 2.0,
            y + h / 2.0,
        );
    }

    let drawer = DrawerScene::default();
    for (id, target) in [
        ("rename", PresetKey::Rename),
        ("tags_button", PresetKey::Tags),
        ("delete", PresetKey::Delete),
        ("revert", PresetKey::Revert),
        ("save_as", PresetKey::SaveAs),
        ("restore", PresetKey::Restore),
        ("midi_learn", PresetKey::MidiLearn),
        ("close", PresetKey::Close),
        ("init", PresetKey::Init),
    ] {
        let (x, y) = target.centre();
        check(&format!("presets.{id}"), x, y + DRAWER_TOP);
        assert_eq!(drawer_hit(&drawer, x, y), Some(DrawerTarget::Key(target)));
    }
}
