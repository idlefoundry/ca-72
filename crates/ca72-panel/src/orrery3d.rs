//! Stage 2 native-4K Brass Orrery compositor: embedded 3840×2480 static backdrop,
//! 16 calibrated RGBA sprite atlases (`border_max == 0`), angle-aligned Catmull-Rom
//! bicubic knob interpolation with locked cast shadows, physically-based linear-light
//! amber jewel lamps, live TeX Gyre Adventor display rendering, hit-testing, and
//! dirty-rect incremental compositing.

use std::collections::BTreeMap;
use std::fmt;
use std::path::Path;
use std::sync::Arc;

use resvg::tiny_skia::{IntRect, Pixmap, PixmapPaint, PremultipliedColorU8, Transform};
use resvg::usvg;
use serde::Deserialize;

use crate::fonts::{FAMILY, Fonts};

static EMBEDDED_MANIFEST: &str = include_str!("../assets/orrery-3d/manifest.json");
static EMBEDDED_FACE: &[u8] = include_bytes!("../assets/orrery-3d/face-3d.png");

fn embedded_atlas_bytes(name: &str) -> Option<&'static [u8]> {
    Some(match name {
        "knob_std" => include_bytes!("../assets/orrery-3d/knob_std.png"),
        "knob_freq" => include_bytes!("../assets/orrery-3d/knob_freq.png"),
        "knob_cutoff" => include_bytes!("../assets/orrery-3d/knob_cutoff.png"),
        "selector" => include_bytes!("../assets/orrery-3d/selector.png"),
        "rocker_horiz" => include_bytes!("../assets/orrery-3d/rocker_horiz.png"),
        "rocker_wheels" => include_bytes!("../assets/orrery-3d/rocker_wheels.png"),
        "rocker_power" => include_bytes!("../assets/orrery-3d/rocker_power.png"),
        "rocker_osc3" => include_bytes!("../assets/orrery-3d/rocker_osc3.png"),
        "rocker_noise" => include_bytes!("../assets/orrery-3d/rocker_noise.png"),
        "wheel" => include_bytes!("../assets/orrery-3d/wheel.png"),
        "badge" => include_bytes!("../assets/orrery-3d/badge.png"),
        "slider_thumb" => include_bytes!("../assets/orrery-3d/slider_thumb.png"),
        "strip_button" => include_bytes!("../assets/orrery-3d/strip_button.png"),
        "strip_switch_poly" => include_bytes!("../assets/orrery-3d/strip_switch_poly.png"),
        "strip_switch_toggle" => include_bytes!("../assets/orrery-3d/strip_switch_toggle.png"),
        "tooltip_plate" => include_bytes!("../assets/orrery-3d/tooltip_plate.png"),
        _ => return None,
    })
}

/// Design-space face dimensions (`2400 × 1550`).
#[derive(Clone, Debug, Deserialize)]
pub struct DesignSize {
    pub w: u32,
    pub h: u32,
}

/// Native 4K backdrop descriptor (`3840 × 2480`).
#[derive(Clone, Debug, Deserialize)]
pub struct FaceSpec {
    pub file: String,
    pub w: u32,
    pub h: u32,
}

/// Metadata for one calibrated RGBA sprite atlas.
#[derive(Clone, Debug, Deserialize)]
pub struct AtlasSpec {
    pub file: String,
    pub kind: String,
    pub cell_w: u32,
    pub cell_h: u32,
    pub anchor: [f32; 2],
    pub cols: u32,
    pub rows: u32,
    pub frames: u32,
    pub shadow_reach_px: f32,
    pub body_r_px: Option<f32>,
    pub body_w_px: Option<f32>,
    pub body_h_px: Option<f32>,
    pub angle_min_deg: Option<f32>,
    pub angle_max_deg: Option<f32>,
    pub detent_angles_deg: Option<Vec<f32>>,
    pub frame_names: Option<Vec<String>>,
}

/// Clickable detent legend metadata for 6-way selectors.
#[derive(Clone, Debug, Deserialize)]
pub struct DetentSpec {
    pub index: usize,
    pub angle_deg: f64,
    pub pos_design: [f64; 2],
    pub pos_px: [f32; 2],
    pub hit_design: [f64; 2],
    pub hit_px: [f32; 2],
}

/// Placement metadata for one canonical control in `manifest.json`.
#[derive(Clone, Debug, Deserialize)]
pub struct ControlPlacement {
    pub id: String,
    pub label: String,
    pub surface: String,
    pub kind: String,
    pub param: Option<String>,
    pub operates: Option<String>,
    pub element: String,
    pub atlas: Option<String>,
    pub states: Vec<String>,
    pub pos_design: [f64; 2],
    pub hit_design: [f64; 2],
    pub pos_px: [f32; 2],
    pub hit_px: [f32; 2],
    #[serde(default)]
    pub detents: Vec<DetentSpec>,
}

/// Single-source-of-truth Stage 2 manifest.
#[derive(Clone, Debug, Deserialize)]
pub struct OrreryManifest {
    pub theme: String,
    pub stage: u32,
    pub design_size: DesignSize,
    pub face: FaceSpec,
    pub scale_k: f32,
    pub scale_m_per_unit: f64,
    pub atlases: BTreeMap<String, AtlasSpec>,
    pub controls: Vec<ControlPlacement>,
}

/// Hit-test target resolved from design-space coordinates.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum OrreryTarget {
    Control(String),
    SelectorLegend { id: String, detent: usize },
}

/// Reversible name plaque state.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BadgeState {
    Ca72,
    Turning,
    ModelDeez,
}

/// Dirty region in native-4K faceplate pixels.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FaceRect {
    pub x: u32,
    pub y: u32,
    pub w: u32,
    pub h: u32,
}

impl FaceRect {
    fn intersects(&self, other: &FaceRect) -> bool {
        self.x < other.x + other.w
            && other.x < self.x + self.w
            && self.y < other.y + other.h
            && other.y < self.y + self.h
    }

    fn clamp(x0: i32, y0: i32, x1: i32, y1: i32, max_w: u32, max_h: u32) -> Option<Self> {
        let cx0 = x0.max(0).min(max_w as i32) as u32;
        let cy0 = y0.max(0).min(max_h as i32) as u32;
        let cx1 = x1.max(0).min(max_w as i32) as u32;
        let cy1 = y1.max(0).min(max_h as i32) as u32;
        if cx1 > cx0 && cy1 > cy0 {
            Some(Self {
                x: cx0,
                y: cy0,
                w: cx1 - cx0,
                h: cy1 - cy0,
            })
        } else {
            None
        }
    }
}

/// Full visual state of the Brass Orrery instrument.
#[derive(Clone, Debug, PartialEq)]
pub struct OrreryScene {
    /// Normalized `[0.0, 1.0]` values keyed by control `id` (knobs, selectors, switches, wheels).
    pub values: BTreeMap<String, f32>,
    pub power: bool,
    pub overload: f32,
    pub badge: BadgeState,
    pub poly: bool,
    pub voices: u32,
    pub analog: f32,
    pub analog_on: bool,
    pub analog_active: bool,
    pub spread: f32,
    pub spread_on: bool,
    pub spread_active: bool,
    pub voices_down_pressed: bool,
    pub voices_up_pressed: bool,
    pub realtime_status: String,
    pub realtime_warning: bool,
    pub tooltip: Option<String>,
}

impl OrreryScene {
    /// Default operating patch (matches Stage 1 defaults with power ON and clean musical settings).
    pub fn default_operating() -> Self {
        let mut values = BTreeMap::new();
        for (id, v) in [
            ("tune", 0.50),
            ("glide", 0.12),
            ("mod_mix", 0.35),
            ("osc_mod", 0.0),
            ("osc3_control", 1.0),
            ("osc1_range", 0.60),
            ("osc1_waveform", 0.40),
            ("osc2_range", 0.60),
            ("osc2_frequency", 0.50),
            ("osc2_waveform", 0.40),
            ("osc3_range", 0.40),
            ("osc3_frequency", 0.44),
            ("osc3_waveform", 0.20),
            ("osc1_on", 1.0),
            ("osc1_volume", 0.72),
            ("ext_on", 0.0),
            ("ext_volume", 0.18),
            ("osc2_on", 1.0),
            ("osc2_volume", 0.64),
            ("noise_on", 0.0),
            ("noise_volume", 0.20),
            ("noise_type", 0.0),
            ("osc3_on", 0.0),
            ("osc3_volume", 0.48),
            ("filter_mod", 1.0),
            ("keyboard_control_1", 1.0),
            ("keyboard_control_2", 0.0),
            ("cutoff", 0.42),
            ("emphasis", 0.30),
            ("contour_amount", 0.55),
            ("filter_attack", 0.12),
            ("filter_decay", 0.42),
            ("filter_sustain", 0.52),
            ("loudness_attack", 0.08),
            ("loudness_decay", 0.46),
            ("loudness_sustain", 0.74),
            ("volume", 0.68),
            ("feedback", 0.14),
            ("main_output", 1.0),
            ("a440", 0.0),
            ("glide_on", 0.0),
            ("decay_on", 1.0),
            ("pitch_wheel", 0.50),
            ("mod_wheel", 0.22),
        ] {
            values.insert(id.to_owned(), v);
        }
        Self {
            values,
            power: true,
            overload: 0.16,
            badge: BadgeState::Ca72,
            poly: false,
            voices: 4,
            analog: 0.0,
            analog_on: false,
            analog_active: false,
            spread: 0.0,
            spread_on: false,
            spread_active: false,
            voices_down_pressed: false,
            voices_up_pressed: false,
            realtime_status: "4 in real time here (128-sample blocks)".to_owned(),
            realtime_warning: false,
            tooltip: None,
        }
    }

    /// Alternate showcase exercising flipped badge, active sliders, POLY warning, pressed button,
    /// high overload, switched rockers, displaced wheels, and contextual tooltip.
    pub fn alternate_showcase() -> Self {
        let mut s = Self::default_operating();
        for (id, v) in [
            ("osc1_on", 0.0),
            ("osc2_on", 1.0),
            ("osc3_on", 1.0),
            ("ext_on", 1.0),
            ("noise_on", 1.0),
            ("noise_type", 1.0),
            ("osc_mod", 1.0),
            ("osc3_control", 0.0),
            ("filter_mod", 0.0),
            ("keyboard_control_1", 0.0),
            ("keyboard_control_2", 1.0),
            ("a440", 1.0),
            ("glide_on", 1.0),
            ("decay_on", 0.0),
            ("cutoff", 0.78),
            ("emphasis", 0.82),
            ("feedback", 0.68),
            ("osc1_range", 0.0),
            ("osc2_range", 1.0),
            ("osc3_waveform", 0.80),
            ("pitch_wheel", 0.85),
            ("mod_wheel", 0.90),
        ] {
            s.values.insert(id.to_owned(), v);
        }
        s.power = true;
        s.overload = 0.88;
        s.badge = BadgeState::ModelDeez;
        s.poly = true;
        s.voices = 8;
        s.analog = 0.64;
        s.analog_on = true;
        s.analog_active = true;
        s.spread = 0.48;
        s.spread_on = true;
        s.voices_up_pressed = true;
        s.realtime_status = "8 voices may drop out (4 fit at 128)".to_owned();
        s.realtime_warning = true;
        s.tooltip = Some("CUTOFF FREQUENCY: +2.8 oct".to_owned());
        s
    }

    pub fn value(&self, id: &str) -> f32 {
        self.values.get(id).copied().unwrap_or(0.5).clamp(0.0, 1.0)
    }
}

/// Decoded RGBA sprite atlas + spec.
pub struct LoadedAtlas {
    pub spec: AtlasSpec,
    pub pixmap: Pixmap,
}

impl fmt::Debug for LoadedAtlas {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("LoadedAtlas")
            .field("file", &self.spec.file)
            .field("size", &(self.pixmap.width(), self.pixmap.height()))
            .field("frames", &self.spec.frames)
            .finish()
    }
}

/// Loaded native-4K Brass Orrery asset pack.
pub struct OrreryPack {
    pub manifest: OrreryManifest,
    pub face: Pixmap,
    pub atlases: BTreeMap<String, LoadedAtlas>,
    by_id: BTreeMap<String, usize>,
}

impl fmt::Debug for OrreryPack {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("OrreryPack")
            .field("theme", &self.manifest.theme)
            .field("face", &(self.face.width(), self.face.height()))
            .field("atlases", &self.atlases.len())
            .field("controls", &self.manifest.controls.len())
            .finish()
    }
}

impl OrreryPack {
    /// Load the production 4K pack embedded into the binary.
    pub fn embedded() -> Result<Self, String> {
        let manifest: OrreryManifest =
            serde_json::from_str(EMBEDDED_MANIFEST).map_err(|e| format!("manifest json: {e}"))?;
        let face =
            Pixmap::decode_png(EMBEDDED_FACE).map_err(|e| format!("decode face-3d.png: {e}"))?;
        let mut atlases = BTreeMap::new();
        for (name, spec) in &manifest.atlases {
            let bytes = embedded_atlas_bytes(name)
                .ok_or_else(|| format!("missing embedded atlas bytes for {name}"))?;
            let pixmap =
                Pixmap::decode_png(bytes).map_err(|e| format!("decode {name}.png: {e}"))?;
            atlases.insert(
                name.clone(),
                LoadedAtlas {
                    spec: spec.clone(),
                    pixmap,
                },
            );
        }
        Self::finish(manifest, face, atlases)
    }

    /// Load a 4K pack directory from disk.
    pub fn load_dir(dir: &Path) -> Result<Self, String> {
        let manifest_text = std::fs::read_to_string(dir.join("manifest.json"))
            .map_err(|e| format!("read manifest.json: {e}"))?;
        let manifest: OrreryManifest =
            serde_json::from_str(&manifest_text).map_err(|e| format!("manifest json: {e}"))?;
        let face = Pixmap::load_png(dir.join(&manifest.face.file))
            .map_err(|e| format!("load {}: {e}", manifest.face.file))?;
        let mut atlases = BTreeMap::new();
        for (name, spec) in &manifest.atlases {
            let pixmap = Pixmap::load_png(dir.join(&spec.file))
                .map_err(|e| format!("load {}: {e}", spec.file))?;
            atlases.insert(
                name.clone(),
                LoadedAtlas {
                    spec: spec.clone(),
                    pixmap,
                },
            );
        }
        Self::finish(manifest, face, atlases)
    }

    fn finish(
        manifest: OrreryManifest,
        face: Pixmap,
        atlases: BTreeMap<String, LoadedAtlas>,
    ) -> Result<Self, String> {
        if face.width() != manifest.face.w || face.height() != manifest.face.h {
            return Err(format!(
                "face size {}x{} != manifest {}x{}",
                face.width(),
                face.height(),
                manifest.face.w,
                manifest.face.h
            ));
        }
        let mut by_id = BTreeMap::new();
        for (idx, c) in manifest.controls.iter().enumerate() {
            if by_id.insert(c.id.clone(), idx).is_some() {
                return Err(format!("duplicate control id {}", c.id));
            }
        }
        Ok(Self {
            manifest,
            face,
            atlases,
            by_id,
        })
    }

    pub fn control(&self, id: &str) -> Option<&ControlPlacement> {
        self.by_id.get(id).map(|&i| &self.manifest.controls[i])
    }

    /// Hit-test a pointer position in design units (`2400 × 1550`).
    pub fn hit(&self, x: f64, y: f64) -> Option<OrreryTarget> {
        // Check clickable selector detent legends first (36 targets).
        for c in &self.manifest.controls {
            if c.kind == "selector" {
                for d in &c.detents {
                    let [lx, ly] = d.pos_design;
                    let [lw, lh] = d.hit_design;
                    if (x - lx).abs() <= lw * 0.5 && (y - ly).abs() <= lh * 0.5 {
                        return Some(OrreryTarget::SelectorLegend {
                            id: c.id.clone(),
                            detent: d.index,
                        });
                    }
                }
            }
        }
        // Check every non-overlay control footprint (63 face/wheel/strip targets).
        for c in &self.manifest.controls {
            if c.surface == "overlay" {
                continue;
            }
            let [cx, cy] = c.pos_design;
            let [w, h] = c.hit_design;
            let inside = if c.kind == "selector" || c.kind == "knob" {
                let r = w.min(h) * 0.5;
                (x - cx).hypot(y - cy) <= r
            } else {
                (x - cx).abs() <= w * 0.5 && (y - cy).abs() <= h * 0.5
            };
            if inside {
                return Some(OrreryTarget::Control(c.id.clone()));
            }
        }
        None
    }

    /// Maximum alpha pixel found on any cell's 4 outer borders across all 16 atlases.
    pub fn max_atlas_border_alpha(&self) -> u8 {
        let mut max_a = 0u8;
        for loaded in self.atlases.values() {
            let cw = loaded.spec.cell_w;
            let ch = loaded.spec.cell_h;
            let cols = loaded.spec.cols;
            let sw = loaded.pixmap.width();
            let pixels = loaded.pixmap.pixels();
            for frame in 0..loaded.spec.frames {
                let cx = (frame % cols) * cw;
                let cy = (frame / cols) * ch;
                for x in 0..cw {
                    let top = pixels[(cy * sw + (cx + x)) as usize].alpha();
                    let bot = pixels[((cy + ch - 1) * sw + (cx + x)) as usize].alpha();
                    max_a = max_a.max(top).max(bot);
                }
                for y in 0..ch {
                    let left = pixels[((cy + y) * sw + cx) as usize].alpha();
                    let right = pixels[((cy + y) * sw + (cx + cw - 1)) as usize].alpha();
                    max_a = max_a.max(left).max(right);
                }
            }
        }
        max_a
    }

    /// Extract one discrete sprite frame as a standalone premultiplied `Pixmap`.
    pub fn extract_frame(&self, atlas_name: &str, frame_idx: u32) -> Option<Pixmap> {
        let loaded = self.atlases.get(atlas_name)?;
        let idx = frame_idx.min(loaded.spec.frames.saturating_sub(1));
        let cw = loaded.spec.cell_w;
        let ch = loaded.spec.cell_h;
        let ox = (idx % loaded.spec.cols) * cw;
        let oy = (idx / loaded.spec.cols) * ch;
        let mut out = Pixmap::new(cw, ch)?;
        let sw = loaded.pixmap.width() as usize;
        let src = loaded.pixmap.pixels();
        let dst = out.pixels_mut();
        for y in 0..ch as usize {
            let srow = (oy as usize + y) * sw + ox as usize;
            let drow = y * cw as usize;
            dst[drow..drow + cw as usize].copy_from_slice(&src[srow..srow + cw as usize]);
        }
        Some(out)
    }

    /// Smooth continuous knob rotation (`vst-3d-ui` §5):
    /// rotates `frame[i0]` forward by `+t·Δθ` and `frame[i1]` backward by `-(1-t)·Δθ`
    /// around exact `manifest.json` pivot `(ax, ay)` using 4-tap Catmull-Rom bicubic sampling
    /// inside `body_r`, while blending cast shadows unrotated outside `body_r`.
    pub fn render_knob_interpolated(&self, atlas_name: &str, normalized: f32) -> Option<Pixmap> {
        let loaded = self.atlases.get(atlas_name)?;
        let spec = &loaded.spec;
        let n = spec.frames;
        let v = normalized.clamp(0.0, 1.0);
        let pos = v * (n.saturating_sub(1)) as f32;
        let i0 = (pos.floor() as u32).min(n.saturating_sub(1));
        let i1 = (i0 + 1).min(n.saturating_sub(1));
        let t = (pos - i0 as f32).clamp(0.0, 1.0);

        if i0 == i1 || t < 1e-4 {
            return self.extract_frame(atlas_name, i0);
        }
        if t > 1.0 - 1e-4 {
            return self.extract_frame(atlas_name, i1);
        }

        let f0 = self.extract_frame(atlas_name, i0)?;
        let f1 = self.extract_frame(atlas_name, i1)?;
        let cw = spec.cell_w;
        let ch = spec.cell_h;
        let ax = spec.anchor[0];
        let ay = spec.anchor[1];
        let body_r = spec.body_r_px.unwrap_or(cw as f32 * 0.34);

        let a_min = spec.angle_min_deg.unwrap_or(-142.0);
        let a_max = spec.angle_max_deg.unwrap_or(142.0);
        let step_rad = ((a_max - a_min) / (n.saturating_sub(1)) as f32).to_radians();

        // Inverse-mapping angles: to rotate image forward by +theta clockwise in screen Y-down,
        // sample source at angle -theta.
        let ang0 = -t * step_rad;
        let ang1 = (1.0 - t) * step_rad;
        let (s0, c0) = ang0.sin_cos();
        let (s1, c1) = ang1.sin_cos();

        let mut out = Pixmap::new(cw, ch)?;
        let p0 = f0.pixels();
        let p1 = f1.pixels();
        let dst = out.pixels_mut();

        for y in 0..ch {
            let dy = y as f32 + 0.5 - ay;
            for x in 0..cw {
                let dx = x as f32 + 0.5 - ax;
                let r = dx.hypot(dy);
                let idx = (y * cw + x) as usize;

                // Blend unrotated cast shadow outside body_r.
                let u0 = rgba_f32(p0[idx]);
                let u1 = rgba_f32(p1[idx]);
                let shadow_px = lerp_rgba(u0, u1, t);

                if r > body_r + 1.5 {
                    dst[idx] = to_premul_u8(shadow_px);
                    continue;
                }

                // Sample rotated frames inside body_r with 4-tap Catmull-Rom bicubic.
                let sx0 = ax + dx * c0 - dy * s0 - 0.5;
                let sy0 = ay + dx * s0 + dy * c0 - 0.5;
                let sx1 = ax + dx * c1 - dy * s1 - 0.5;
                let sy1 = ay + dx * s1 + dy * c1 - 0.5;

                let r0 = sample_catmull_rom(p0, cw as i32, ch as i32, sx0, sy0);
                let r1 = sample_catmull_rom(p1, cw as i32, ch as i32, sx1, sy1);
                let body_px = lerp_rgba(r0, r1, t);

                let final_px = if r < body_r - 1.5 {
                    body_px
                } else {
                    let w = ((r - (body_r - 1.5)) / 3.0).clamp(0.0, 1.0);
                    let smooth = w * w * (3.0 - 2.0 * w);
                    lerp_rgba(body_px, shadow_px, smooth)
                };
                dst[idx] = to_premul_u8(final_px);
            }
        }
        Some(out)
    }

    /// Physically-based multi-brightness linear-light amber jewel lamp (`vst-3d-ui` §5).
    /// Preserves the machined brass bezel ring while rendering subsurface jewel scatter,
    /// internal refraction crescent, incandescent core at high drive, and inverse-square
    /// panel grazing spill onto blued steel.
    pub fn render_lamp_linear(dst: &mut Pixmap, cx: f32, cy: f32, hit_w_px: f32, drive: f32) {
        let b = drive.clamp(0.0, 1.0);
        if b <= 0.002 {
            return;
        }
        let r_bezel_outer = hit_w_px * 0.46;
        let r_dome = r_bezel_outer * 0.66;
        let sigma = r_bezel_outer * 0.72;
        let pad = (r_bezel_outer * 2.6).ceil() as i32;

        let fw = dst.width() as i32;
        let fh = dst.height() as i32;
        let x0 = (cx.floor() as i32 - pad).max(0);
        let y0 = (cy.floor() as i32 - pad).max(0);
        let x1 = (cx.ceil() as i32 + pad).min(fw - 1);
        let y1 = (cy.ceil() as i32 + pad).min(fh - 1);

        let pixels = dst.pixels_mut();
        for y in y0..=y1 {
            let dy = y as f32 + 0.5 - cy;
            for x in x0..=x1 {
                let dx = x as f32 + 0.5 - cx;
                let r = dx.hypot(dy);
                let idx = (y * fw + x) as usize;
                let base = pixels[idx];
                let mut lr = srgb_to_linear(base.red() as f32 / 255.0);
                let mut lg = srgb_to_linear(base.green() as f32 / 255.0);
                let mut lb = srgb_to_linear(base.blue() as f32 / 255.0);

                if r <= r_dome {
                    let u = (r / r_dome).clamp(0.0, 1.0);
                    let nz = (1.0 - u * u).max(0.0).sqrt();
                    let sss = nz.powf(0.55);
                    // Lower-edge internal refraction crescent inside amber jewel dome.
                    let cres = ((dy / r_dome).clamp(0.0, 1.0)).powf(2.0) * (1.0 - nz).powf(0.8);
                    // Compact incandescent core kicks in above 0.35 drive.
                    let core_drive = ((b - 0.35) / 0.65).clamp(0.0, 1.0);
                    let core = (-((u / 0.38).powi(2))).exp() * core_drive * core_drive;

                    // 595 nm warm amber -> golden-ivory incandescent core.
                    let amber_r = 1.65 * b * (0.65 * sss + 0.35 * cres);
                    let amber_g = 0.68 * b * (0.62 * sss + 0.32 * cres);
                    let amber_b = 0.08 * b * sss;

                    lr += amber_r + core * 1.45;
                    lg += amber_g + core * 1.15;
                    lb += amber_b + core * 0.58;
                } else if r <= r_bezel_outer {
                    // Preserve machined brass bezel; add only a subtle inner-lip warm catchlight.
                    let lip_t = 1.0 - ((r - r_dome) / (r_bezel_outer - r_dome).max(1.0)).clamp(0.0, 1.0);
                    let lip = lip_t * lip_t * lip_t * b * 0.24;
                    lr += lip * 1.20;
                    lg += lip * 0.54;
                    lb += lip * 0.08;
                } else {
                    // Tight inverse-square panel grazing spill modulated by blued-steel luminance.
                    let d = r - r_bezel_outer;
                    let falloff = 1.0 / (1.0 + (d / sigma).powf(2.25));
                    let edge_fade = (1.0 - (d / (r_bezel_outer * 1.6)).clamp(0.0, 1.0)).powf(1.5);
                    let steel_luma = (0.2126 * lr + 0.7152 * lg + 0.0722 * lb).clamp(0.02, 0.40);
                    let spill = b.powf(1.65) * falloff * edge_fade * (0.14 + 0.85 * steel_luma);
                    lr += spill * 1.15;
                    lg += spill * 0.48;
                    lb += spill * 0.07;
                }

                // Soft filmic highlight rolloff above 0.85 linear so bright cores stay vivid.
                let fr = filmic_rolloff(lr);
                let fg = filmic_rolloff(lg);
                let fb = filmic_rolloff(lb);

                let sr = (linear_to_srgb(fr) * 255.0).round().clamp(0.0, 255.0) as u8;
                let sg = (linear_to_srgb(fg) * 255.0).round().clamp(0.0, 255.0) as u8;
                let sb = (linear_to_srgb(fb) * 255.0).round().clamp(0.0, 255.0) as u8;
                if let Some(px) = PremultipliedColorU8::from_rgba(sr, sg, sb, 255) {
                    pixels[idx] = px;
                }
            }
        }
    }
}

/// Incremental native-4K compositor for Brass Orrery.
pub struct OrreryRenderer {
    pack: Arc<OrreryPack>,
    fonts: Fonts,
    frame: Pixmap,
    prev_scene: Option<OrreryScene>,
    knob_cache: BTreeMap<String, (u32, Pixmap)>,
}

impl fmt::Debug for OrreryRenderer {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("OrreryRenderer")
            .field("frame", &(self.frame.width(), self.frame.height()))
            .field("cached_knobs", &self.knob_cache.len())
            .finish()
    }
}

impl OrreryRenderer {
    pub fn new(pack: Arc<OrreryPack>) -> Result<Self, String> {
        let frame = pack.face.clone();
        Ok(Self {
            pack,
            fonts: Fonts::new(),
            frame,
            prev_scene: None,
            knob_cache: BTreeMap::new(),
        })
    }

    pub fn pack(&self) -> &OrreryPack {
        &self.pack
    }

    pub fn frame(&self) -> &Pixmap {
        &self.frame
    }

    pub fn invalidate_all(&mut self) {
        self.prev_scene = None;
    }

    /// Composite changed controls into the 4K framebuffer and return touched rects.
    /// Returns an empty vector with zero pixel work when `scene` matches the previous frame.
    pub fn render_dirty(&mut self, scene: &OrreryScene) -> Vec<FaceRect> {
        if self.prev_scene.as_ref() == Some(scene) {
            return Vec::new();
        }
        let fw = self.frame.width();
        let fh = self.frame.height();

        let dirty = match &self.prev_scene {
            None => vec![FaceRect {
                x: 0,
                y: 0,
                w: fw,
                h: fh,
            }],
            Some(prev) => self.collect_dirty_rects(prev, scene),
        };

        if dirty.is_empty() {
            self.prev_scene = Some(scene.clone());
            return dirty;
        }

        // 1. Restore bare face-3d.png pixels inside every dirty rect.
        for rect in &dirty {
            copy_rect(&self.pack.face, &mut self.frame, *rect);
        }

        // 2. Recomposite every dynamic element intersecting any dirty rect (z-order: face -> lamps -> displays -> overlay).
        let controls: Vec<ControlPlacement> = self.pack.manifest.controls.clone();
        for c in &controls {
            if c.surface == "overlay" || c.kind == "lamp" || c.kind == "display" || c.kind == "socket" || c.kind == "grip" {
                continue;
            }
            let bounds = self.control_rect(c);
            if !dirty.iter().any(|d| d.intersects(&bounds)) {
                continue;
            }
            self.draw_sprite_control(c, scene);
        }

        // 3. Physically-based linear-light lamps.
        for c in &controls {
            if c.kind != "lamp" {
                continue;
            }
            let bounds = self.control_rect(c);
            if !dirty.iter().any(|d| d.intersects(&bounds)) {
                continue;
            }
            let drive = match c.id.as_str() {
                "power_lamp" if scene.power => 0.92,
                "overload" if scene.power => scene.overload,
                _ => 0.0,
            };
            OrreryPack::render_lamp_linear(&mut self.frame, c.pos_px[0], c.pos_px[1], c.hit_px[0], drive);
        }

        // 4. Live TeX Gyre Adventor display windows.
        for c in &controls {
            if c.kind != "display" {
                continue;
            }
            let bounds = self.control_rect(c);
            if !dirty.iter().any(|d| d.intersects(&bounds)) {
                continue;
            }
            self.draw_display_text(c, scene);
        }

        // 5. Contextual tooltip overlay (drawn last on top).
        if let Some(tip_text) = &scene.tooltip
            && let Some(c) = self.pack.control("value_tip").cloned()
        {
            let bounds = self.control_rect(&c);
            if dirty.iter().any(|d| d.intersects(&bounds)) {
                self.draw_tooltip(&c, tip_text);
            }
        }

        self.prev_scene = Some(scene.clone());
        dirty
    }

    fn control_rect(&self, c: &ControlPlacement) -> FaceRect {
        let fw = self.frame.width();
        let fh = self.frame.height();
        let [cx, cy] = c.pos_px;
        if let Some(atlas_name) = &c.atlas
            && let Some(loaded) = self.pack.atlases.get(atlas_name)
        {
            if c.kind == "slider" {
                let half_w = c.hit_px[0] * 0.5 + loaded.spec.cell_w as f32 * 0.5;
                let half_h = loaded.spec.cell_h as f32 * 0.5;
                return FaceRect::clamp(
                    (cx - half_w).floor() as i32,
                    (cy - half_h).floor() as i32,
                    (cx + half_w).ceil() as i32,
                    (cy + half_h).ceil() as i32,
                    fw,
                    fh,
                )
                .unwrap_or(FaceRect { x: 0, y: 0, w: fw, h: fh });
            }
            let x0 = (cx - loaded.spec.anchor[0]).floor() as i32;
            let y0 = (cy - loaded.spec.anchor[1]).floor() as i32;
            return FaceRect::clamp(
                x0,
                y0,
                x0 + loaded.spec.cell_w as i32,
                y0 + loaded.spec.cell_h as i32,
                fw,
                fh,
            )
            .unwrap_or(FaceRect { x: 0, y: 0, w: fw, h: fh });
        }
        let pad = if c.kind == "lamp" { c.hit_px[0] * 1.4 } else { 4.0 };
        FaceRect::clamp(
            (cx - c.hit_px[0] * 0.5 - pad).floor() as i32,
            (cy - c.hit_px[1] * 0.5 - pad).floor() as i32,
            (cx + c.hit_px[0] * 0.5 + pad).ceil() as i32,
            (cy + c.hit_px[1] * 0.5 + pad).ceil() as i32,
            fw,
            fh,
        )
        .unwrap_or(FaceRect { x: 0, y: 0, w: fw, h: fh })
    }

    fn collect_dirty_rects(&self, prev: &OrreryScene, next: &OrreryScene) -> Vec<FaceRect> {
        let mut rects = Vec::new();
        for c in &self.pack.manifest.controls {
            let changed = match c.id.as_str() {
                "power" | "power_lamp" => prev.power != next.power,
                "overload" => {
                    prev.power != next.power || (prev.overload - next.overload).abs() > 1e-4
                }
                "badge" => prev.badge != next.badge,
                "poly" => prev.poly != next.poly,
                "voice_count" => prev.voices != next.voices,
                "voices_down" => prev.voices_down_pressed != next.voices_down_pressed,
                "voices_up" => prev.voices_up_pressed != next.voices_up_pressed,
                "analog" | "analog_value" => {
                    (prev.analog - next.analog).abs() > 1e-4
                        || prev.analog_active != next.analog_active
                }
                "analog_on" => prev.analog_on != next.analog_on,
                "spread" | "spread_value" => {
                    (prev.spread - next.spread).abs() > 1e-4
                        || prev.spread_active != next.spread_active
                }
                "spread_on" => prev.spread_on != next.spread_on,
                "realtime_status" => {
                    prev.realtime_status != next.realtime_status
                        || prev.realtime_warning != next.realtime_warning
                }
                "value_tip" => prev.tooltip != next.tooltip,
                _ if c.kind == "socket" || c.kind == "grip" => false,
                _ => (prev.value(&c.id) - next.value(&c.id)).abs() > 1e-5,
            };
            if changed {
                rects.push(self.control_rect(c));
            }
        }
        rects
    }

    fn draw_sprite_control(&mut self, c: &ControlPlacement, scene: &OrreryScene) {
        let Some(atlas_name) = c.atlas.as_deref() else {
            return;
        };
        match c.kind.as_str() {
            "knob" => {
                let v = scene.value(&c.id);
                let bits = v.to_bits();
                let cached = self.knob_cache.get(&c.id).filter(|(b, _)| *b == bits);
                let pixmap = if let Some((_, pm)) = cached {
                    pm.clone()
                } else if let Some(pm) = self.pack.render_knob_interpolated(atlas_name, v) {
                    self.knob_cache.insert(c.id.clone(), (bits, pm.clone()));
                    pm
                } else {
                    return;
                };
                if let Some(loaded) = self.pack.atlases.get(atlas_name) {
                    let x = (c.pos_px[0] - loaded.spec.anchor[0]).round() as i32;
                    let y = (c.pos_px[1] - loaded.spec.anchor[1]).round() as i32;
                    self.frame
                        .draw_pixmap(x, y, pixmap.as_ref(), &PixmapPaint::default(), Transform::identity(), None);
                }
            }
            "selector" => {
                let v = scene.value(&c.id);
                let detent = (v * 5.0).round().clamp(0.0, 5.0) as u32;
                self.blit_atlas_frame(atlas_name, detent, c.pos_px[0], c.pos_px[1]);
            }
            "switch" => {
                let frame_idx = match c.id.as_str() {
                    "power" => u32::from(scene.power),
                    "poly" => u32::from(scene.poly),
                    "analog_on" => u32::from(scene.analog_on),
                    "spread_on" => u32::from(scene.spread_on),
                    _ => u32::from(scene.value(&c.id) >= 0.5),
                };
                self.blit_atlas_frame(atlas_name, frame_idx, c.pos_px[0], c.pos_px[1]);
            }
            "wheel" => {
                let v = scene.value(&c.id);
                let frames = self
                    .pack
                    .atlases
                    .get(atlas_name)
                    .map_or(21, |a| a.spec.frames);
                let idx = (v * (frames.saturating_sub(1)) as f32).round() as u32;
                self.blit_atlas_frame(atlas_name, idx, c.pos_px[0], c.pos_px[1]);
            }
            "badge" => {
                let idx = match scene.badge {
                    BadgeState::Ca72 => 0,
                    BadgeState::Turning => 1,
                    BadgeState::ModelDeez => 2,
                };
                self.blit_atlas_frame(atlas_name, idx, c.pos_px[0], c.pos_px[1]);
            }
            "button" => {
                let idx = match c.id.as_str() {
                    "voices_down" => if scene.voices_down_pressed { 1 } else { 0 },
                    "voices_up" => if scene.voices_up_pressed { 3 } else { 2 },
                    _ => 0,
                };
                self.blit_atlas_frame(atlas_name, idx, c.pos_px[0], c.pos_px[1]);
            }
            "slider" => {
                let (v, active) = if c.id == "analog" {
                    (scene.analog.clamp(0.0, 1.0), scene.analog_active)
                } else {
                    (scene.spread.clamp(0.0, 1.0), scene.spread_active)
                };
                let sk = self.pack.manifest.scale_k;
                let travel = (c.hit_design[0] as f32 - 50.0) * sk;
                let thumb_x = c.pos_px[0] - travel * 0.5 + v * travel;
                self.blit_atlas_frame(atlas_name, u32::from(active), thumb_x, c.pos_px[1]);
            }
            _ => {}
        }
    }

    fn blit_atlas_frame(&mut self, atlas_name: &str, frame_idx: u32, cx: f32, cy: f32) {
        let Some(loaded) = self.pack.atlases.get(atlas_name) else {
            return;
        };
        let Some(cell) = self.pack.extract_frame(atlas_name, frame_idx) else {
            return;
        };
        let x = (cx - loaded.spec.anchor[0]).round() as i32;
        let y = (cy - loaded.spec.anchor[1]).round() as i32;
        self.frame
            .draw_pixmap(x, y, cell.as_ref(), &PixmapPaint::default(), Transform::identity(), None);
    }

    fn draw_display_text(&mut self, c: &ControlPlacement, scene: &OrreryScene) {
        let sk = self.pack.manifest.scale_k;
        let (text, font_px, fill) = match c.id.as_str() {
            "voice_count" => (scene.voices.clamp(2, 10).to_string(), 24.0 * sk, "#efe1c5"),
            "analog_value" => (
                format!("{} %", (scene.analog.clamp(0.0, 1.0) * 100.0).round() as u32),
                21.0 * sk,
                if scene.analog_on { "#efe1c5" } else { "#95a8ab" },
            ),
            "spread_value" => (
                format!("{} %", (scene.spread.clamp(0.0, 1.0) * 100.0).round() as u32),
                21.0 * sk,
                if scene.spread_on { "#efe1c5" } else { "#95a8ab" },
            ),
            "realtime_status" => (
                scene.realtime_status.clone(),
                18.5 * sk,
                if scene.realtime_warning { "#f0a952" } else { "#b6c5c7" },
            ),
            _ => return,
        };
        self.draw_centered_text(c.pos_px, c.hit_px, &text, font_px, fill);
    }

    fn draw_tooltip(&mut self, c: &ControlPlacement, text: &str) {
        self.blit_atlas_frame("tooltip_plate", 0, c.pos_px[0], c.pos_px[1]);
        let sk = self.pack.manifest.scale_k;
        self.draw_centered_text(c.pos_px, c.hit_px, text, 20.0 * sk, "#efe1c5");
    }

    fn draw_centered_text(&mut self, pos: [f32; 2], size: [f32; 2], text: &str, font_px: f32, fill: &str) {
        let [cx, cy] = pos;
        let [w, h] = size;
        let bw = (w.ceil() as u32).max(16);
        let bh = (h.ceil() as u32).max(16);
        let escaped = escape_xml(text);
        let svg = format!(
            r#"<svg xmlns="http://www.w3.org/2000/svg" width="{bw}" height="{bh}" viewBox="0 0 {bw} {bh}">
  <text x="{mx}" y="{my}" font-family="{FAMILY}" font-size="{font_px:.2}" fill="{fill}" text-anchor="middle" dominant-baseline="central">{escaped}</text>
</svg>"#,
            mx = bw as f32 * 0.5,
            my = bh as f32 * 0.5 + font_px * 0.04,
        );
        let opt = usvg::Options {
            fontdb: self.fonts.database(),
            ..usvg::Options::default()
        };
        let Ok(tree) = usvg::Tree::from_str(&svg, &opt) else {
            return;
        };
        let Some(mut pm) = Pixmap::new(bw, bh) else {
            return;
        };
        resvg::render(&tree, Transform::identity(), &mut pm.as_mut());
        let x = (cx - bw as f32 * 0.5).round() as i32;
        let y = (cy - bh as f32 * 0.5).round() as i32;
        self.frame
            .draw_pixmap(x, y, pm.as_ref(), &PixmapPaint::default(), Transform::identity(), None);
    }
}

fn copy_rect(src: &Pixmap, dst: &mut Pixmap, rect: FaceRect) {
    let sw = src.width() as usize;
    let dw = dst.width() as usize;
    let sp = src.pixels();
    let dp = dst.pixels_mut();
    let w = rect.w as usize;
    let x = rect.x as usize;
    for row in 0..rect.h as usize {
        let y = rect.y as usize + row;
        let si = y * sw + x;
        let di = y * dw + x;
        dp[di..di + w].copy_from_slice(&sp[si..si + w]);
    }
}

/// Crop a region out of a `Pixmap` (used for §6 1:1 verification crops).
pub fn crop_pixmap(src: &Pixmap, x: u32, y: u32, w: u32, h: u32) -> Option<Pixmap> {
    let rect = IntRect::from_xywh(x as i32, y as i32, w, h)?;
    src.clone_rect(rect)
}

fn rgba_f32(p: PremultipliedColorU8) -> [f32; 4] {
    [
        p.red() as f32,
        p.green() as f32,
        p.blue() as f32,
        p.alpha() as f32,
    ]
}

fn lerp_rgba(a: [f32; 4], b: [f32; 4], t: f32) -> [f32; 4] {
    let u = 1.0 - t;
    [
        a[0] * u + b[0] * t,
        a[1] * u + b[1] * t,
        a[2] * u + b[2] * t,
        a[3] * u + b[3] * t,
    ]
}

fn to_premul_u8(px: [f32; 4]) -> PremultipliedColorU8 {
    let a = px[3].round().clamp(0.0, 255.0) as u8;
    let r = (px[0].round().clamp(0.0, f32::from(a))) as u8;
    let g = (px[1].round().clamp(0.0, f32::from(a))) as u8;
    let b = (px[2].round().clamp(0.0, f32::from(a))) as u8;
    PremultipliedColorU8::from_rgba(r, g, b, a).unwrap_or(PremultipliedColorU8::TRANSPARENT)
}

fn catmull_weights(t: f32) -> [f32; 4] {
    let t2 = t * t;
    let t3 = t2 * t;
    [
        -0.5 * t3 + t2 - 0.5 * t,
        1.5 * t3 - 2.5 * t2 + 1.0,
        -1.5 * t3 + 2.0 * t2 + 0.5 * t,
        0.5 * t3 - 0.5 * t2,
    ]
}

fn sample_catmull_rom(pixels: &[PremultipliedColorU8], w: i32, h: i32, x: f32, y: f32) -> [f32; 4] {
    let ix = x.floor() as i32;
    let iy = y.floor() as i32;
    let fx = x - ix as f32;
    let fy = y - iy as f32;
    let wx = catmull_weights(fx);
    let wy = catmull_weights(fy);

    let mut acc = [0.0f32; 4];
    for (j, &wyj) in wy.iter().enumerate() {
        let sy = iy + j as i32 - 1;
        if sy < 0 || sy >= h {
            continue;
        }
        let mut row_acc = [0.0f32; 4];
        for (i, &wxi) in wx.iter().enumerate() {
            let sx = ix + i as i32 - 1;
            if sx < 0 || sx >= w {
                continue;
            }
            let p = pixels[(sy * w + sx) as usize];
            row_acc[0] += p.red() as f32 * wxi;
            row_acc[1] += p.green() as f32 * wxi;
            row_acc[2] += p.blue() as f32 * wxi;
            row_acc[3] += p.alpha() as f32 * wxi;
        }
        for k in 0..4 {
            acc[k] += row_acc[k] * wyj;
        }
    }
    acc
}

fn srgb_to_linear(v: f32) -> f32 {
    if v <= 0.04045 {
        v / 12.92
    } else {
        ((v + 0.055) / 1.055).powf(2.4)
    }
}

fn linear_to_srgb(v: f32) -> f32 {
    let c = v.clamp(0.0, 1.0);
    if c <= 0.0031308 {
        c * 12.92
    } else {
        1.055 * c.powf(1.0 / 2.4) - 0.055
    }
}

fn filmic_rolloff(x: f32) -> f32 {
    if x <= 0.85 {
        x.max(0.0)
    } else {
        let over = x - 0.85;
        0.85 + 0.15 * (over / (over + 0.35))
    }
}

fn escape_xml(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&apos;"),
            _ => out.push(ch),
        }
    }
    out
}
