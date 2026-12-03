//! The Stage 2 native-4K 3D theme packs in the hosted editor (CA-72 Stage 2): a Cycles-rendered
//! face and sprite atlases (`ca72_panel::panel3d`) composited over the panel's part of the
//! window, chosen with the rail's settings key under LOOK and kept in this computer's settings
//! (`settings.toml`, `stage2_theme`), never in the session or the parameters.
//!
//! Everything here runs on the editor's (GUI) thread: the packs are decoded when chosen, the
//! face composited as controls move. The audio thread never sees any of it.
//!
//! The packs are not built into the plug-in (about 30 MB of PNG each). They are read from, in
//! order: `$CA72_STAGE2_DIR/<pack>/`, the shared folder's `Skins/stage2/<pack>/`, and the
//! source tree's `crates/ca72-panel/assets/<pack>/` (present on a development machine only).
//! A pack that is missing or cannot be read leaves the built-in look drawn (never a panic) and
//! its reason in the log.

use std::path::PathBuf;

use ca72_panel::panel3d::{DragController, FaceRect, Panel3DAssets, Panel3DRenderer, Panel3DState};
use ca72_panel::{CONTROLS, Pixmap, Scene, Target, art};

/// The Stage 2 theme packs the editor knows.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Theme {
    PneumaticWorks,
    MarbleRun,
}

impl Theme {
    /// Every theme wired into the editor, in the menu's order.
    pub const ALL: [Theme; 2] = [Theme::PneumaticWorks, Theme::MarbleRun];

    /// Its id in the settings' file, and its folder's name.
    pub fn id(self) -> &'static str {
        match self {
            Theme::PneumaticWorks => "pneumatic-works",
            Theme::MarbleRun => "marble-run",
        }
    }

    /// Its name in the settings' menu.
    pub fn menu_name(self) -> &'static str {
        match self {
            Theme::PneumaticWorks => "PNEUMATIC WORKS (STAGE 2 3D)",
            Theme::MarbleRun => "MARBLE RUN (STAGE 2 3D)",
        }
    }

    pub fn of_id(id: &str) -> Option<Theme> {
        Theme::ALL.into_iter().find(|t| t.id() == id)
    }

    /// The folders it is looked for in, in order.
    pub fn candidates(self) -> Vec<PathBuf> {
        let mut dirs = Vec::new();
        if let Some(root) = std::env::var_os("CA72_STAGE2_DIR") {
            dirs.push(PathBuf::from(root).join(self.id()));
        }
        #[cfg(not(test))]
        dirs.push(
            crate::library::shared_dir()
                .join("Skins")
                .join("stage2")
                .join(self.id()),
        );
        dirs.push(
            PathBuf::from(env!("CARGO_MANIFEST_DIR"))
                .join("../ca72-panel/assets")
                .join(self.id()),
        );
        dirs
    }

    /// The first of its folders that has a manifest.
    pub fn dir(self) -> Option<PathBuf> {
        self.candidates()
            .into_iter()
            .find(|d| d.join("manifest.json").is_file())
    }
}

/// What a manifest control shows, from the editor's scene.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Source {
    /// A panel control, by its index in [`CONTROLS`].
    Control(usize),
    Power,
    Overload,
    /// Shown at rest (the rail's and the standalone's keys, which the plug-in's own strip
    /// operates; the face is cut off above them).
    Rest,
}

/// What the pointer finds in the drawing with a theme shown.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Hit {
    /// Not on the theme's face: the editor's own parts decide.
    Outside,
    /// On the face, but on no control of it.
    Miss,
    Target(Target),
}

/// A theme decoded and composited for the editor's window.
pub struct Layer {
    pub theme: Theme,
    renderer: Panel3DRenderer,
    pub state: Panel3DState,
    sources: Vec<Source>,
    /// Face rows shown (those over the panel; the rail under it stays the plug-in's own).
    crop_h: u32,
    /// Drawing units a face pixel, and the face's left edge in the drawing. A face drawn with
    /// the rail under its panel (Pneumatic Works) fills the panel's width, cut off at the
    /// panel's foot; one that is all panel (Marble Run) is fitted into the panel's height,
    /// centred, the panel's sides dark beside it.
    k: f64,
    ox: f64,
    /// The face scaled to the window's pixels, and the face's places not yet scaled into it.
    scaled: Option<Pixmap>,
    pending: Vec<FaceRect>,
    /// The scaled frame's places changed by the last [`Layer::render`] (its pixels).
    changed: Vec<[i32; 4]>,
}

impl std::fmt::Debug for Layer {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Layer")
            .field("theme", &self.theme)
            .field("crop_h", &self.crop_h)
            .finish()
    }
}

impl Layer {
    /// `theme` read from its folder and checked: every control's atlas there, the face's size
    /// what the manifest says.
    pub fn load(theme: Theme) -> Result<Layer, String> {
        let dir = theme
            .dir()
            .ok_or_else(|| format!("{}: no folder with manifest.json", theme.id()))?;
        Layer::load_from(theme, &dir)
    }

    pub fn load_from(theme: Theme, dir: &std::path::Path) -> Result<Layer, String> {
        let assets = Panel3DAssets::load_from_dir(dir)?;
        let m = &assets.manifest;
        if m.face.w == 0 || m.face.h == 0 {
            return Err("face has no size".into());
        }
        if (assets.face.width(), assets.face.height()) != (m.face.w, m.face.h) {
            return Err(format!(
                "face is {}x{}, manifest says {}x{}",
                assets.face.width(),
                assets.face.height(),
                m.face.w,
                m.face.h
            ));
        }
        for c in &m.controls {
            let Some(sp) = m.sprites.get(&c.sprite) else {
                return Err(format!("{}: sprite {} not in manifest", c.param, c.sprite));
            };
            let Some(atlas) = assets.atlases.get(&c.sprite) else {
                return Err(format!("{}: atlas {} missing", c.param, sp.file));
            };
            if atlas.width() < sp.cell_w * sp.cols || atlas.height() < sp.cell_h * sp.rows {
                return Err(format!(
                    "{}: atlas {} smaller than its cells",
                    c.param, sp.file
                ));
            }
        }
        let sources = m
            .controls
            .iter()
            .map(|c| match c.param.as_str() {
                "power" => Source::Power,
                "overload" => Source::Overload,
                // (Pneumatic Works names FILTER MODE's selector by its legend, FILTER SHAPE.)
                "filter_shape" => CONTROLS
                    .iter()
                    .position(|k| k.param == "filter_mode")
                    .map_or(Source::Rest, Source::Control),
                p => CONTROLS
                    .iter()
                    .position(|k| k.param == p)
                    .map_or(Source::Rest, Source::Control),
            })
            .collect();
        let with_rail = m.controls.iter().any(|c| c.param.starts_with("rail."));
        let width_k = art::PW / f64::from(m.face.w);
        let (k, crop_h) = if with_rail {
            (
                width_k,
                ((art::PANEL_H / width_k).floor() as u32).min(m.face.h),
            )
        } else {
            (width_k.min(art::PANEL_H / f64::from(m.face.h)), m.face.h)
        };
        let ox = ((art::PW - f64::from(m.face.w) * k) / 2.0).max(0.0);
        let state = Panel3DState::from_defaults(m);
        Ok(Layer {
            theme,
            renderer: Panel3DRenderer::new(assets),
            state,
            sources,
            crop_h,
            k,
            ox,
            scaled: None,
            pending: Vec::new(),
            changed: Vec::new(),
        })
    }

    /// Drawing units a face pixel.
    pub fn units_per_px(&self) -> f64 {
        self.k
    }

    /// A face pixel's place in the drawing.
    pub fn to_drawing(&self, [x, y]: [f32; 2]) -> (f64, f64) {
        (self.ox + f64::from(x) * self.k, f64::from(y) * self.k)
    }

    /// The face's left edge in a frame `width` pixels wide.
    pub fn left_px(&self, width: u32) -> i32 {
        (self.ox / art::PW * f64::from(width)).round() as i32
    }

    pub fn manifest(&self) -> &ca72_panel::panel3d::Manifest {
        self.renderer.manifest()
    }

    /// The face as last composited, at its own size.
    pub fn face_frame(&self) -> &Pixmap {
        self.renderer.frame()
    }

    /// The face's foot in the drawing (its top the drawing's 0).
    pub fn bottom(&self) -> f64 {
        f64::from(self.crop_h) * self.units_per_px()
    }

    /// The face's rows shown.
    pub fn crop_h(&self) -> u32 {
        self.crop_h
    }

    /// The controls' values from the editor's scene.
    pub fn sync(&mut self, scene: &Scene) {
        for (i, s) in self.sources.iter().enumerate() {
            let v = match *s {
                Source::Control(c) => scene.values[c] as f32,
                Source::Power => f32::from(u8::from(scene.power)),
                Source::Overload => scene.overload as f32,
                Source::Rest => continue,
            };
            self.state.values[i] = v.clamp(0.0, 1.0);
        }
        for (i, lamp) in self.renderer.manifest().lamps.iter().enumerate() {
            if lamp.id == "power" {
                self.state.lamp_drives[i] = if scene.power { 1.0 } else { 0.0 };
            }
        }
    }

    /// The face composited where it changed and scaled for a frame `frame_width` pixels wide
    /// (all of it at a new width): whether anything changed.
    pub fn render(&mut self, frame_width: u32) -> bool {
        self.changed.clear();
        let dirty = self.renderer.render_dirty(&self.state);
        self.pending.extend(dirty);
        let face_w = self.renderer.manifest().face.w;
        let px = f64::from(frame_width) / art::PW * self.k;
        let width = (f64::from(face_w) * px).round() as u32;
        let height = (f64::from(self.crop_h) * px).round() as u32;
        if width == 0 || height == 0 {
            return false;
        }
        let fresh = self
            .scaled
            .as_ref()
            .is_none_or(|s| (s.width(), s.height()) != (width, height));
        if fresh {
            self.scaled = Pixmap::new(width, height);
            self.pending.clear();
            self.pending.push(FaceRect {
                x0: 0,
                y0: 0,
                x1: face_w as i32,
                y1: self.crop_h as i32,
            });
        }
        if self.pending.is_empty() {
            return false;
        }
        let Some(scaled) = self.scaled.as_mut() else {
            return false;
        };
        let sx = f64::from(width) / f64::from(face_w);
        for r in std::mem::take(&mut self.pending) {
            let Some(r) = r.clamp(face_w as i32, self.crop_h as i32) else {
                continue;
            };
            let dst = [
                ((f64::from(r.x0) * sx).floor() as i32 - 1).max(0),
                ((f64::from(r.y0) * sx).floor() as i32 - 1).max(0),
                ((f64::from(r.x1) * sx).ceil() as i32 + 1).min(width as i32),
                ((f64::from(r.y1) * sx).ceil() as i32 + 1).min(height as i32),
            ];
            scale_rect(self.renderer.frame(), scaled, sx, dst);
            self.changed.push(dst);
        }
        true
    }

    /// The scaled frame's places the last [`Layer::render`] changed (its pixels).
    pub fn changed(&self) -> &[[i32; 4]] {
        &self.changed
    }

    /// The scaled face, as last rendered.
    pub fn scaled(&self) -> Option<&Pixmap> {
        self.scaled.as_ref()
    }

    /// The scaled face copied over `frame` with its top at row `top` (it may be above 0), the
    /// panel's sides beside a face narrower than it dark.
    pub fn paint(&self, frame: &mut Pixmap, top: i32) {
        let Some(src) = &self.scaled else {
            return;
        };
        let (fw, fh) = (frame.width() as usize, frame.height() as i64);
        let left = (self.left_px(frame.width()).max(0) as usize).min(fw);
        let w = (src.width() as usize).min(fw - left);
        let src_stride = src.width() as usize * 4;
        let dst_stride = fw * 4;
        let src_data = src.data();
        let dst = frame.data_mut();
        for y in 0..i64::from(src.height()) {
            let row = y + i64::from(top);
            if !(0..fh).contains(&row) {
                continue;
            }
            let s = y as usize * src_stride;
            let d = row as usize * dst_stride;
            if left > 0 {
                for px in dst[d..d + dst_stride].chunks_exact_mut(4) {
                    px.copy_from_slice(&[14, 13, 12, 255]);
                }
            }
            dst[d + left * 4..d + (left + w) * 4].copy_from_slice(&src_data[s..s + w * 4]);
        }
    }

    /// What is at (x, y) in the drawing.
    pub fn hit(&self, x: f64, y: f64) -> Hit {
        let k = self.units_per_px();
        if !(0.0..art::PW).contains(&x) || !(0.0..self.bottom()).contains(&y) {
            return Hit::Outside;
        }
        let (fx, fy) = (((x - self.ox) / k) as f32, (y / k) as f32);
        match DragController::hit_test(self.renderer.manifest(), fx, fy) {
            Some(i) => match self.sources[i] {
                Source::Control(c) => Hit::Target(Target::Control(c)),
                Source::Power => Hit::Target(Target::Power),
                Source::Overload | Source::Rest => Hit::Miss,
            },
            None => Hit::Miss,
        }
    }

    /// Where panel control `c` (by its index in [`CONTROLS`]) is drawn on the face, in the
    /// drawing, if the face has it.
    pub fn centre_of(&self, c: usize) -> Option<(f64, f64)> {
        let i = self.sources.iter().position(|s| *s == Source::Control(c))?;
        Some(self.to_drawing(self.renderer.manifest().controls[i].pos))
    }

    /// The panel control a manifest control operates, if any.
    pub fn control_of(&self, i: usize) -> Option<Target> {
        match self.sources.get(i)? {
            Source::Control(c) => Some(Target::Control(*c)),
            Source::Power => Some(Target::Power),
            _ => None,
        }
    }
}

/// `dst` (pixels of `to`: left, top, right, bottom) filled from `from` scaled by `sx`
/// (bilinear, premultiplied RGBA).
fn scale_rect(from: &Pixmap, to: &mut Pixmap, sx: f64, dst: [i32; 4]) {
    let (sw, sh) = (from.width() as i64, from.height() as i64);
    let src = from.data();
    let tw = to.width() as usize;
    let out = to.data_mut();
    let inv = 1.0 / sx;
    for y in dst[1]..dst[3] {
        let fy = ((f64::from(y) + 0.5) * inv - 0.5).max(0.0);
        let y0 = (fy.floor() as i64).min(sh - 1);
        let y1 = (y0 + 1).min(sh - 1);
        let wy = (fy - y0 as f64) as f32;
        for x in dst[0]..dst[2] {
            let fx = ((f64::from(x) + 0.5) * inv - 0.5).max(0.0);
            let x0 = (fx.floor() as i64).min(sw - 1);
            let x1 = (x0 + 1).min(sw - 1);
            let wx = (fx - x0 as f64) as f32;
            let at = |xx: i64, yy: i64| ((yy * sw + xx) * 4) as usize;
            let (a, b, c, d) = (at(x0, y0), at(x1, y0), at(x0, y1), at(x1, y1));
            let o = (y as usize * tw + x as usize) * 4;
            for ch in 0..4 {
                let top = f32::from(src[a + ch]) * (1.0 - wx) + f32::from(src[b + ch]) * wx;
                let bot = f32::from(src[c + ch]) * (1.0 - wx) + f32::from(src[d + ch]) * wx;
                out[o + ch] = (top * (1.0 - wy) + bot * wy).round().clamp(0.0, 255.0) as u8;
            }
        }
    }
}
