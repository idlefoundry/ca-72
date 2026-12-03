//! Stage 2 cross-crate verification linking CA-72 Marble Run's 4K 3D sprite pack (`manifest.json`
//! + `stage2-manifest.json`) to the live `ca72-plugin` editor arrangement & parameter inventory.

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use ca72_panel::panel3d::{DragController, Panel3DAssets};
use ca72_panel::{Layout, Lettering, Look, Target, fonts::Fonts, interact};
use serde::Deserialize;

#[derive(Debug, Deserialize)]
struct Stage2Manifest {
    format: String,
    theme: String,
    projection: String,
    width_px: u32,
    px_per_unit: f64,
    y_top_u: f64,
    total_controls: usize,
    upper_moving_controls: usize,
    backdrops: BTreeMap<String, BackdropEntry>,
    atlases: BTreeMap<String, serde_json::Value>,
    controls: Vec<Stage2Control>,
}

#[derive(Debug, Deserialize)]
struct BackdropEntry {
    w: u32,
    h: u32,
    moving_controls_baked: u32,
    lit_lamps_baked: u32,
    dynamic_text_baked: u32,
}

#[derive(Debug, Deserialize)]
struct Stage2Control {
    id: String,
    surface: String,
    kind: String,
    asset: String,
    pos_u: [f64; 2],
    pos_px: [f64; 2],
}

#[test]
fn marble_run_stage2_manifest_matches_live_arrangement_and_all_449_controls() {
    let repo_root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    let pack_dir = repo_root.join("crates/ca72-panel/assets/marble-run");
    let design_pack = repo_root.join("design/pack");

    let assets = Panel3DAssets::load_from_dir(&pack_dir).expect("load Marble Run 3D assets");
    let s2_text = std::fs::read_to_string(pack_dir.join("stage2-manifest.json"))
        .expect("read stage2-manifest");
    let s2: Stage2Manifest = serde_json::from_str(&s2_text).expect("parse stage2-manifest");

    assert_eq!(s2.format, "ca72-marble-run-stage2-v1");
    assert_eq!(s2.theme, "marble-run");
    assert_eq!(s2.projection, "flat-orthographic-0deg");
    assert_eq!(s2.width_px, 3840);
    assert_eq!(s2.total_controls, 449);
    assert_eq!(s2.controls.len(), 449);
    assert_eq!(s2.upper_moving_controls, 49);
    assert_eq!(s2.backdrops.len(), 8);
    assert_eq!(s2.atlases.len(), 18);

    for (name, bd) in &s2.backdrops {
        assert_eq!(bd.w, 3840, "backdrop {name} must be native 4K wide");
        assert!(bd.h > 300, "backdrop {name} height invalid");
        assert_eq!(
            bd.moving_controls_baked, 0,
            "backdrop {name} must bake 0 moving controls"
        );
        assert_eq!(
            bd.lit_lamps_baked, 0,
            "backdrop {name} must bake 0 lit lamps"
        );
        assert_eq!(
            bd.dynamic_text_baked, 0,
            "backdrop {name} must bake 0 dynamic text"
        );
    }

    // Verify unique IDs and valid asset mapping across all 449 controls
    let mut ids = BTreeSet::new();
    for c in &s2.controls {
        assert!(
            ids.insert(c.id.as_str()),
            "duplicate Stage 2 control id {}",
            c.id
        );
        assert!(!c.surface.is_empty(), "empty surface for {}", c.id);
        assert!(!c.kind.is_empty(), "empty kind for {}", c.id);
        if !c.asset.starts_with("dynamic_") && !c.asset.starts_with("static_") {
            assert!(
                assets.atlases.contains_key(&c.asset),
                "control {} references unknown atlas {}",
                c.id,
                c.asset
            );
        }
        let expected_px = c.pos_u[0] * s2.px_per_unit;
        let expected_py = (c.pos_u[1] - s2.y_top_u) * s2.px_per_unit;
        assert!(
            (c.pos_px[0] - expected_px).abs() < 0.05 && (c.pos_px[1] - expected_py).abs() < 0.05,
            "control {} pixel coordinate mismatch: {:?} vs ({expected_px:.2}, {expected_py:.2})",
            c.id,
            c.pos_px
        );
    }

    // Cross-verify every upper 3D control in manifest.json hits the live Marble Run Arrangement!
    let look = Look::open(&design_pack).unwrap_or_else(|e| panic!("open Marble Run pack: {e}"));
    let arrangement = &look.arrangement;
    let letters = Layout::measure_in(&Fonts::default(), Lettering::Standard, arrangement);

    for ctrl in &assets.manifest.controls {
        let ux = f64::from(ctrl.pos[0]) / s2.px_per_unit;
        let uy = f64::from(ctrl.pos[1]) / s2.px_per_unit + s2.y_top_u;
        let hit_3d = DragController::hit_test(&assets.manifest, ctrl.pos[0], ctrl.pos[1]);
        assert!(hit_3d.is_some(), "3D hit_test missed {}", ctrl.param);

        if ctrl.param == "power" {
            assert_eq!(
                interact::hit(&letters, arrangement, ux, uy),
                Some(Target::Power),
                "power coordinate mismatch with live Arrangement"
            );
        } else {
            let target = interact::hit(&letters, arrangement, ux, uy);
            match target {
                Some(Target::Control(i)) => {
                    assert_eq!(
                        arrangement.controls[i].param, ctrl.param,
                        "3D control {} at ({ux:.1}, {uy:.1}) hit wrong live control {}",
                        ctrl.param, arrangement.controls[i].param
                    );
                }
                other => {
                    panic!(
                        "3D control {} at ({ux:.1}, {uy:.1}) did not hit a live Arrangement control (got {other:?})",
                        ctrl.param
                    );
                }
            }
        }
    }
}
