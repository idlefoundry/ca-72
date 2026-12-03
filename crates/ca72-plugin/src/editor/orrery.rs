//! Source inventory for the Brass Orrery concept.
use std::collections::{BTreeMap, BTreeSet};

use ca72_panel::controls::Place;
use ca72_panel::fonts::Fonts;
use serde::Deserialize;

use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    excluded: BTreeMap<String, String>,
    controls: Vec<Placement>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Placement {
    id: String,
    label: String,
    surface: String,
    kind: String,
    param: Option<String>,
    operates: Option<String>,
    element: String,
    states: Vec<String>,
    pos: [f64; 2],
    hit: [f64; 2],
}

#[derive(Clone, Copy)]
struct Control {
    id: &'static str,
    surface: &'static str,
    kind: &'static str,
    param: Option<&'static str>,
    operates: Option<&'static str>,
    stock_hit: [f64; 2],
}

fn control(id: &'static str, surface: &'static str, kind: &'static str) -> Control {
    Control {
        id,
        surface,
        kind,
        param: None,
        operates: None,
        stock_hit: [0.0; 2],
    }
}

/// Source targets from strip::hit, with each centre asserted against the real hit dispatcher.
fn strip_control(
    target: StripTarget,
    x: f64,
    id: &'static str,
    kind: &'static str,
    param: Option<&'static str>,
    operates: Option<&'static str>,
    stock_hit: [f64; 2],
) -> Control {
    assert_eq!(strip::hit(x, STRIP_H / 2.0), Some(target), "{id}");
    Control {
        param,
        operates,
        stock_hit,
        ..control(id, "strip", kind)
    }
}

#[test]
fn brass_orrery_completeness() {
    let manifest: Manifest = toml::from_str(include_str!("../../../../design/controls.toml"))
        .expect("parse Brass Orrery manifest");
    let params = Ca72Params::default();
    let param_map = params.param_map();
    let param_ids: BTreeSet<_> = param_map.iter().map(|(id, _, _)| id.as_str()).collect();
    assert_eq!(
        param_ids.len(),
        param_map.len(),
        "duplicate stock parameter IDs"
    );

    let layout = art::Layout::measure(&Fonts::new());
    let panel = CONTROLS.iter().enumerate().map(|(i, c)| {
        let (x, y) = c.centre();
        assert_eq!(interact::hit(&layout, x, y), Some(Target::Control(i)));
        assert!(
            param(&params, c.param).is_some(),
            "stock editor route {}",
            c.param
        );
        let (kind, stock_hit) = match c.kind {
            Kind::Knob { big, .. } => {
                let size = if big { art::BIG } else { art::STD };
                ("knob", [2.0 * (size.skirt + 8.0); 2])
            }
            Kind::Selector(set) => {
                for k in 0..art::SIX.len() {
                    let (lx, ly) = layout.legend_at(set, k);
                    assert_eq!(
                        interact::hit(&layout, x + lx, y + ly),
                        Some(Target::Legend(i, k))
                    );
                }
                ("selector", [120.0; 2])
            }
            Kind::Rocker { w, h, .. } => ("switch", [w + 8.0, h + 8.0]),
            Kind::Wheel { .. } => ("wheel", [72.0 * art::WHEEL_SCALE, 158.0 * art::WHEEL_SCALE]),
        };
        let surface = match c.place {
            Place::Panel => "face",
            Place::Column => "wheels",
        };
        Control {
            param: Some(c.param),
            stock_hit,
            ..control(c.param, surface, kind)
        }
    });
    let mut canonical: BTreeMap<_, _> = panel.map(|c| (c.id, c)).collect();
    assert_eq!(canonical.len(), CONTROLS.len(), "duplicate stock panel IDs");
    let (power_x, power_y) = (art::COL + POWER.0, art::TOP + POWER.1);
    assert_eq!(
        interact::hit(&layout, power_x, power_y),
        Some(Target::Power)
    );
    assert_eq!(
        interact::hit(
            &layout,
            art::PLATE_X + layout.plate_w / 2.0,
            art::PLATE_Y + art::PLATE_H / 2.0
        ),
        Some(Target::Plate)
    );
    assert_eq!(
        interact::hit(&layout, art::W - 27.0, art::H - 27.0),
        Some(Target::Grip)
    );
    use Amount::{Analog, Spread};
    use StripTarget::{Fewer, More, Poly, Slider, Switch};
    for c in [
        Control {
            param: Some("bypass"),
            stock_hit: [52.0, 128.0],
            ..control("power", "face", "switch")
        },
        Control {
            stock_hit: [layout.plate_w, art::PLATE_H],
            ..control("badge", "face", "badge")
        },
        Control {
            stock_hit: [54.0; 2],
            ..control("resize", "face", "grip")
        },
        control("power_lamp", "face", "lamp"),
        control("overload", "face", "lamp"),
        control("phones", "face", "socket"),
        control("glide_socket", "wheels", "socket"),
        control("decay_socket", "wheels", "socket"),
        control("value_tip", "overlay", "tooltip"),
        control("realtime_status", "strip", "display"),
        Control {
            param: Some("voices"),
            ..control("voice_count", "strip", "display")
        },
        control("analog_value", "strip", "display"),
        control("spread_value", "strip", "display"),
        strip_control(
            Poly,
            516.0,
            "poly",
            "switch",
            Some("poly"),
            None,
            [92.0, 56.0],
        ),
        strip_control(
            Fewer,
            893.0,
            "voices_down",
            "button",
            None,
            Some("voices"),
            [46.0, 56.0],
        ),
        strip_control(
            More,
            1009.0,
            "voices_up",
            "button",
            None,
            Some("voices"),
            [46.0, 56.0],
        ),
        strip_control(
            Slider(Analog),
            2080.0,
            "analog",
            "slider",
            Some("analog"),
            None,
            [434.0, 50.0],
        ),
        strip_control(
            Slider(Spread),
            2980.0,
            "spread",
            "slider",
            Some("spread"),
            None,
            [434.0, 50.0],
        ),
        strip_control(
            Switch(Analog),
            2466.0,
            "analog_on",
            "switch",
            None,
            Some("analog"),
            [92.0, 56.0],
        ),
        strip_control(
            Switch(Spread),
            3366.0,
            "spread_on",
            "switch",
            None,
            Some("spread"),
            [92.0, 56.0],
        ),
    ] {
        assert!(
            canonical.insert(c.id, c).is_none(),
            "duplicate stock control {}",
            c.id
        );
    }

    let mut ids = BTreeSet::new();
    let mut elements = BTreeSet::new();
    let mut owners = BTreeSet::new();
    let mut duplicate = Vec::new();
    let mut unmapped = Vec::new();
    for p in &manifest.controls {
        if !ids.insert(p.id.as_str()) {
            duplicate.push(format!("control {}", p.id));
        }
        if !elements.insert(&p.element) {
            duplicate.push(format!("element {}", p.element));
        }
        if let Some(id) = &p.param
            && !owners.insert(id.as_str())
        {
            duplicate.push(format!("parameter {id}"));
        }
        let Some(c) = canonical.get(p.id.as_str()) else {
            unmapped.push(format!("extra control {}", p.id));
            continue;
        };
        if p.param.as_deref() != c.param
            || p.operates.as_deref() != c.operates
            || p.surface != c.surface
            || p.kind != c.kind
            || p.label.trim().is_empty()
            || p.element != format!("{}/{}", c.surface, c.id)
            || p.states.is_empty()
            || p.states.iter().any(|s| s.trim().is_empty())
            || p.states.iter().collect::<BTreeSet<_>>().len() != p.states.len()
            || p.pos.iter().chain(&p.hit).any(|x| !x.is_finite())
            || p.hit
                .iter()
                .zip(c.stock_hit)
                .any(|(size, stock)| *size <= 0.0 || *size < stock * 2400.0 / art::W)
            || (p.kind == "selector" && p.states.len() != art::SIX.len())
        {
            unmapped.push(format!("invalid placement {}", p.id));
        }
    }
    let hidden: BTreeSet<_> = manifest.excluded.keys().map(String::as_str).collect();
    if hidden != BTreeSet::from(["midi_bend_range"])
        || manifest.excluded.values().any(|v| v.trim().is_empty())
    {
        unmapped.push("invalid automation-only exclusions".to_owned());
    }
    let accounted: BTreeSet<_> = owners.union(&hidden).copied().collect();
    unmapped.extend(
        accounted
            .difference(&param_ids)
            .map(|id| format!("unknown parameter {id}")),
    );
    unmapped.extend(
        owners
            .intersection(&hidden)
            .map(|id| format!("excluded parameter {id} has an owner")),
    );
    let missing: Vec<_> = canonical
        .keys()
        .filter(|id| !ids.contains(**id))
        .map(|id| format!("control {id}"))
        .chain(
            param_ids
                .difference(&accounted)
                .map(|id| format!("parameter {id}")),
        )
        .collect();
    println!(
        "{} Params::param_map IDs ({} editor-mapped, {} excluded), {} CONTROLS entries, {} additional non-parameter placements; {} missing, {} duplicate, {} unmapped",
        param_ids.len(),
        owners.len(),
        hidden.len(),
        CONTROLS.len(),
        canonical.values().filter(|c| c.param.is_none()).count(),
        missing.len(),
        duplicate.len(),
        unmapped.len()
    );
    assert!(
        missing.is_empty() && duplicate.is_empty() && unmapped.is_empty(),
        "missing {missing:?}\nduplicate {duplicate:?}\nunmapped {unmapped:?}"
    );
}

#[test]
fn brass_orrery_stage2_manifest_matches_canonical_params() {
    let pack = ca72_panel::orrery3d::OrreryPack::embedded()
        .expect("load embedded Stage 2 Brass Orrery 4K pack");
    assert_eq!(pack.manifest.stage, 2);
    assert_eq!((pack.face.width(), pack.face.height()), (3840, 2480));
    assert_eq!(pack.atlases.len(), 16);
    assert_eq!(pack.max_atlas_border_alpha(), 0);

    let toml_manifest: Manifest = toml::from_str(include_str!("../../../../design/controls.toml"))
        .expect("parse design/controls.toml");
    assert_eq!(pack.manifest.controls.len(), toml_manifest.controls.len());

    let params = Ca72Params::default();
    let param_ids: BTreeSet<String> = params
        .param_map()
        .into_iter()
        .map(|(id, _, _)| id)
        .collect();
    let excluded: BTreeSet<String> = toml_manifest.excluded.keys().cloned().collect();

    let mut stage2_owners = BTreeSet::new();
    let mut stage2_ids = BTreeSet::new();
    for (stage2, stage1) in pack
        .manifest
        .controls
        .iter()
        .zip(toml_manifest.controls.iter())
    {
        assert!(stage2_ids.insert(stage2.id.as_str()), "duplicate {}", stage2.id);
        assert_eq!(stage2.id, stage1.id);
        assert_eq!(stage2.kind, stage1.kind);
        assert_eq!(stage2.surface, stage1.surface);
        assert_eq!(stage2.param, stage1.param);
        assert_eq!(stage2.operates, stage1.operates);
        assert_eq!(stage2.element, stage1.element);
        assert_eq!(stage2.states, stage1.states);
        if let Some(p) = &stage2.param {
            assert!(stage2_owners.insert(p.clone()), "duplicate param owner {p}");
        }
        if let Some(atlas) = &stage2.atlas {
            assert!(
                pack.atlases.contains_key(atlas),
                "missing atlas {atlas} for {}",
                stage2.id
            );
        }
    }

    let accounted: BTreeSet<String> = stage2_owners.union(&excluded).cloned().collect();
    assert_eq!(accounted, param_ids, "Stage 2 manifest must cover all 50 Params::param_map IDs");
}
