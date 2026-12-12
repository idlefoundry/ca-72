//! The Stage 2 native-4K 3D themes in the editor (`crate::stage2`): chosen from the settings'
//! menu, drawn by the editor's own `draw`, resized, switched live, kept across a reopen, and
//! every control drawn on the face found by the pointer where it is drawn.
//!
//! The packs are in the source tree (`crates/ca72-panel/assets/<pack>`). A pack that is missing
//! FAILS these tests, unless `REQUIRE_CA72_STAGE2_PACKS=0` is set, when the missing pack is
//! skipped and says so on stderr (and its counts are not reported).

use super::*;
use crate::stage2::{Hit, Layer, Theme};

/// The themes present; a missing one fails the test unless `REQUIRE_CA72_STAGE2_PACKS=0`.
fn themes() -> Vec<Theme> {
    let required = std::env::var("REQUIRE_CA72_STAGE2_PACKS").map_or(true, |v| v != "0");
    Theme::ALL
        .into_iter()
        .filter(|t| {
            let found = t.dir().is_some();
            if !found {
                assert!(
                    !required,
                    "Stage 2 pack {} missing (looked in {:?}); set REQUIRE_CA72_STAGE2_PACKS=0 to skip",
                    t.id(),
                    t.candidates()
                );
                eprintln!("SKIPPED: Stage 2 pack {} missing", t.id());
            }
            found
        })
        .collect()
}

fn listing<T>(f: impl FnOnce() -> T) -> T {
    TEST_STAGE2_MENU.with(|c| c.set(true));
    let out = f();
    TEST_STAGE2_MENU.with(|c| c.set(false));
    out
}

/// `theme` chosen from the settings key's menu, as a player chooses it.
fn choose(e: &mut Editing, theme: Theme) {
    let key = on_strip(e, strip_at(StripTarget::Bar(BarTarget::Settings)));
    click(e, key);
    menu_item(e, theme.menu_name());
}

fn choose_label(e: &mut Editing, label: &str) {
    let key = on_strip(e, strip_at(StripTarget::Bar(BarTarget::Settings)));
    click(e, key);
    menu_item(e, label);
}

/// The frame's rows the face covers, as `[x0, y0, x1, y1]` pixels.
fn face_rect(e: &Editing) -> [usize; 4] {
    let layer = e.stage2.as_ref().expect("a theme");
    let s = layer.scaled().expect("scaled");
    let top = (-e.renderer.top_px()).max(0) as usize;
    let frame = e.composed.as_ref().expect("a frame");
    let left = layer.left_px(frame.width()).max(0) as usize;
    [
        left,
        top,
        (left + s.width() as usize).min(frame.width() as usize),
        (top + s.height() as usize).min(frame.height() as usize),
    ]
}

fn region(frame: &ca72_panel::Pixmap, r: [usize; 4]) -> Vec<u8> {
    let w = frame.width() as usize;
    let mut out = Vec::with_capacity((r[2] - r[0]) * (r[3] - r[1]) * 4);
    for y in r[1]..r[3] {
        out.extend_from_slice(&frame.data()[(y * w + r[0]) * 4..(y * w + r[2]) * 4]);
    }
    out
}

/// Luma's spread over a region (0 for a blank one).
fn spread(px: &[u8]) -> f64 {
    let n = (px.len() / 4) as f64;
    let (mut s, mut s2) = (0.0, 0.0);
    for p in px.chunks_exact(4) {
        let l = 0.299 * f64::from(p[0]) + 0.587 * f64::from(p[1]) + 0.114 * f64::from(p[2]);
        s += l;
        s2 += l * l;
    }
    (s2 / n - (s / n).powi(2)).max(0.0).sqrt()
}

#[derive(serde::Deserialize)]
struct Audit {
    seam_limit_srgb: f64,
    max_seam_ring_delta_srgb: f64,
    all_seams_within_limit: bool,
}

/// 1. Each theme chosen from the menu loads and is drawn by the editor's `draw`: the frame its
/// size, the face's part not blank and exactly the theme's scaled face, nothing missing from the
/// pack, its seam audit within its own limit, and not one parameter set.
#[test]
fn stage2_themes_load_and_draw_in_the_live_editor() {
    for theme in themes() {
        listing(|| {
            let (mut e, host, _) = editing();
            e.fit(1.0, 1554, 1554);
            e.draw();
            host.take();
            choose(&mut e, theme);
            assert_eq!(
                e.settings.stage2,
                Some(theme),
                "{theme:?} kept in the settings"
            );
            assert_eq!(
                e.stage2.as_ref().map(|l| l.theme),
                Some(theme),
                "{theme:?} loaded"
            );
            assert!(e.draw(), "{theme:?}: drawn");
            let frame = e.composed.as_ref().expect("a frame");
            assert_eq!(
                (frame.width(), frame.height()),
                (e.physical_width, e.physical_height())
            );
            let r = face_rect(&e);
            let shown = region(frame, r);
            let scaled = e.stage2.as_ref().and_then(Layer::scaled).expect("scaled");
            assert!(scaled.width() <= 1554 && scaled.width() > 1000);
            assert_eq!(
                shown,
                region(scaled, [0, 0, r[2] - r[0], r[3] - r[1]]),
                "{theme:?}: the frame shows the theme's face"
            );
            let sd = spread(&shown);
            if let Some(out) = std::env::var_os("CA72_STAGE2_PNG") {
                let out = std::path::PathBuf::from(out).join(format!("{}-editor.png", theme.id()));
                frame.save_png(&out).expect("png written");
            }
            assert!(
                sd > 8.0,
                "{theme:?}: face looks blank (luma spread {sd:.1})"
            );
            let dir = theme.dir().expect("found");
            // (Each pack's audit as it records it: Pneumatic Works a seam limit, Marble Run
            // its atlases' border alpha.)
            let audit: serde_json::Value = serde_json::from_str(
                &std::fs::read_to_string(dir.join("seam-audit.json")).expect("seam-audit.json"),
            )
            .expect("an audit");
            let seam = if let Ok(a) = serde_json::from_value::<Audit>(audit.clone()) {
                assert!(a.all_seams_within_limit, "{theme:?}");
                assert!(a.max_seam_ring_delta_srgb <= a.seam_limit_srgb, "{theme:?}");
                format!(
                    "seam max {:.2} <= {:.2}",
                    a.max_seam_ring_delta_srgb, a.seam_limit_srgb
                )
            } else {
                let border = audit["global_border_max_alpha"].as_u64();
                assert_eq!(border, Some(0), "{theme:?}: atlas border alpha");
                "atlas border alpha 0".to_owned()
            };
            assert!(host.take().is_empty(), "{theme:?}: a look set a parameter");
            eprintln!(
                "STAGE2 LOAD {}: frame {}x{}, face {}..{} x {}..{}, luma spread {sd:.1}, {seam}",
                theme.id(),
                frame.width(),
                frame.height(),
                r[0],
                r[2],
                r[1],
                r[3],
            );
        });
    }
}

/// A theme that cannot be read (here, a folder with a corrupt face) leaves the built-in look
/// drawn, and no panic.
#[test]
fn a_corrupt_stage2_pack_falls_back_to_the_built_in_look() {
    let dir = tempfile::tempdir().expect("a folder");
    std::fs::write(
        dir.path().join("manifest.json"),
        r#"{"format":"x","projection":"y","face":{"file":"face-3d.png","w":10,"h":10,"px_per_m":1,"px_per_unit":1,"faceplate_rect_px":[0,0,10,10]},"sprites":{},"controls":[],"lamps":[]}"#,
    )
    .expect("written");
    std::fs::write(dir.path().join("face-3d.png"), b"not a png").expect("written");
    assert!(Layer::load_from(Theme::PneumaticWorks, dir.path()).is_err());
    assert!(Layer::load_from(Theme::PneumaticWorks, &dir.path().join("nowhere")).is_err());
    let (mut e, host, _) = editing();
    // SAFETY-free: a test's environment, read by `Theme::candidates` alone.
    let before = e.renderer.look().id.clone();
    e.stage2 = Layer::load_from(Theme::PneumaticWorks, dir.path()).ok();
    assert!(e.stage2.is_none());
    assert!(e.draw());
    assert_eq!(e.renderer.look().id, before);
    assert!(host.take().is_empty());
}

/// 2. Open, resize across scales and widths, switch theme live, close and reopen: the face at
/// every size is exactly a fresh render's at that size, switching away draws the built-in panel
/// again and back the theme, the theme is kept in the settings' file and drawn again as the
/// editor reopens, and no parameter is ever set.
#[test]
fn stage2_theme_survives_resizes_switching_and_reopening() {
    for theme in themes() {
        listing(|| {
            let dir = tempfile::tempdir().expect("settings folder");
            let path = dir.path().join("CA-72/settings.toml");
            let (mut e, host, params) = editing();
            e.settings_file = Some(path.clone());
            let fields = params.serialize_fields();
            e.fit(1.0, 1380, 1380);
            e.draw();
            choose(&mut e, theme);
            let mut fresh = Layer::load(theme).expect("fresh");
            let mut at_1380 = None;
            for (dpr, width) in [
                (1.0, 860),
                (1.0, 1380),
                (1.5, 1380),
                (2.0, 1554),
                (1.0, 3108),
            ] {
                let physical = (f64::from(width) * dpr).round() as u32;
                e.fit(dpr, width, physical);
                e.draw();
                let frame = e.composed.as_ref().expect("a frame");
                assert_eq!(frame.width(), physical, "{theme:?} {dpr} {width}");
                let r = face_rect(&e);
                let shown = region(frame, r);
                // The same state, rendered from nothing at this size.
                fresh.state = e.stage2.as_ref().expect("theme").state.clone();
                fresh.render(physical);
                let want = region(
                    fresh.scaled().expect("scaled"),
                    [0, 0, r[2] - r[0], r[3] - r[1]],
                );
                assert!(
                    shown == want,
                    "{theme:?} at {dpr}x {width}: the frame is not a fresh render's"
                );
                if (dpr, width) == (1.0, 1380) {
                    at_1380 = Some(shown);
                }
                eprintln!(
                    "STAGE2 RESIZE {} dpr {dpr} width {width}: {}x{} identical to fresh render",
                    theme.id(),
                    frame.width(),
                    frame.height()
                );
            }
            e.fit(1.0, 1380, 1380);
            e.draw();
            let with_theme = region(e.composed.as_ref().expect("frame"), face_rect(&e));
            let r = face_rect(&e);
            // Switched away live: the built-in panel drawn there again.
            choose_label(&mut e, "REALISTIC");
            assert!(e.stage2.is_none());
            assert_eq!(e.settings.stage2, None);
            e.draw();
            let built_in = region(e.composed.as_ref().expect("frame"), r);
            assert_ne!(
                built_in, with_theme,
                "{theme:?}: switching away changed nothing"
            );
            // And back.
            choose(&mut e, theme);
            e.draw();
            assert_eq!(
                region(e.composed.as_ref().expect("frame"), r),
                with_theme,
                "{theme:?}: back again"
            );
            assert!(host.take().is_empty(), "{theme:?}: a parameter was set");
            assert_eq!(params.serialize_fields(), fields);
            drop(e);
            // Reopened: the settings' file read, the theme drawn again as it was.
            let kept = Settings::read(&path);
            assert_eq!(kept.stage2, Some(theme), "kept in settings.toml");
            let (mut again, host, _) = editing();
            again.settings = kept;
            again.settings_file = Some(path.clone());
            again.stage2_from_settings();
            again.fit(1.0, 1380, 1380);
            again.draw();
            assert_eq!(again.stage2.as_ref().map(|l| l.theme), Some(theme));
            let reopened = region(again.composed.as_ref().expect("frame"), face_rect(&again));
            assert!(
                Some(&reopened) == at_1380.as_ref(),
                "{theme:?}: reopened frame differs"
            );
            assert!(host.take().is_empty());
            eprintln!("STAGE2 REOPEN {}: theme kept, frame identical", theme.id());
        });
    }
}

/// 3. Every control drawn on the face: its value moved (in the editor's scene, as the host would
/// have it: the tests' host applies nothing) changes the frame inside the manifest's hit area;
/// the editor's own hit test at that area's centre finds the control; pressing there (a click,
/// or a drag for a knob) operates a parameter through the host. Counts on stderr.
#[test]
fn stage2_hit_targets_match_what_is_drawn() {
    for theme in themes() {
        let (mut e, host, params) = editing();
        let width = 1920;
        e.fit(1.0, width, width);
        e.draw();
        e.set_stage2(Some(theme));
        e.draw();
        host.take();
        let ids: std::collections::HashMap<ParamPtr, String> = params
            .param_map()
            .into_iter()
            .map(|(id, ptr, _)| (ptr, id))
            .collect();
        let manifest = e.stage2.as_ref().expect("theme").manifest().clone();
        let face_w = manifest.face.w as f64;
        let px_per_face = f64::from(
            e.stage2
                .as_ref()
                .and_then(Layer::scaled)
                .expect("scaled")
                .width(),
        ) / face_w;
        let crop = f64::from(e.stage2.as_ref().expect("theme").crop_h());
        let (mut checked, mut dead, mut out_of_bounds, mut operated, mut id_match) =
            (0, Vec::new(), Vec::new(), 0, 0);
        let mut shown_only = Vec::new();
        let mut inert = Vec::new();
        for (i, c) in manifest.controls.iter().enumerate() {
            let target = e.stage2.as_ref().expect("theme").control_of(i);
            let Some(target) = target else {
                shown_only.push(c.param.clone());
                continue;
            };
            checked += 1;
            // The hit area, in face pixels.
            let (hw, hh) = match (c.hit_r, c.hit_w, c.hit_h) {
                (Some(r), _, _) => (r, r),
                (_, Some(w), Some(h)) => (w / 2.0, h / 2.0),
                (_, Some(w), None) => (w / 2.0, w / 2.0),
                _ => (0.0, 0.0),
            };
            let hit = [
                f64::from(c.pos[0] - hw),
                f64::from(c.pos[1] - hh),
                f64::from(c.pos[0] + hw),
                f64::from(c.pos[1] + hh),
            ];
            if hit[1] < 0.0 || hit[3] > crop || hit[0] < 0.0 || hit[2] > face_w {
                out_of_bounds.push(c.param.clone());
            }
            // Its value moved: where the frame changed.
            let layer = e.stage2.as_mut().expect("theme");
            let before = layer.scaled().expect("scaled").clone();
            let was = layer.state.clone();
            let mut scene = e.scene.clone();
            let flip = |v: f64| if v >= 0.5 { 0.0 } else { 1.0 };
            match target {
                Target::Control(n) => scene.values[n] = flip(scene.values[n]),
                Target::Power => scene.power = !scene.power,
                _ => {}
            }
            layer.sync(&scene);
            layer.render(width);
            let after = layer.scaled().expect("scaled").clone();
            layer.state = was;
            layer.sync(&e.scene);
            layer.render(width);
            let (bw, bh) = (before.width() as usize, before.height() as usize);
            let mut bbox: Option<[usize; 4]> = None;
            for y in 0..bh {
                for x in 0..bw {
                    let o = (y * bw + x) * 4;
                    if before.data()[o..o + 4] != after.data()[o..o + 4] {
                        bbox = Some(match bbox {
                            None => [x, y, x + 1, y + 1],
                            Some(b) => [b[0].min(x), b[1].min(y), b[2].max(x + 1), b[3].max(y + 1)],
                        });
                    }
                }
            }
            let hit_px = hit.map(|v| v * px_per_face);
            let overlaps = bbox.is_some_and(|b| {
                (b[0] as f64) < hit_px[2]
                    && (b[2] as f64) > hit_px[0]
                    && (b[1] as f64) < hit_px[3]
                    && (b[3] as f64) > hit_px[1]
            });
            // The editor's hit test at the hit area's centre.
            let (dx, dy) = e.stage2.as_ref().expect("theme").to_drawing(c.pos);
            let found = e.hit(dx, dy);
            let resolves = found == Some(target);
            // (A TIMED or MOD key away from where it works is off the panel by design: R-OSC-TIMED,
            // R-CONTINUOUS-WAVE. The face still draws it; the pointer rightly finds nothing.)
            if let Target::Control(n) = target
                && found.is_none()
                && e.off_panel(n)
            {
                inert.push(c.param.clone());
                continue;
            }
            if !(overlaps && resolves) {
                dead.push(format!(
                    "{} (changed {:?}, hit area {:?}, found {:?})",
                    c.param,
                    bbox,
                    hit_px.map(|v| v.round() as i64),
                    found
                ));
                continue;
            }
            // Pressed there: a knob dragged up, anything else clicked.
            let p = at(&e, (dx, dy));
            if c.kind == "knob" {
                // (Away from the end it is at.)
                let up = match target {
                    Target::Control(n) => e.scene.values[n] < 0.5,
                    _ => true,
                };
                let dy = if up { -40.0 } else { 40.0 };
                go(&mut e, p);
                e.mouse(MouseEvent::ButtonPressed {
                    button: MouseButton::Left,
                    modifiers: Modifiers::empty(),
                });
                go(
                    &mut e,
                    Point {
                        x: p.x,
                        y: p.y + dy,
                    },
                );
                e.mouse(MouseEvent::ButtonReleased {
                    button: MouseButton::Left,
                    modifiers: Modifiers::empty(),
                });
            } else {
                click(&mut e, p);
            }
            let calls = host.take();
            let sets: Vec<&str> = calls
                .iter()
                .filter_map(|c| match c {
                    Call::Set(p, _) => ids.get(p).map(String::as_str),
                    _ => None,
                })
                .collect();
            if !sets.is_empty() {
                operated += 1;
                if sets.contains(&c.param.as_str()) {
                    id_match += 1;
                }
            } else {
                dead.push(format!("{} (pressed: no parameter set)", c.param));
            }
            e.draw();
        }
        eprintln!(
            "STAGE2 HIT {}: controls on face {}, checked {checked}, operated {operated} \
             (param id matched {id_match}), dead hitboxes {}, out-of-bounds hits {}, \
             off the panel by design now (TIMED/MOD keys) {},              shown only (rail/standalone/meter, not operated from the face) {}",
            theme.id(),
            manifest.controls.len(),
            dead.len(),
            out_of_bounds.len(),
            inert.len(),
            shown_only.len()
        );
        eprintln!("  OFF PANEL NOW {inert:?}");
        for d in &dead {
            eprintln!("  DEAD {d}");
        }
        for o in &out_of_bounds {
            eprintln!("  OUT OF BOUNDS {o}");
        }
        eprintln!("  SHOWN ONLY {shown_only:?}");
        assert!(checked > 0);
        assert!(
            dead.is_empty() && out_of_bounds.is_empty(),
            "{theme:?}: {} dead, {} out of bounds",
            dead.len(),
            out_of_bounds.len()
        );
        // (A miss on the face finds nothing under it: not the built-in panel's control.)
        assert_eq!(e.stage2.as_ref().expect("theme").hit(3.0, 3.0), Hit::Miss);
    }
}
