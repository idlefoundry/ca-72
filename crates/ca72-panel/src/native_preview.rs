//! Native Cycles artwork used by the dedicated editor preview.

use crate::art;
use crate::controls::{Control, Kind};
use crate::panel3d::{FaceRect, LampSpec, Panel3DAssets, render_knob_smooth, render_lamp_linear};
use crate::render::{Scene, WAVEFORMS};
use resvg::tiny_skia::{IntRect, Pixmap, PixmapPaint, Transform};
use std::collections::BTreeSet;

#[derive(Clone, Copy, PartialEq)]
pub struct Pose {
    sprite: usize,
    value: f32,
    centre: Option<(f64, f64)>,
    size: f32,
}

pub struct Hardware {
    assets: Panel3DAssets,
    cloth: Pixmap,
    macro_face: Option<Pixmap>,
}

impl Hardware {
    pub fn load(dir: &std::path::Path) -> Result<Self, String> {
        let assets = Panel3DAssets::load_from_dir(dir)?;
        verify_atlases(&assets)?;
        let cloth = Pixmap::load_png(dir.join("loom.png")).map_err(|error| error.to_string())?;
        if (cloth.width(), cloth.height()) != (assets.face.width(), assets.face.height()) {
            return Err("the modulation loom has another scale than the cabinet".into());
        }
        let macro_path = dir.join("macro-face.png");
        let macro_face = if macro_path.is_file() {
            let face = Pixmap::load_png(macro_path).map_err(|error| error.to_string())?;
            if (face.width(), face.height()) != (assets.face.width(), assets.face.height()) {
                return Err("the macro substrate has another scale than the cabinet".into());
            }
            Some(face)
        } else {
            None
        };
        Ok(Self {
            assets,
            cloth,
            macro_face,
        })
    }

    pub fn surface(&self, width: u32, height: u32) -> Pixmap {
        let face = &self.assets.face;
        let factor = width as f32 / face.width() as f32;
        let mut surface = Pixmap::new(width, height).expect("native preview area");
        let transform = Transform::from_scale(factor, factor);
        for layer in [face, &self.cloth] {
            surface.draw_pixmap(
                0,
                0,
                layer.as_ref(),
                &PixmapPaint {
                    quality: resvg::tiny_skia::FilterQuality::Bilinear,
                    ..PixmapPaint::default()
                },
                transform,
                None,
            );
        }
        surface
    }

    pub(crate) fn macro_substrate(&self, width: u32, rect: [i32; 4]) -> Option<Pixmap> {
        let face = self.macro_face.as_ref()?;
        let [l, t, r, b] = rect;
        let mut plate = Pixmap::new((r - l).try_into().ok()?, (b - t).try_into().ok()?)?;
        let scale = width as f32 / face.width() as f32;
        plate.draw_pixmap(
            0,
            0,
            face.as_ref(),
            &PixmapPaint {
                quality: resvg::tiny_skia::FilterQuality::Bilinear,
                ..PixmapPaint::default()
            },
            Transform::from_row(scale, 0., 0., scale, -l as f32, -t as f32),
            None,
        );
        Some(plate)
    }

    fn registered(&self, id: &str, value: f32) -> Option<Pose> {
        let sprite = self
            .assets
            .manifest
            .controls
            .iter()
            .position(|sprite| sprite.param == id)?;
        Some(Pose {
            sprite,
            value,
            centre: None,
            size: 1.0,
        })
    }

    pub fn pose(&self, control: &Control, index: usize, scene: &Scene) -> Option<Pose> {
        // MOD and TIMED also carry dynamic source glyphs. Their layered renderer owns them.
        if control.place.drawn_apart() || control.kind == Kind::Key {
            return None;
        }
        if WAVEFORMS
            .iter()
            .enumerate()
            .any(|(osc, name)| *name == control.param && scene.shape[osc].continuous)
        {
            return None;
        }
        let value = match control.kind {
            Kind::Wheel { detent, .. } => art::wheel_shown(
                detent,
                scene.values[index],
                if detent { scene.midi.0 } else { scene.midi.1 },
            ),
            Kind::Selector(legends) => {
                let places = legends.places();
                let first = *places.start() as f64;
                let last = *places.end() as f64;
                // FILTER MODE and POLES occupy the middle four of the editor's six positions.
                // A four-frame atlas indexes those actual detents consecutively.
                ((5.0 * scene.values[index] - first) / (last - first)).clamp(0.0, 1.0)
            }
            _ => scene.values[index],
        } as f32;
        self.registered(control.param, value)
            .or_else(|| self.lower_part(control, value))
    }

    // The lower editor's own controls share the upper parts' foundry bodies. Placement and input
    // continue to come from the editor, which also supplies detents and timed values.
    pub fn lower_part(&self, control: &Control, value: f32) -> Option<Pose> {
        use crate::controls::Place;
        if control.place == Place::Panel {
            return None;
        }
        let (name, mut value) = match control.kind {
            Kind::Knob { dial, .. } => {
                let value = if let Some(steps) = dial.steps() {
                    (value.clamp(0.0, 1.0) * steps as f32).round() / steps as f32
                } else {
                    value
                };
                ("tune", value)
            }
            Kind::Selector(_) => ("osc1_waveform", value),
            _ => return None,
        };
        value = value.clamp(0.0, 1.0);
        let [left, _, right, _] = art::bounds(&control.kind);
        let size = if name == "tune" {
            (right - left) / 124.0
        } else {
            (right - left) / 120.0
        };
        Some(Pose {
            centre: Some(control.centre()),
            size: size as f32,
            ..self.registered(name, value)?
        })
    }

    pub fn power(&self, on: bool) -> Option<Pose> {
        self.registered("power", if on { 1.0 } else { 0.0 })
    }

    pub fn key(
        &self,
        relative: usize,
        held: bool,
        scale: f64,
        top: i32,
    ) -> Option<(i32, i32, Pixmap)> {
        let ident = format!("key/{}", relative + 1);
        self.paint(
            self.registered(&ident, if held { 1.0 } else { 0.0 })?,
            scale,
            top,
        )
    }

    pub fn paint(&self, pose: Pose, scale: f64, top: i32) -> Option<(i32, i32, Pixmap)> {
        let c = &self.assets.manifest.controls[pose.sprite];
        let sprite = self.assets.manifest.sprites.get(&c.sprite)?;
        let atlas = self.assets.atlases.get(&c.sprite)?;
        let part = if c.kind == "knob" {
            render_knob_smooth(atlas, sprite, pose.value, 1.0)?
        } else {
            let frame = (pose.value.clamp(0.0, 1.0) * (sprite.frames - 1) as f32).round() as u32;
            atlas.clone_rect(IntRect::from_xywh(
                ((frame % sprite.cols) * sprite.cell_w) as i32,
                ((frame / sprite.cols) * sprite.cell_h) as i32,
                sprite.cell_w,
                sprite.cell_h,
            )?)?
        };
        let ratio = (scale * art::W / f64::from(self.assets.face.width())) as f32;
        let (cx, cy) = pose
            .centre
            .map_or((c.pos[0] * ratio, c.pos[1] * ratio), |(x, y)| {
                ((x * scale) as f32, (y * scale) as f32)
            });
        let ratio = ratio * pose.size;
        let x = (cx - sprite.anchor[0] * ratio).round() as i32;
        let y = (cy - sprite.anchor[1] * ratio).round() as i32 - top;
        let part = if (ratio - 1.0).abs() < 1e-5 {
            part
        } else {
            plugin_kit_materials::resample(
                &part,
                (sprite.cell_w as f32 * ratio).round().max(1.0) as u32,
                (sprite.cell_h as f32 * ratio).round().max(1.0) as u32,
            )
        };
        Some((x, y, part))
    }
}

fn verify_atlases(assets: &Panel3DAssets) -> Result<(), String> {
    let m = &assets.manifest;
    if (m.face.w, m.face.h) != (3840, 2193)
        || (assets.face.width(), assets.face.height()) != (m.face.w, m.face.h)
    {
        return Err("expected the native 3840 × 2193 Pneumatic Works scene".into());
    }
    if m.controls.is_empty() {
        return Err("no registered native controls".into());
    }
    let mut seen = BTreeSet::new();
    for c in &m.controls {
        if !seen.insert(c.param.as_str()) {
            return Err(format!("duplicate native control {}", c.param));
        }
        let sprite = m
            .sprites
            .get(&c.sprite)
            .ok_or_else(|| format!("{} has no sprite", c.param))?;
        let atlas = assets
            .atlases
            .get(&c.sprite)
            .ok_or_else(|| format!("{} has no atlas pixels", c.param))?;
        let [ax, ay] = sprite.anchor;
        let [x, y] = c.pos;
        let extent = (
            sprite.cell_w.checked_mul(sprite.cols),
            sprite.cell_h.checked_mul(sprite.rows),
        );
        if extent != (Some(atlas.width()), Some(atlas.height()))
            || sprite.frames == 0
            || sprite
                .cols
                .checked_mul(sprite.rows)
                .is_none_or(|cells| cells < sprite.frames)
            || sprite.angles_deg.len() != sprite.frames as usize
            || !sprite
                .angles_deg
                .windows(2)
                .all(|w| w[0].is_finite() && w[1] > w[0])
            || !(0.0..sprite.cell_w as f32).contains(&ax)
            || !(0.0..sprite.cell_h as f32).contains(&ay)
            || !(0.0..m.face.w as f32).contains(&x)
            || !(0.0..m.face.h as f32).contains(&y)
            || c.steps != Some(sprite.frames as usize)
        {
            return Err(format!(
                "invalid atlas geometry or pose count for {}",
                c.param
            ));
        }
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Emission {
    Power,
    Velocity(usize, [u8; 3]),
}

pub(crate) fn power_ink(at: (f64, f64), on: bool) -> art::Layer {
    if !on {
        return art::Layer::default();
    }
    art::Layer {
        origin: at,
        emission: Some(Emission::Power),
        ..art::Layer::default()
    }
}

pub(crate) fn power_pixels(
    face: &Pixmap,
    scale: f64,
    top: i32,
    (x, y): (f64, f64),
    drive: f32,
) -> Option<(i32, i32, Pixmap)> {
    let cx = (x * scale) as f32;
    let cy = (y * scale) as f32 - top as f32;
    // The Cycles jewel's 18-unit dome sits inside a 24-unit ferrule. Match its
    // radii at the renderer's installed scale and preserve the original bezel.
    let mut lamp = LampSpec {
        id: "power_lamp".into(),
        name: "POWER".into(),
        pos: [cx, cy],
        dome_r: 18.0 * scale as f32,
        bezel_outer_r: 24.0 * scale as f32,
        color_srgb: [216, 109, 42],
        core_srgb: [255, 235, 171],
        faceted: true,
        default_drive: 0.0,
    };
    let reach = crate::panel3d::lamp_dirty_rect(&lamp);
    let rect = IntRect::from_ltrb(
        reach.x0.max(0),
        reach.y0.max(0),
        reach.x1.min(face.width() as i32),
        reach.y1.min(face.height() as i32),
    )?;
    let mut patch = face.clone_rect(rect)?;
    lamp.pos = [cx - rect.x() as f32, cy - rect.y() as f32];
    let clip = FaceRect {
        x0: 0,
        y0: 0,
        x1: patch.width() as i32,
        y1: patch.height() as i32,
    };
    render_lamp_linear(&mut patch, &lamp, drive, clip);
    Some((rect.x(), rect.y(), patch))
}

pub(crate) fn velocity_ink(lit: usize, color: [u8; 3]) -> art::Layer {
    let mut layer = crate::strip::velocity::meter(0, color);
    layer.emission = Some(Emission::Velocity(lit, color));
    layer
}

pub(crate) fn velocity_pixels(
    patch: &mut Pixmap,
    scale: f64,
    (left, top): (f64, f64),
    lit: usize,
    color: [u8; 3],
) {
    use crate::panel3d::{filmic_rolloff, lin_to_srgb, srgb_to_lin};
    let rgb = color.map(srgb_to_lin);
    for (x, y, w, h) in crate::strip::velocity::lamp_windows().take(lit) {
        let interior = 2.0;
        let l = ((x + interior) * scale - left).ceil() as u32;
        let t = ((y + interior) * scale - top).ceil() as u32;
        let r = ((x + w - interior) * scale - left).floor() as u32;
        let b = ((y + h - interior) * scale - top).floor() as u32;
        let width = patch.width() as usize;
        for py in t..b {
            let v = (f64::from(py) + 0.5 - f64::from(t)) / f64::from(b - t);
            for px in l..r {
                let u = (f64::from(px) + 0.5 - f64::from(l)) / f64::from(r - l);
                let aperture = (4.0 * v * (1.0 - v) * u * (1.0 - u) * 4.0).sqrt();
                let energy = (0.38 + 0.48 * aperture) as f32;
                let i = (py as usize * width + px as usize) * 4;
                let raw = &mut patch.data_mut()[i..i + 4];
                for (channel, light) in raw[..3].iter_mut().zip(rgb) {
                    *channel = lin_to_srgb(filmic_rolloff(srgb_to_lin(*channel) + light * energy));
                }
            }
        }
    }
}

pub fn manometer_ink(at: (f64, f64), level: f64) -> art::Layer {
    let level = level.clamp(0.0, 1.0);
    if level < 0.003 {
        return art::Layer::default();
    }
    let end = -55.0 + 110.0 * level;
    art::Layer {
        origin: at,
        bounds: [-57.0, 6.0, 57.0, 14.0],
        body: format!(
            "<path d='M -55 10 H {end}' stroke='#ba662d' stroke-width='5' stroke-linecap='round'/><path d='M -55 9 H {end}' stroke='#f6ce82' stroke-width='1.5'/>"
        ),
        ..art::Layer::default()
    }
}

#[cfg(test)]
mod review {
    use super::*;
    use crate::{Lettering, Look, Renderer};
    use std::hash::{DefaultHasher, Hash, Hasher};
    use std::io::{BufWriter, Write};
    use std::path::PathBuf;

    #[test]
    #[ignore = "checks and records every registered native pose from the exported pack"]
    fn pneumatic_native_artwork() {
        let art = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_ART").unwrap());
        let root = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_REVIEW").unwrap());
        let source_layout = PathBuf::from(std::env::var_os("CA72_PNEUMATIC_LAYOUT").unwrap());
        let mut hardware = Hardware::load(&art).expect("load the actual indexed pack");
        let controls = hardware.assets.manifest.controls.clone();
        // These are negatives on the decoded pack used by the preview's loader.
        let mut output =
            BufWriter::new(std::fs::File::create(root.join("native-pack-negative.tsv")).unwrap());
        let original = std::mem::take(&mut hardware.assets.manifest.controls);
        writeln!(
            output,
            "omitted inventory\t{}",
            verify_atlases(&hardware.assets).unwrap_err()
        )
        .unwrap();
        hardware.assets.manifest.controls = original;
        hardware.assets.manifest.controls.push(controls[0].clone());
        writeln!(
            output,
            "duplicate control\t{}",
            verify_atlases(&hardware.assets).unwrap_err()
        )
        .unwrap();
        hardware.assets.manifest.controls.pop();
        let sprite_id = controls[0].sprite.clone();
        let size = hardware.assets.manifest.sprites[&sprite_id].frames;
        hardware
            .assets
            .manifest
            .sprites
            .get_mut(&sprite_id)
            .unwrap()
            .frames = size + 1;
        writeln!(
            output,
            "invalid pose count\t{}",
            verify_atlases(&hardware.assets).unwrap_err()
        )
        .unwrap();
        hardware
            .assets
            .manifest
            .sprites
            .get_mut(&sprite_id)
            .unwrap()
            .frames = size;
        let saved = hardware.assets.atlases.remove(&sprite_id).unwrap();
        writeln!(
            output,
            "absent sprite pixels\t{}",
            verify_atlases(&hardware.assets).unwrap_err()
        )
        .unwrap();
        hardware.assets.atlases.insert(sprite_id, saved);
        verify_atlases(&hardware.assets).unwrap();

        for width in [1380, 3840] {
            let folder = root.join(width.to_string()).join("hardware");
            std::fs::create_dir_all(&folder).unwrap();
            let mut witness =
                BufWriter::new(std::fs::File::create(folder.join("poses.tsv")).unwrap());
            writeln!(
                witness,
                "element\tpose\tangle\tphysical_bounds\tcenter_pixels_changed"
            )
            .unwrap();
            let ratio = f64::from(width) / 3840.0;
            let scale = width as f64 / art::W;
            let height = (art::H * scale).round() as u32;
            let bare = hardware.surface(width, height);
            let (left, top, right, bottom) = crate::strip::macros::AREA;
            let [l, t, r, b] = [left, top, right, bottom].map(|n| (n * scale).round() as i32);
            let patch = hardware.macro_substrate(width, [l, t, r, b]).unwrap();
            let mut full = Pixmap::new(width, height).unwrap();
            full.draw_pixmap(
                0,
                0,
                hardware.macro_face.as_ref().unwrap().as_ref(),
                &PixmapPaint {
                    quality: resvg::tiny_skia::FilterQuality::Bilinear,
                    ..PixmapPaint::default()
                },
                Transform::from_scale(ratio as f32, ratio as f32),
                None,
            );
            let expected = full
                .clone_rect(IntRect::from_ltrb(l, t, r, b).unwrap())
                .unwrap();
            assert!(
                patch
                    .data()
                    .iter()
                    .zip(expected.data())
                    .all(|(a, b)| a.abs_diff(*b) <= 2),
                "macro substrate shifted at {width}"
            );
            for c in &controls {
                let spec = &hardware.assets.manifest.sprites[&c.sprite];
                let atlas = &hardware.assets.atlases[&c.sprite];
                let (cx, cy) = (
                    (f64::from(c.pos[0]) * ratio).round() as i32,
                    (f64::from(c.pos[1]) * ratio).round() as i32,
                );
                let hit = IntRect::from_xywh(cx - 2, cy - 2, 5, 5).unwrap();
                let empty = bare.clone_rect(hit).unwrap();
                let mut states = BTreeSet::new();
                for (i, angle) in spec.angles_deg.iter().enumerate() {
                    let i = i as u32;
                    let col = (i % spec.cols) * spec.cell_w;
                    let row = (i / spec.cols) * spec.cell_h;
                    for j in 0..spec.cell_w {
                        assert_eq!(
                            atlas.pixel(col + j, row).unwrap().alpha(),
                            0,
                            "{} top border",
                            c.param
                        );
                        assert_eq!(
                            atlas.pixel(col + j, row + spec.cell_h - 1).unwrap().alpha(),
                            0,
                            "{} bottom border",
                            c.param
                        );
                    }
                    for j in 0..spec.cell_h {
                        assert_eq!(
                            atlas.pixel(col, row + j).unwrap().alpha(),
                            0,
                            "{} left border",
                            c.param
                        );
                        assert_eq!(
                            atlas.pixel(col + spec.cell_w - 1, row + j).unwrap().alpha(),
                            0,
                            "{} right border",
                            c.param
                        );
                    }
                    let value = i as f32 / (spec.frames - 1).max(1) as f32;
                    let pose = hardware.registered(&c.param, value).unwrap();
                    let (x, y, part) = hardware.paint(pose, scale, 0).unwrap();
                    let r = x + part.width() as i32;
                    let b = y + part.height() as i32;
                    assert!(
                        x >= 0 && y >= 0 && r <= width as i32 && b <= height as i32,
                        "{} pose {i}",
                        c.param
                    );
                    let mut combined = empty.clone();
                    combined.draw_pixmap(
                        x - hit.x(),
                        y - hit.y(),
                        part.as_ref(),
                        &PixmapPaint::default(),
                        Transform::identity(),
                        None,
                    );
                    let delta = combined
                        .pixels()
                        .iter()
                        .zip(empty.pixels())
                        .filter(|(a, b)| a != b)
                        .count();
                    assert!(
                        delta >= 8,
                        "{} pose {i} did not cover its real centre",
                        c.param
                    );
                    let mut signature = DefaultHasher::new();
                    part.data().hash(&mut signature);
                    assert!(
                        states.insert(signature.finish()),
                        "{} pose {i} is an indistinguishable state",
                        c.param
                    );
                    writeln!(
                        witness,
                        "{}\t{i}\t{angle}\t{x},{y},{r},{b}\t{delta}",
                        c.param
                    )
                    .unwrap();
                }
            }
            // POWER has exactly two editor states. The four exposures are a calibration
            // fixture using the same linear-light path and actual Cycles unlit jewel.
            let arrangement = Look::open(&source_layout).unwrap().arrangement;
            let a = arrangement.lamp;
            let at = (art::COL + a.0, art::TOP + a.1);
            let mut brightness = Vec::new();
            for (i, level) in [0., 0.22, 0.55, 1.].into_iter().enumerate() {
                let (x, y, patch) = power_pixels(&bare, scale, 0, at, level).unwrap();
                let pixel = patch
                    .pixel(
                        (at.0 * scale).floor() as u32 - x as u32,
                        (at.1 * scale).floor() as u32 - y as u32,
                    )
                    .unwrap();
                brightness.push(
                    u32::from(pixel.red()) + u32::from(pixel.green()) + u32::from(pixel.blue()),
                );
                patch
                    .save_png(folder.join(format!("power-exposure-{i}.png")))
                    .unwrap();
            }
            assert!(brightness.windows(2).all(|w| w[0] < w[1]), "{brightness:?}");

            let look = Look::open(&source_layout)
                .unwrap()
                .with_native_assets(&art)
                .unwrap();
            let mut render = Renderer::printing(
                look,
                Lettering::Standard,
                crate::TicksTitles::Standard,
                scale,
                1.,
            );
            let velocities = crate::strip::velocity::lamp_windows()
                .map(|(x, y, w, h)| {
                    (
                        ((x + w / 2.) * scale).round() as u32,
                        ((y + h / 2.) * scale).round() as u32,
                    )
                })
                .collect::<Vec<_>>();
            let mut resting = Vec::new();
            let mut voltage =
                BufWriter::new(std::fs::File::create(folder.join("velocity.tsv")).unwrap());
            writeln!(voltage, "source_lit_segments\tchanged_segments").unwrap();
            for count in 0..=velocities.len() {
                render.render(&Scene {
                    velocity_lit: count,
                    ..Scene::default()
                });
                let frame = render.frame();
                let sample = velocities
                    .iter()
                    .map(|&(x, y)| frame.pixel(x, y).unwrap())
                    .collect::<Vec<_>>();
                if count == 0 {
                    resting.clone_from(&sample);
                }
                let changed = sample.iter().zip(&resting).filter(|(a, b)| a != b).count();
                assert_eq!(changed, count);
                writeln!(voltage, "{count}\t{changed}").unwrap();
                if matches!(count, 0 | 2 | 5 | 10) {
                    let [(l, t), ..] = velocities.as_slice() else {
                        unreachable!()
                    };
                    let (r, _) = *velocities.last().unwrap();
                    frame
                        .clone_rect(
                            IntRect::from_xywh(*l as i32 - 9, *t as i32 - 11, r - l + 18, 22)
                                .unwrap(),
                        )
                        .unwrap()
                        .save_png(folder.join(format!("velocity-{count:02}.png")))
                        .unwrap();
                }
            }
        }
    }
}
