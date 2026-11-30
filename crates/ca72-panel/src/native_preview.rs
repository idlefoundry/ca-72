//! Native Cycles artwork used by the dedicated editor preview.

use crate::art;
use crate::controls::{Control, Kind};
use crate::panel3d::{Panel3DAssets, render_knob_smooth};
use crate::render::{Scene, WAVEFORMS};
use resvg::tiny_skia::{IntRect, Pixmap, PixmapPaint, Transform};

#[derive(Clone, Copy, PartialEq)]
pub struct Pose {
    sprite: usize,
    value: f32,
    centre: Option<(f64, f64)>,
    size: f32,
}

pub struct Hardware {
    assets: Panel3DAssets,
    macro_face: Pixmap,
    dial_backing: Pixmap,
}

impl Hardware {
    pub fn load(dir: &std::path::Path) -> Result<Self, String> {
        let assets = Panel3DAssets::load_from_dir(dir)?;
        if assets.manifest.face.w != 3840 || assets.manifest.face.h != 2193 {
            return Err("expected a native 3840 × 2193 CA-72 cabinet".into());
        }
        let backing = |name: &str| {
            let pixmap = Pixmap::load_png(dir.join(name))
                .map_err(|error| format!("load native {name}: {error}"))?;
            if (pixmap.width(), pixmap.height()) != (assets.face.width(), assets.face.height()) {
                return Err(format!("{name} does not match the cabinet"));
            }
            Ok(pixmap)
        };
        let macro_face = backing("macro-face.png")?;
        let dial_backing = backing("dial-backing.png")?;
        Ok(Self {
            assets,
            macro_face,
            dial_backing,
        })
    }

    pub fn surface(&self, width: u32, height: u32) -> Pixmap {
        Self::scale_face(&self.assets.face, width, height)
    }

    pub fn macro_surface(&self, width: u32, height: u32) -> Pixmap {
        Self::scale_face(&self.macro_face, width, height)
    }

    pub fn dial_surface(&self, width: u32, height: u32) -> Pixmap {
        Self::scale_face(&self.dial_backing, width, height)
    }

    fn scale_face(face: &Pixmap, width: u32, height: u32) -> Pixmap {
        let factor = width as f32 / face.width() as f32;
        let mut surface = Pixmap::new(width, height).expect("native preview area");
        let transform = Transform::from_scale(factor, factor);
        surface.draw_pixmap(
            0,
            0,
            face.as_ref(),
            &PixmapPaint {
                quality: resvg::tiny_skia::FilterQuality::Bilinear,
                ..PixmapPaint::default()
            },
            transform,
            None,
        );
        surface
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

pub fn lamp_ink(at: (f64, f64), level: f64) -> art::Layer {
    let level = level.clamp(0.0, 1.0);
    if level < 0.003 {
        return art::Layer::default();
    }
    art::Layer {
        origin: at,
        bounds: [-17.0, -17.0, 17.0, 17.0],
        body: format!(
            "<defs><radialGradient id='jewel' color-interpolation='linearRGB'><stop stop-color='#ffe0a0'/><stop offset='.38' stop-color='#ff8c3a'/><stop offset='1' stop-color='#eb6731' stop-opacity='0'/></radialGradient></defs><circle r='16' opacity='{level}' fill='url(#jewel)'/>"
        ),
        ..art::Layer::default()
    }
}
