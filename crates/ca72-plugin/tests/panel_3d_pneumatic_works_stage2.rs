//! Stage 2 gate linking the Pneumatic Works 4K sprite pack to the plug-in: every main-face control
//! of the live editor inventory (`design/controls.toml`) is a sprite, a live overlay or static face,
//! and every sprite control operates a real plug-in parameter or editor action.

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use ca72_panel::panel3d::{DragController, Panel3DAssets};
use ca72_plugin::params::Ca72Params;
use nih_plug::prelude::Params;
use serde::Deserialize;

const MAIN_SURFACES: [&str; 4] = ["upper", "rail", "standalone", "window"];

#[derive(Debug, Deserialize)]
struct Inventory {
    controls: Vec<InventoryControl>,
}

#[derive(Debug, Deserialize)]
struct InventoryControl {
    id: String,
    kind: String,
    param: Vec<String>,
    surface: String,
}

#[derive(Debug, Deserialize)]
struct Stage2 {
    format: String,
    width_px: u32,
    total_controls: usize,
    sprite_controls: usize,
    controls: Vec<Stage2Control>,
}

#[derive(Debug, Deserialize)]
struct Stage2Control {
    id: String,
    surface: String,
    kind: String,
    params: Vec<String>,
    class: String,
    asset: String,
}

fn repo() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

#[test]
fn pneumatic_stage2_covers_every_main_face_control_of_the_live_inventory() {
    let root = repo();
    let pack = root.join("crates/ca72-panel/assets/pneumatic-works");
    let assets = Panel3DAssets::load_from_dir(&pack).expect("load Pneumatic Works pack");
    let stage2: Stage2 = serde_json::from_str(
        &std::fs::read_to_string(pack.join("stage2-manifest.json")).expect("stage2-manifest"),
    )
    .expect("parse stage2-manifest");
    let inventory: Inventory = toml::from_str(
        &std::fs::read_to_string(root.join("design/controls.toml")).expect("controls.toml"),
    )
    .expect("parse controls.toml");

    assert_eq!(stage2.format, "ca72-pneumatic-works-stage2-v1");
    assert_eq!(stage2.width_px, 3840);
    let main: BTreeMap<&str, &InventoryControl> = inventory
        .controls
        .iter()
        .filter(|c| MAIN_SURFACES.contains(&c.surface.as_str()))
        .map(|c| (c.id.as_str(), c))
        .collect();
    assert_eq!(main.len(), 73, "main face of the live inventory");
    assert_eq!(stage2.total_controls, main.len());
    assert_eq!(stage2.controls.len(), main.len());

    let mut seen = BTreeSet::new();
    for c in &stage2.controls {
        assert!(seen.insert(c.id.as_str()), "duplicate {}", c.id);
        let live = main
            .get(c.id.as_str())
            .unwrap_or_else(|| panic!("{} is not a main-face control of the live editor", c.id));
        assert_eq!(c.surface, live.surface, "{} surface", c.id);
        assert_eq!(c.kind, live.kind, "{} kind", c.id);
        assert_eq!(c.params, live.param, "{} parameters", c.id);
        match c.class.as_str() {
            "sprite" => assert!(
                assets.atlases.contains_key(&c.asset),
                "{} uses missing atlas {}",
                c.id,
                c.asset
            ),
            "dynamic_display" | "dynamic_lamp" | "dynamic_quality_opening" | "static" => {}
            other => panic!("{} has unknown class {other}", c.id),
        }
    }
    assert_eq!(
        stage2
            .controls
            .iter()
            .filter(|c| c.class == "sprite")
            .count(),
        stage2.sprite_controls
    );
    assert_eq!(assets.manifest.controls.len(), stage2.sprite_controls);
}

#[test]
fn pneumatic_stage2_sprites_drive_real_parameters_and_editor_actions() {
    let root = repo();
    let pack = root.join("crates/ca72-panel/assets/pneumatic-works");
    let assets = Panel3DAssets::load_from_dir(&pack).expect("load Pneumatic Works pack");
    let params = Ca72Params::default();
    let ids: BTreeSet<String> = params.param_map().into_iter().map(|(id, ..)| id).collect();
    let inventory: Inventory = toml::from_str(
        &std::fs::read_to_string(root.join("design/controls.toml")).expect("controls.toml"),
    )
    .expect("parse controls.toml");
    let by_param: BTreeMap<&str, &InventoryControl> = inventory
        .controls
        .iter()
        .flat_map(|c| c.param.iter().map(move |p| (p.as_str(), c)))
        .collect();
    let by_id: BTreeMap<&str, &InventoryControl> = inventory
        .controls
        .iter()
        .map(|c| (c.id.as_str(), c))
        .collect();

    let mut operated = 0;
    for c in &assets.manifest.controls {
        if let Some(live) = by_param.get(c.param.as_str()) {
            assert!(
                ids.contains(&c.param),
                "{} is not a plug-in parameter",
                c.param
            );
            assert!(MAIN_SURFACES.contains(&live.surface.as_str()));
            operated += 1;
        } else {
            // Editor actions (rail and standalone buttons) and the OVERLOAD meter have no parameter.
            let live = by_id
                .get(c.param.as_str())
                .unwrap_or_else(|| panic!("{} is neither a parameter nor a control", c.param));
            assert!(
                live.param.is_empty(),
                "{} should name its parameter",
                c.param
            );
            assert!(matches!(live.kind.as_str(), "button" | "gauge"));
        }
        let hit = DragController::hit_test(&assets.manifest, c.pos[0], c.pos[1]);
        if c.kind == "meter" {
            assert_ne!(
                hit.map(|i| &assets.manifest.controls[i].param),
                Some(&c.param)
            );
        } else {
            let i = hit.unwrap_or_else(|| panic!("hit test missed {}", c.param));
            assert_eq!(
                assets.manifest.controls[i].param, c.param,
                "hit at {}",
                c.param
            );
        }
    }
    assert_eq!(operated, 49, "upper-face parameter controls");
}
