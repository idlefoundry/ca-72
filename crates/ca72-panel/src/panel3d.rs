//! Native 4K 0-degree flat-orthographic Blender Cycles 3D hardware panel compositor for CA-72.
//!
//! Implements the `vst-3d-ui` pure-CPU software compositing architecture:
//! - Resolution-independent metrics loaded from `manifest.json`
//! - Spatial studio lighting match baked per-control preserving premultiplied alpha
//! - Smooth Catmull-Rom 4-tap bicubic angle-aligned rotational knob crossfading with locked cast shadows
//! - Physically-based multi-brightness linear-light jewel/dome lamp illumination (subsurface dome
//!   scattering, lower-edge refraction crescent, incandescent die core, preserved chrome bezel,
//!   inverse-square grazing spill, filmic highlight rolloff)
//! - Sub-millisecond dirty-rect compositing (`render_dirty`) + 16.16 fixed-point bilinear dirty-rect
//!   blit to `u32` softbuffer framebuffers (`blit_dirty_to_u32`)
//! - Unquantized accumulator-based discrete selector drag controller (`DragController`) so small
//!   mouse movements never lock up on quantized steps

/// Embedded artwork and compositing for the live REALISTIC look.
pub mod realistic;

use std::collections::HashMap;
use std::path::Path;
use std::sync::OnceLock;

use resvg::tiny_skia::Pixmap;
use serde::{Deserialize, Serialize};

use crate::Arrangement;
use crate::art;
use crate::controls::Control;
use crate::render::Renderer;
use crate::skin::Skin;
use crate::ultra::{Opening, ultra_worn};

/// Axis-aligned rectangle in native face pixels (`[x0, y0, x1, y1]`, exclusive max).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FaceRect {
    pub x0: i32,
    pub y0: i32,
    pub x1: i32,
    pub y1: i32,
}

impl FaceRect {
    pub fn clamp(self, w: i32, h: i32) -> Option<Self> {
        let r = Self {
            x0: self.x0.clamp(0, w),
            y0: self.y0.clamp(0, h),
            x1: self.x1.clamp(0, w),
            y1: self.y1.clamp(0, h),
        };
        (r.x1 > r.x0 && r.y1 > r.y0).then_some(r)
    }

    pub fn intersects(self, other: Self) -> bool {
        self.x0 < other.x1 && other.x0 < self.x1 && self.y0 < other.y1 && other.y0 < self.y1
    }

    pub fn union(self, other: Self) -> Self {
        Self {
            x0: self.x0.min(other.x0),
            y0: self.y0.min(other.y0),
            x1: self.x1.max(other.x1),
            y1: self.y1.max(other.y1),
        }
    }
}

/// Top-level `manifest.json` describing the 4K flat-orthographic Cycles sprite pack.
#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct Manifest {
    pub format: String,
    pub projection: String,
    pub face: FaceSpec,
    pub sprites: HashMap<String, SpriteSpec>,
    pub controls: Vec<ControlSpec>,
    pub lamps: Vec<LampSpec>,
    /// The center of the QUALITY opening, in face pixels. Older packs bake the lamp into the face.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub quality_opening: Option<[f32; 2]>,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct FaceSpec {
    pub file: String,
    pub w: u32,
    pub h: u32,
    pub px_per_m: f32,
    pub px_per_unit: f32,
    pub faceplate_rect_px: [f32; 4],
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct SpriteSpec {
    pub file: String,
    pub kind: String,
    pub cell_w: u32,
    pub cell_h: u32,
    pub anchor: [f32; 2],
    #[serde(default)]
    pub body_r: Option<f32>,
    #[serde(default)]
    pub body_w: Option<f32>,
    #[serde(default)]
    pub body_h: Option<f32>,
    pub cols: u32,
    pub rows: u32,
    pub frames: u32,
    #[serde(default)]
    pub angles_deg: Vec<f32>,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct ControlSpec {
    pub param: String,
    pub label: String,
    pub kind: String,
    pub sprite: String,
    pub pos: [f32; 2],
    #[serde(default)]
    pub hit_r: Option<f32>,
    #[serde(default)]
    pub hit_w: Option<f32>,
    #[serde(default)]
    pub hit_h: Option<f32>,
    #[serde(default)]
    pub steps: Option<usize>,
    #[serde(default)]
    pub places: Vec<usize>,
    #[serde(default)]
    pub angles_deg: Vec<f32>,
    #[serde(default)]
    pub orient: Option<String>,
    #[serde(default)]
    pub colour: Option<String>,
    #[serde(default)]
    pub across: Option<bool>,
    #[serde(default)]
    pub default: f32,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct LampSpec {
    pub id: String,
    pub name: String,
    pub pos: [f32; 2],
    pub dome_r: f32,
    pub bezel_outer_r: f32,
    pub color_srgb: [u8; 3],
    pub core_srgb: [u8; 3],
    #[serde(default = "default_true")]
    pub faceted: bool,
    #[serde(default)]
    pub default_drive: f32,
}

fn default_true() -> bool {
    true
}

/// Decoded native 4K Cycles assets ready for pure-CPU compositing.
pub struct Panel3DAssets {
    pub manifest: Manifest,
    pub face: Pixmap,
    pub atlases: HashMap<String, Pixmap>,
}

impl std::fmt::Debug for Panel3DAssets {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Panel3DAssets")
            .field("face", &(self.face.width(), self.face.height()))
            .field("atlases", &self.atlases.len())
            .finish()
    }
}

impl Panel3DAssets {
    /// Load `manifest.json`, `face-3d.png`, and every sprite atlas from `dir`.
    pub fn load_from_dir(dir: &Path) -> Result<Self, String> {
        let manifest_text = std::fs::read_to_string(dir.join("manifest.json"))
            .map_err(|e| format!("read manifest.json: {e}"))?;
        let manifest: Manifest = serde_json::from_str(&manifest_text)
            .map_err(|e| format!("parse manifest.json: {e}"))?;
        let face_bytes = std::fs::read(dir.join(&manifest.face.file))
            .map_err(|e| format!("read {}: {e}", manifest.face.file))?;
        let face = Pixmap::decode_png(&face_bytes)
            .map_err(|e| format!("decode {}: {e}", manifest.face.file))?;
        let mut atlases = HashMap::with_capacity(manifest.sprites.len());
        for (key, sp) in &manifest.sprites {
            let bytes =
                std::fs::read(dir.join(&sp.file)).map_err(|e| format!("read {}: {e}", sp.file))?;
            let px = Pixmap::decode_png(&bytes).map_err(|e| format!("decode {}: {e}", sp.file))?;
            atlases.insert(key.clone(), px);
        }
        Ok(Self {
            manifest,
            face,
            atlases,
        })
    }
}

/// Live panel state (one normalized `0.0..=1.0` value per control in `manifest.controls`,
/// and one continuous `0.0..=1.0` brightness drive per lamp in `manifest.lamps`).
#[derive(Clone, Debug, PartialEq)]
pub struct Panel3DState {
    pub values: Vec<f32>,
    pub lamp_drives: Vec<f32>,
    /// Scene supplied by the caller for animation or hiding the opening. When absent, the
    /// renderer shows the resting indicator for the current QUALITY detent.
    pub quality_opening: Option<Opening>,
}

impl Panel3DState {
    pub fn from_defaults(manifest: &Manifest) -> Self {
        Self {
            values: manifest.controls.iter().map(|c| c.default).collect(),
            lamp_drives: manifest.lamps.iter().map(|l| l.default_drive).collect(),
            quality_opening: None,
        }
    }

    pub fn set_control(&mut self, manifest: &Manifest, param: &str, value: f32) {
        if let Some(i) = manifest.controls.iter().position(|c| c.param == param) {
            self.values[i] = value.clamp(0.0, 1.0);
        }
    }

    pub fn set_lamp(&mut self, manifest: &Manifest, id: &str, drive: f32) {
        if let Some(i) = manifest.lamps.iter().position(|l| l.id == id) {
            self.lamp_drives[i] = drive.clamp(0.0, 1.0);
        }
    }
}

/// Spatial studio lighting match (`vst-3d-ui` Section 5) so controls on the right sit naturally
/// in the same studio falloff as the anodized aluminum faceplate.
#[inline]
pub fn studio_light_gain(pos: [f32; 2], face_w: f32, face_h: f32) -> f32 {
    let u = (pos[0] / face_w.max(1.0)).clamp(0.0, 1.0);
    let v = (pos[1] / face_h.max(1.0)).clamp(0.0, 1.0);
    1.03 - 0.13 * u - 0.02 * v
}

/// 4-tap Catmull-Rom cubic interpolation weight (`a = -0.5`).
#[inline]
fn catmull_weights(t: f32) -> [f32; 4] {
    let t2 = t * t;
    let t3 = t2 * t;
    [
        -0.5 * t + t2 - 0.5 * t3,
        1.0 - 2.5 * t2 + 1.5 * t3,
        0.5 * t + 2.0 * t2 - 1.5 * t3,
        -0.5 * t2 + 0.5 * t3,
    ]
}

/// Exact `x.floor() as i32` for finite `x` within `i32` range without calling libm `floorf`.
#[inline(always)]
fn floor_i32(x: f32) -> i32 {
    let i = x as i32;
    i - i32::from(x < i as f32)
}

/// Round a non-negative `f32` to `u8` identically to `v.round().clamp(0.0, f32::from(max_v)) as u8`
/// without calling libm `roundf`.
#[inline(always)]
fn round_clamp_u8(v: f32, max_v: u8) -> u8 {
    let clamped = v.clamp(0.0, f32::from(max_v));
    let t = clamped as u32;
    (t + u32::from(clamped - t as f32 >= 0.5)) as u8
}

/// Sample premultiplied RGBA from one sprite cell `(ox, oy, cw, ch)` using 4x4 Catmull-Rom bicubic.
#[allow(clippy::too_many_arguments)]
#[inline]
fn sample_cell_catmull(
    atlas: &[[u8; 4]],
    atlas_w: i32,
    ox: i32,
    oy: i32,
    cw: i32,
    ch: i32,
    fx: f32,
    fy: f32,
) -> [f32; 4] {
    if fx < -1.0 || fy < -1.0 || fx > cw as f32 || fy > ch as f32 {
        return [0.0; 4];
    }
    let ix = floor_i32(fx);
    let iy = floor_i32(fy);
    let wx = catmull_weights(fx - ix as f32);
    let wy = catmull_weights(fy - iy as f32);

    let mut out = [0.0f32; 4];
    if ix >= 1 && ix <= cw - 3 && iy >= 1 && iy <= ch - 3 {
        let base_x = (ox + ix - 1) as usize;
        let base_y = (oy + iy - 1) as usize;
        let stride = atlas_w as usize;
        let [wx0, wx1, wx2, wx3] = wx;
        for (ky, &wy_k) in wy.iter().enumerate() {
            let row_start = (base_y + ky) * stride + base_x;
            let taps = &atlas[row_start..row_start + 4];
            let p0 = taps[0];
            let p1 = taps[1];
            let p2 = taps[2];
            let p3 = taps[3];
            let r0 = f32::from(p0[0]) * wx0
                + f32::from(p1[0]) * wx1
                + f32::from(p2[0]) * wx2
                + f32::from(p3[0]) * wx3;
            let r1 = f32::from(p0[1]) * wx0
                + f32::from(p1[1]) * wx1
                + f32::from(p2[1]) * wx2
                + f32::from(p3[1]) * wx3;
            let r2 = f32::from(p0[2]) * wx0
                + f32::from(p1[2]) * wx1
                + f32::from(p2[2]) * wx2
                + f32::from(p3[2]) * wx3;
            let r3 = f32::from(p0[3]) * wx0
                + f32::from(p1[3]) * wx1
                + f32::from(p2[3]) * wx2
                + f32::from(p3[3]) * wx3;
            out[0] += r0 * wy_k;
            out[1] += r1 * wy_k;
            out[2] += r2 * wy_k;
            out[3] += r3 * wy_k;
        }
    } else {
        for ky in 0..4 {
            let sy = (iy + ky - 1).clamp(0, ch - 1);
            let row_off = ((oy + sy) * atlas_w + ox) as usize;
            let wy_k = wy[ky as usize];
            let mut row = [0.0f32; 4];
            for kx in 0..4 {
                let sx = (ix + kx - 1).clamp(0, cw - 1);
                let px = atlas[row_off + sx as usize];
                let wx_k = wx[kx as usize];
                row[0] += f32::from(px[0]) * wx_k;
                row[1] += f32::from(px[1]) * wx_k;
                row[2] += f32::from(px[2]) * wx_k;
                row[3] += f32::from(px[3]) * wx_k;
            }
            out[0] += row[0] * wy_k;
            out[1] += row[1] * wy_k;
            out[2] += row[2] * wy_k;
            out[3] += row[3] * wy_k;
        }
    }
    // Clamp cubic ringing and enforce premultiplied alpha invariant (rgb <= a)
    let a = out[3].clamp(0.0, 255.0);
    [
        out[0].clamp(0.0, a),
        out[1].clamp(0.0, a),
        out[2].clamp(0.0, a),
        a,
    ]
}

/// Render a smooth continuous knob cell using Catmull-Rom bicubic angle-aligned crossfading
/// between adjacent frames `i0` and `i1`, with **locked cast shadow** outside `body_r` and
/// spatial studio lighting gain applied.
pub fn render_knob_smooth(
    atlas: &Pixmap,
    spec: &SpriteSpec,
    val: f32,
    light_gain: f32,
) -> Option<Pixmap> {
    let knob = KnobRows::new(atlas, spec, val, light_gain);
    let mut out = Pixmap::new(spec.cell_w, spec.cell_h)?;
    for (y, line) in out
        .data_mut()
        .chunks_exact_mut(spec.cell_w as usize * 4)
        .enumerate()
    {
        knob.row(line, y as i32);
    }
    Some(out)
}

/// Same as [`render_knob_smooth`], reusing `dst` in-place when its dimensions match `spec`.
pub(crate) fn render_knob_smooth_into(
    atlas: &Pixmap,
    spec: &SpriteSpec,
    val: f32,
    light_gain: f32,
    dst: &mut Option<Pixmap>,
) {
    let reuse = dst
        .as_ref()
        .is_some_and(|p| p.width() == spec.cell_w && p.height() == spec.cell_h);
    if !reuse {
        *dst = Pixmap::new(spec.cell_w, spec.cell_h);
    }
    let Some(out) = dst.as_mut() else {
        return;
    };
    let knob = KnobRows::new(atlas, spec, val, light_gain);
    for (y, line) in out
        .data_mut()
        .chunks_exact_mut(spec.cell_w as usize * 4)
        .enumerate()
    {
        if reuse {
            knob.row_overwrite(line, y as i32);
        } else {
            knob.row(line, y as i32);
        }
    }
}

/// [`render_knob_smooth`]'s cell one row at a time, so callers can share its
/// rows between threads. Each row writes only covered pixels: start from clear.
pub(crate) struct KnobRows<'a> {
    src: &'a [[u8; 4]],
    atlas_w: i32,
    cw: i32,
    ch: i32,
    from: [i32; 2],
    to: [i32; 2],
    t: f32,
    exact: bool,
    turns: [(f32, f32); 2],
    anchor: [f32; 2],
    ring: [f32; 2],
    r_inner_safe2: f32,
    r_outer_safe2: f32,
    light_gain: f32,
    gain_lut: [u8; 256],
    w0_lut: [f32; 256],
    w1_lut: [f32; 256],
}

impl<'a> KnobRows<'a> {
    pub(crate) fn new(atlas: &'a Pixmap, spec: &SpriteSpec, val: f32, light_gain: f32) -> Self {
        let cw = spec.cell_w as i32;
        let ch = spec.cell_h as i32;
        let frames = spec.frames.max(1);
        let cols = spec.cols.max(1);
        let fpos = val.clamp(0.0, 1.0) * (frames - 1) as f32;
        let i0 = (fpos.floor() as u32).min(frames - 1);
        let i1 = (i0 + 1).min(frames - 1);
        let t = (fpos - i0 as f32).clamp(0.0, 1.0);
        let at = |i: u32| [(i % cols) as i32 * cw, (i / cols) as i32 * ch];
        // Angle step between i0 and i1 (clockwise positive in screen coordinates)
        let step_deg = if spec.angles_deg.len() > i1 as usize {
            spec.angles_deg[i1 as usize] - spec.angles_deg[i0 as usize]
        } else {
            300.0 / (frames - 1).max(1) as f32
        };
        // To rotate frame i0 forward by +t*step_deg, inverse-sample at -t*step_deg.
        // To rotate frame i1 backward by -(1-t)*step_deg, inverse-sample at +(1-t)*step_deg.
        let body_r = spec.body_r.unwrap_or(cw as f32 * 0.30);
        let exact = i0 == i1 || t < 1e-4;
        let r_inner = body_r - 1.2;
        let r_outer = body_r + 1.2;
        let r_inner_safe = (r_inner - 1e-3).max(0.0);
        let r_outer_safe = r_outer + 1e-3;
        let mut gain_lut = [0u8; 256];
        for (i, slot) in gain_lut.iter_mut().enumerate() {
            *slot = round_clamp_u8(f32::from(i as u8) * light_gain, 255);
        }
        let mut w0_lut = [0.0f32; 256];
        let mut w1_lut = [0.0f32; 256];
        if !exact {
            let inv_t = 1.0 - t;
            for i in 0..256 {
                let f = f32::from(i as u8);
                w0_lut[i] = f * inv_t;
                w1_lut[i] = f * t;
            }
        }
        Self {
            src: atlas.data().as_chunks::<4>().0,
            atlas_w: atlas.width() as i32,
            cw,
            ch,
            from: at(i0),
            to: at(i1),
            t,
            // Fast path: exact frame hit (no rotation needed)
            exact,
            turns: [
                (-(t * step_deg)).to_radians().sin_cos(),
                ((1.0 - t) * step_deg).to_radians().sin_cos(),
            ],
            anchor: spec.anchor,
            ring: [r_inner, r_outer],
            r_inner_safe2: r_inner_safe * r_inner_safe,
            r_outer_safe2: r_outer_safe * r_outer_safe,
            light_gain,
            gain_lut,
            w0_lut,
            w1_lut,
        }
    }

    pub(crate) fn row(&self, dst: &mut [u8], y: i32) {
        self.row_impl::<false>(dst, y);
    }

    pub(crate) fn row_overwrite(&self, dst: &mut [u8], y: i32) {
        self.row_impl::<true>(dst, y);
    }

    #[inline]
    fn write_lit<const OVERWRITE: bool>(&self, dst: &mut [u8; 4], px: [f32; 4]) {
        let a = round_clamp_u8(px[3], 255);
        if a == 0 {
            if OVERWRITE {
                *dst = [0; 4];
            }
            return;
        }
        let lg = self.light_gain;
        *dst = [
            round_clamp_u8(px[0] * lg, a),
            round_clamp_u8(px[1] * lg, a),
            round_clamp_u8(px[2] * lg, a),
            a,
        ];
    }

    #[inline]
    fn row_unrot_span<const OVERWRITE: bool>(
        &self,
        dst_row: &mut [[u8; 4]],
        s0_row: &[[u8; 4]],
        s1_row: &[[u8; 4]],
    ) {
        let w0 = &self.w0_lut;
        let w1 = &self.w1_lut;
        for ((d, &p0), &p1) in dst_row.iter_mut().zip(s0_row).zip(s1_row) {
            if (p0[3] | p1[3]) == 0 {
                if OVERWRITE {
                    *d = [0; 4];
                }
                continue;
            }
            let px = [
                w0[usize::from(p0[0])] + w1[usize::from(p1[0])],
                w0[usize::from(p0[1])] + w1[usize::from(p1[1])],
                w0[usize::from(p0[2])] + w1[usize::from(p1[2])],
                w0[usize::from(p0[3])] + w1[usize::from(p1[3])],
            ];
            self.write_lit::<OVERWRITE>(d, px);
        }
    }

    fn row_impl<const OVERWRITE: bool>(&self, dst: &mut [u8], y: i32) {
        let (src, atlas_w, cw, ch, t) = (self.src, self.atlas_w, self.cw, self.ch, self.t);
        let [ox0, oy0] = self.from;
        let [ox1, oy1] = self.to;
        let cw_u = cw as usize;
        let dst_px = &mut dst.as_chunks_mut::<4>().0[..cw_u];
        let s0_base = ((oy0 + y) * atlas_w + ox0) as usize;
        let s0_row = &src[s0_base..s0_base + cw_u];

        if self.exact {
            let lut = &self.gain_lut;
            for (d, &s) in dst_px.iter_mut().zip(s0_row) {
                let a = s[3];
                if a == 0 {
                    if OVERWRITE {
                        *d = [0; 4];
                    }
                    continue;
                }
                *d = [
                    lut[usize::from(s[0])].min(a),
                    lut[usize::from(s[1])].min(a),
                    lut[usize::from(s[2])].min(a),
                    a,
                ];
            }
            return;
        }

        let s1_base = ((oy1 + y) * atlas_w + ox1) as usize;
        let s1_row = &src[s1_base..s1_base + cw_u];
        let [ax, ay] = self.anchor;
        let dy = y as f32 - ay;
        let dy2 = dy * dy;

        if dy2 >= self.r_outer_safe2 {
            self.row_unrot_span::<OVERWRITE>(dst_px, s0_row, s1_row);
            return;
        }

        let span = (self.r_outer_safe2 - dy2).sqrt();
        let x_lo = ((ax - span).floor() as i32).clamp(0, cw) as usize;
        let x_hi = ((ax + span).ceil() as i32 + 1).clamp(0, cw) as usize;

        if x_lo > 0 {
            self.row_unrot_span::<OVERWRITE>(&mut dst_px[..x_lo], &s0_row[..x_lo], &s1_row[..x_lo]);
        }

        let [(s0, c0), (s1, c1)] = self.turns;
        let [r_inner, r_outer] = self.ring;
        let w0 = &self.w0_lut;
        let w1 = &self.w1_lut;
        let inv_t = 1.0 - t;
        let (in_lo, in_hi) = if dy2 < self.r_inner_safe2 {
            let in_span = (self.r_inner_safe2 - dy2).sqrt();
            let lo = ((ax - in_span).ceil() as i32).clamp(x_lo as i32, x_hi as i32) as usize;
            let hi = ((ax + in_span).floor() as i32 + 1).clamp(lo as i32, x_hi as i32) as usize;
            (lo, hi)
        } else {
            (x_hi, x_hi)
        };

        let handle_ring = |dst_px: &mut [[u8; 4]], range: std::ops::Range<usize>| {
            for x in range {
                let dx = x as f32 - ax;
                let r2 = dx * dx + dy2;
                if r2 >= self.r_outer_safe2 {
                    let p0 = s0_row[x];
                    let p1 = s1_row[x];
                    if (p0[3] | p1[3]) == 0 {
                        if OVERWRITE {
                            dst_px[x] = [0; 4];
                        }
                        continue;
                    }
                    let unrot = [
                        w0[usize::from(p0[0])] + w1[usize::from(p1[0])],
                        w0[usize::from(p0[1])] + w1[usize::from(p1[1])],
                        w0[usize::from(p0[2])] + w1[usize::from(p1[2])],
                        w0[usize::from(p0[3])] + w1[usize::from(p1[3])],
                    ];
                    self.write_lit::<OVERWRITE>(&mut dst_px[x], unrot);
                    continue;
                }
                let fx0 = ax + dx * c0 - dy * s0;
                let fy0 = ay + dx * s0 + dy * c0;
                let fx1 = ax + dx * c1 - dy * s1;
                let fy1 = ay + dx * s1 + dy * c1;
                let c_p0 = sample_cell_catmull(src, atlas_w, ox0, oy0, cw, ch, fx0, fy0);
                let c_p1 = sample_cell_catmull(src, atlas_w, ox1, oy1, cw, ch, fx1, fy1);
                let rot = [
                    c_p0[0] * inv_t + c_p1[0] * t,
                    c_p0[1] * inv_t + c_p1[1] * t,
                    c_p0[2] * inv_t + c_p1[2] * t,
                    c_p0[3] * inv_t + c_p1[3] * t,
                ];
                let px = if r2 <= self.r_inner_safe2 {
                    rot
                } else {
                    let r = dx.hypot(dy);
                    if r <= r_inner {
                        rot
                    } else {
                        let p0 = s0_row[x];
                        let p1 = s1_row[x];
                        let unrot = [
                            w0[usize::from(p0[0])] + w1[usize::from(p1[0])],
                            w0[usize::from(p0[1])] + w1[usize::from(p1[1])],
                            w0[usize::from(p0[2])] + w1[usize::from(p1[2])],
                            w0[usize::from(p0[3])] + w1[usize::from(p1[3])],
                        ];
                        if r >= r_outer {
                            unrot
                        } else {
                            let k = ((r - r_inner) / (r_outer - r_inner)).clamp(0.0, 1.0);
                            let sm = k * k * (3.0 - 2.0 * k);
                            [
                                rot[0] * (1.0 - sm) + unrot[0] * sm,
                                rot[1] * (1.0 - sm) + unrot[1] * sm,
                                rot[2] * (1.0 - sm) + unrot[2] * sm,
                                rot[3] * (1.0 - sm) + unrot[3] * sm,
                            ]
                        }
                    }
                };
                self.write_lit::<OVERWRITE>(&mut dst_px[x], px);
            }
        };

        handle_ring(dst_px, x_lo..in_lo);
        // Tight interior loop: guaranteed strictly inside `r_inner`, zero branch/hypot overhead.
        for (offset, dst_cell) in dst_px[in_lo..in_hi].iter_mut().enumerate() {
            let x = in_lo + offset;
            let dx = x as f32 - ax;
            let fx0 = ax + dx * c0 - dy * s0;
            let fy0 = ay + dx * s0 + dy * c0;
            let fx1 = ax + dx * c1 - dy * s1;
            let fy1 = ay + dx * s1 + dy * c1;
            let c_p0 = sample_cell_catmull(src, atlas_w, ox0, oy0, cw, ch, fx0, fy0);
            let c_p1 = sample_cell_catmull(src, atlas_w, ox1, oy1, cw, ch, fx1, fy1);
            let rot = [
                c_p0[0] * inv_t + c_p1[0] * t,
                c_p0[1] * inv_t + c_p1[1] * t,
                c_p0[2] * inv_t + c_p1[2] * t,
                c_p0[3] * inv_t + c_p1[3] * t,
            ];
            self.write_lit::<OVERWRITE>(dst_cell, rot);
        }
        handle_ring(dst_px, in_hi..x_hi);

        if x_hi < cw_u {
            self.row_unrot_span::<OVERWRITE>(&mut dst_px[x_hi..], &s0_row[x_hi..], &s1_row[x_hi..]);
        }
    }
}

/// Extract one exact discrete cell from an atlas with spatial studio lighting gain applied,
/// reusing `dst` in-place when its dimensions match `spec`.
pub(crate) fn extract_cell_lit_into(
    atlas: &Pixmap,
    spec: &SpriteSpec,
    frame_idx: u32,
    light_gain: f32,
    dst: &mut Option<Pixmap>,
) {
    let reuse = dst
        .as_ref()
        .is_some_and(|p| p.width() == spec.cell_w && p.height() == spec.cell_h);
    if !reuse {
        *dst = Pixmap::new(spec.cell_w, spec.cell_h);
    }
    let Some(out) = dst.as_mut() else {
        return;
    };
    let cw = spec.cell_w as i32;
    let ch = spec.cell_h as i32;
    let cw_u = cw as usize;
    let cols = spec.cols.max(1);
    let idx = frame_idx.min(spec.frames.saturating_sub(1));
    let ox = (idx % cols) as i32 * cw;
    let oy = (idx / cols) as i32 * ch;
    let atlas_w = atlas.width() as i32;
    let src_px = atlas.data().as_chunks::<4>().0;
    let dst_px = out.data_mut().as_chunks_mut::<4>().0;
    let mut lut = [0u8; 256];
    for (i, slot) in lut.iter_mut().enumerate() {
        *slot = round_clamp_u8(f32::from(i as u8) * light_gain, 255);
    }

    for y in 0..ch {
        let s_row = ((oy + y) * atlas_w + ox) as usize;
        let d_row = y as usize * cw_u;
        let src_line = &src_px[s_row..s_row + cw_u];
        let dst_line = &mut dst_px[d_row..d_row + cw_u];
        for (d, &s) in dst_line.iter_mut().zip(src_line) {
            let a = s[3];
            if a == 0 {
                if reuse {
                    *d = [0; 4];
                }
                continue;
            }
            *d = [
                lut[usize::from(s[0])].min(a),
                lut[usize::from(s[1])].min(a),
                lut[usize::from(s[2])].min(a),
                a,
            ];
        }
    }
}

#[inline]
fn srgb_to_lin_exact(u: u8) -> f32 {
    let x = f32::from(u) / 255.0;
    if x <= 0.04045 {
        x / 12.92
    } else {
        ((x + 0.055) / 1.055).powf(2.4)
    }
}

fn srgb_to_lin_table() -> &'static [f32; 256] {
    static TABLE: OnceLock<[f32; 256]> = OnceLock::new();
    TABLE.get_or_init(|| std::array::from_fn(|i| srgb_to_lin_exact(i as u8)))
}

#[cfg(test)]
#[inline(always)]
fn srgb_to_lin(u: u8) -> f32 {
    srgb_to_lin_table()[usize::from(u)]
}

#[inline]
fn lin_to_srgb_exact(x: f32) -> u8 {
    let x = x.clamp(0.0, 1.0);
    let s = if x <= 0.003_130_8 {
        x * 12.92
    } else {
        1.055 * x.powf(1.0 / 2.4) - 0.055
    };
    (s * 255.0).round().clamp(0.0, 255.0) as u8
}

struct LinToSrgbLut {
    thresh: [f32; 257],
    hint: [u8; 1024],
}

fn lin_to_srgb_table() -> &'static LinToSrgbLut {
    static TABLE: OnceLock<LinToSrgbLut> = OnceLock::new();
    TABLE.get_or_init(|| {
        let mut thresh = [0.0f32; 257];
        thresh[0] = 0.0;
        thresh[256] = f32::INFINITY;
        let lo_bits = 0.0f32.to_bits();
        let hi_bits = 1.0f32.to_bits();
        for (k, slot) in thresh.iter_mut().enumerate().take(256).skip(1) {
            let target = k as u8;
            let mut l = lo_bits;
            let mut r = hi_bits;
            while l < r {
                let m = l + ((r - l) >> 1);
                if lin_to_srgb_exact(f32::from_bits(m)) >= target {
                    r = m;
                } else {
                    l = m + 1;
                }
            }
            *slot = f32::from_bits(l);
        }
        let mut hint = [0u8; 1024];
        for (idx, slot) in hint.iter_mut().enumerate() {
            let u = idx as f32 / 1023.0;
            // Conservative lower bound so the exact value is always >= hint[idx].
            let lo_x = (u * u * 0.999).clamp(0.0, 1.0);
            *slot = lin_to_srgb_exact(lo_x).saturating_sub(1);
        }
        LinToSrgbLut { thresh, hint }
    })
}

#[cfg(test)]
#[inline(always)]
fn lin_to_srgb(x: f32) -> u8 {
    if x <= 0.0 {
        return 0;
    }
    if x >= 1.0 {
        return 255;
    }
    if x <= 0.003_130_8 {
        return round_clamp_u8((x * 12.92) * 255.0, 255);
    }
    let lut = lin_to_srgb_table();
    let idx = ((x.sqrt() * 1023.0) as usize).min(1023);
    let mut k = usize::from(lut.hint[idx]);
    while x >= lut.thresh[k + 1] {
        k += 1;
    }
    k as u8
}

/// Filmic highlight rolloff compressing linear peaks above `0.85` cleanly without hard clipping.
#[inline]
fn filmic_rolloff(v: f32) -> f32 {
    if v <= 0.85 {
        v.max(0.0)
    } else {
        let e = v - 0.85;
        0.85 + (0.15 * e) / (0.15 + e)
    }
}

#[inline]
fn smoothstep_f32(e0: f32, e1: f32, x: f32) -> f32 {
    let t = ((x - e0) / (e1 - e0).max(1e-6)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// Copy-only lamp geometry so callers can transform coordinates without cloning `LampSpec`'s
/// owned strings.
#[derive(Clone, Copy, Debug)]
pub(crate) struct LampParams {
    pub pos: [f32; 2],
    pub dome_r: f32,
    pub bezel_outer_r: f32,
    pub color_srgb: [u8; 3],
    pub core_srgb: [u8; 3],
    pub faceted: bool,
}

impl LampParams {
    pub(crate) fn from_spec(spec: &LampSpec) -> Self {
        Self {
            pos: spec.pos,
            dome_r: spec.dome_r,
            bezel_outer_r: spec.bezel_outer_r,
            color_srgb: spec.color_srgb,
            core_srgb: spec.core_srgb,
            faceted: spec.faceted,
        }
    }

    pub(crate) fn dirty_rect(self) -> FaceRect {
        let reach = (self.bezel_outer_r * 3.8).ceil() as i32 + 4;
        let cx = self.pos[0].round() as i32;
        let cy = self.pos[1].round() as i32;
        FaceRect {
            x0: cx - reach,
            y0: cy - reach,
            x1: cx + reach,
            y1: cy + reach,
        }
    }
}

/// Compute the dirty bounding rectangle of a linear-light lamp on the 4K canvas.
pub fn lamp_dirty_rect(lamp: &LampSpec) -> FaceRect {
    LampParams::from_spec(lamp).dirty_rect()
}

/// Physically-based multi-brightness linear-light lamp shader (`vst-3d-ui` Section 5).
/// Renders directly onto `frame` inside `clip` in linear RGB (`sRGB -> linear -> sRGB`).
pub fn render_lamp_linear(frame: &mut Pixmap, lamp: &LampSpec, drive: f32, clip: FaceRect) {
    render_lamp_params_with_radius(
        lamp.bezel_outer_r * 3.8,
        frame,
        LampParams::from_spec(lamp),
        drive,
        clip,
    );
}

pub(crate) fn render_lamp_with_radius(
    max_r: f32,
    frame: &mut Pixmap,
    lamp: &LampSpec,
    drive: f32,
    clip: FaceRect,
) {
    render_lamp_params_with_radius(max_r, frame, LampParams::from_spec(lamp), drive, clip);
}

pub(crate) fn render_lamp_params(frame: &mut Pixmap, lamp: LampParams, drive: f32, clip: FaceRect) {
    render_lamp_params_with_radius(lamp.bezel_outer_r * 3.8, frame, lamp, drive, clip);
}

fn render_lamp_params_with_radius(
    max_r: f32,
    frame: &mut Pixmap,
    lamp: LampParams,
    drive: f32,
    clip: FaceRect,
) {
    let b = drive.clamp(0.0, 1.0);
    if b <= 0.004 {
        return;
    }
    let fw = frame.width() as i32;
    let fh = frame.height() as i32;
    let rect = lamp.dirty_rect();
    let Some(area) = FaceRect {
        x0: rect.x0.max(clip.x0),
        y0: rect.y0.max(clip.y0),
        x1: rect.x1.min(clip.x1),
        y1: rect.y1.min(clip.y1),
    }
    .clamp(fw, fh) else {
        return;
    };

    let srgb_lut = srgb_to_lin_table();
    let lin_lut = lin_to_srgb_table();
    let col = [
        srgb_lut[usize::from(lamp.color_srgb[0])],
        srgb_lut[usize::from(lamp.color_srgb[1])],
        srgb_lut[usize::from(lamp.color_srgb[2])],
    ];
    let core_col = [
        srgb_lut[usize::from(lamp.core_srgb[0])],
        srgb_lut[usize::from(lamp.core_srgb[1])],
        srgb_lut[usize::from(lamp.core_srgb[2])],
    ];

    let cx = lamp.pos[0];
    let cy = lamp.pos[1];
    let dome_r = lamp.dome_r;
    let bez_r = lamp.bezel_outer_r;
    let sigma = dome_r * 1.15;
    let max_r2 = max_r * max_r;

    // Incandescent core shifts in smoothly only at high drive (b > 0.35)
    let hot_shift = smoothstep_f32(0.35, 1.0, b);
    let spill_drive = b.powf(1.65);

    let lin_to_srgb_from = |x: f32, orig: u8| -> u8 {
        if x <= 0.0 {
            return 0;
        }
        if x >= 1.0 {
            return 255;
        }
        let o = usize::from(orig);
        if x >= lin_lut.thresh[o] && x < lin_lut.thresh[o + 1] {
            return orig;
        }
        if o < 255 && x >= lin_lut.thresh[o + 1] && x < lin_lut.thresh[o + 2] {
            return orig + 1;
        }
        if x <= 0.003_130_8 {
            return round_clamp_u8((x * 12.92) * 255.0, 255);
        }
        let idx = ((x.sqrt() * 1023.0) as usize).min(1023);
        let mut k = usize::from(lin_lut.hint[idx]);
        while x >= lin_lut.thresh[k + 1] {
            k += 1;
        }
        k as u8
    };

    let pixels = frame.data_mut().as_chunks_mut::<4>().0;
    let fw_u = fw as usize;
    for y in area.y0..area.y1 {
        let dy = y as f32 + 0.5 - cy;
        let dy2 = dy * dy;
        if dy2 >= max_r2 {
            continue;
        }
        let span = (max_r2 - dy2).sqrt();
        let x_lo = ((cx - span - 0.5).floor() as i32).max(area.x0);
        let x_hi = ((cx + span - 0.5).ceil() as i32 + 1).min(area.x1);
        if x_hi <= x_lo {
            continue;
        }
        let row_off = y as usize * fw_u;
        let row = &mut pixels[row_off + x_lo as usize..row_off + x_hi as usize];
        for (ox, px) in row.iter_mut().enumerate() {
            let x = x_lo + ox as i32;
            let dx = x as f32 + 0.5 - cx;
            let r2 = dx * dx + dy2;
            if r2 >= max_r2 {
                continue;
            }
            // The distance and fractional power affect rounding at sRGB thresholds.
            let r = dx.hypot(dy);
            if r >= max_r {
                continue;
            }
            let base = [
                srgb_lut[usize::from(px[0])],
                srgb_lut[usize::from(px[1])],
                srgb_lut[usize::from(px[2])],
            ];
            let base_luma = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2];

            let mut add = [0.0f32; 3];
            if r > bez_r + 1.0 {
                // Fast path (~85% of lamp area): outer grazing spill only (bez_out == 1.0).
                let d = r - bez_r;
                let inv_sq = 1.0 / (1.0 + (d / sigma).powf(2.25));
                let outer_fade = 1.0 - smoothstep_f32(max_r * 0.72, max_r, r);
                let steel_mod = (0.35 + 1.15 * base_luma.min(0.18))
                    * (1.0 - 0.55 * smoothstep_f32(0.25, 0.70, base_luma));
                let spill = inv_sq * outer_fade * 0.28 * spill_drive * steel_mod;
                add[0] = col[0] * spill;
                add[1] = col[1] * spill;
                add[2] = col[2] * spill;
            } else {
                if r <= dome_r + 1.2 {
                    // 1. Inside translucent faceted jewel / epoxy dome:
                    let rn = (r / dome_r).clamp(0.0, 1.0);
                    let edge_cov = 1.0 - smoothstep_f32(dome_r - 1.0, dome_r + 1.2, r);
                    let nz = (1.0 - rn * rn).max(0.0).sqrt();
                    // Spherical subsurface scattering
                    let sss = nz.powf(0.55) * (0.48 + 0.85 * b) * b;
                    // Lower-edge internal refraction crescent (classic illuminated glass jewel rim!)
                    let lower = (dy / dome_r + 0.15).clamp(0.0, 1.0);
                    let crescent = smoothstep_f32(0.40, 0.90, rn) * lower * 0.42 * b;
                    // Subtle facet sparkle modulation (12-fold cut ruby jewel facets when faceted)
                    let facet = if lamp.faceted {
                        let ang = dy.atan2(dx);
                        0.90 + 0.16 * (ang * 12.0).cos().abs()
                    } else {
                        1.0
                    };
                    // Compact central filament / semiconductor die
                    let die = (-(rn / 0.34).powi(2)).exp() * (0.55 + 1.55 * hot_shift) * b;

                    for c in 0..3 {
                        let body_emit = col[c] * (sss * facet + crescent);
                        let die_col = col[c] * (1.0 - hot_shift) + core_col[c] * hot_shift;
                        add[c] += (body_emit + die_col * die) * edge_cov;
                    }
                }

                if r > dome_r - 1.0 && r <= bez_r + 1.0 {
                    // 2. Bezel preservation: keep dark/chrome bezel visibly intact with subtle inner-lip catchlight
                    let lip = 1.0 - smoothstep_f32(dome_r, dome_r + (bez_r - dome_r) * 0.45, r);
                    let bez_mask = smoothstep_f32(dome_r - 0.8, dome_r + 0.8, r);
                    let catch_str = lip * bez_mask * 0.24 * spill_drive * (0.4 + 1.2 * base_luma);
                    for c in 0..3 {
                        add[c] += col[c] * catch_str;
                    }
                }

                if r > bez_r - 1.0 {
                    // 3. Panel grazing spill: tight inverse-square (1 / (1 + (d/sigma)^2.25)) * b^1.65
                    //    modulated by underlying steel luminance so white silkscreen stays crisp!
                    let d = (r - bez_r).max(0.0);
                    let inv_sq = 1.0 / (1.0 + (d / sigma).powf(2.25));
                    let outer_fade = 1.0 - smoothstep_f32(max_r * 0.72, max_r, r);
                    let bez_out = smoothstep_f32(bez_r - 0.8, bez_r + 1.0, r);
                    // Modulate gently by steel luminance, clamping bright silkscreen spill
                    let steel_mod = (0.35 + 1.15 * base_luma.min(0.18))
                        * (1.0 - 0.55 * smoothstep_f32(0.25, 0.70, base_luma));
                    let spill = inv_sq * outer_fade * bez_out * 0.28 * spill_drive * steel_mod;
                    for c in 0..3 {
                        add[c] += col[c] * spill;
                    }
                }
            }

            // 4. Filmic highlight rolloff -> back to sRGB
            px[0] = lin_to_srgb_from(filmic_rolloff(base[0] + add[0]), px[0]);
            px[1] = lin_to_srgb_from(filmic_rolloff(base[1] + add[1]), px[1]);
            px[2] = lin_to_srgb_from(filmic_rolloff(base[2] + add[2]), px[2]);
            px[3] = 255;
        }
    }
}

const SWAR_LO_MASK: u64 = 0x00ff_00ff_00ff_00ff;
const SWAR_HALF_128: u64 = 0x0080_0080_0080_0080;
const SWAR_CARRY_256: u64 = 0x0100_0100_0100_0100;

#[inline(always)]
fn unpack4(px: [u8; 4]) -> u64 {
    let v = u64::from(u32::from_le_bytes(px));
    (v | (v << 24)) & SWAR_LO_MASK
}

#[inline(always)]
fn pack4(v: u64) -> [u8; 4] {
    (((v & 0x00ff_00ff) | ((v >> 24) & 0xff00_ff00)) as u32).to_le_bytes()
}

/// Branchless 4x16-bit SWAR premultiplied source-over blend, bit-identical to
/// `s[c].saturating_add(((d[c] * keep + 128 + ((d[c] * keep + 128) >> 8)) >> 8) as u8)`.
#[inline(always)]
fn blend_over_swar(d: [u8; 4], s: [u8; 4], a: u8) -> [u8; 4] {
    let keep = u64::from(255 - a);
    let prod = unpack4(d) * keep + SWAR_HALF_128;
    let blend = ((prod + ((prod >> 8) & SWAR_LO_MASK)) >> 8) & SWAR_LO_MASK;
    let sum = unpack4(s) + blend;
    let sat = ((sum & SWAR_CARRY_256) >> 8) * 0xff;
    pack4((sum | sat) & SWAR_LO_MASK)
}

/// Premultiplied source-over blit of `src` onto `dst` at `(at_x, at_y)`, clipped to `clip`.
fn composite_clipped(dst: &mut Pixmap, src: &Pixmap, at_x: i32, at_y: i32, clip: FaceRect) {
    let dw = dst.width() as i32;
    let dh = dst.height() as i32;
    let sw = src.width() as i32;
    let sh = src.height() as i32;
    let x0 = clip.x0.max(0).max(at_x);
    let y0 = clip.y0.max(0).max(at_y);
    let x1 = clip.x1.min(dw).min(at_x + sw);
    let y1 = clip.y1.min(dh).min(at_y + sh);
    if x1 <= x0 || y1 <= y0 {
        return;
    }
    let sd = src.data().as_chunks::<4>().0;
    let dd = dst.data_mut().as_chunks_mut::<4>().0;
    let n = (x1 - x0) as usize;
    let sw_u = sw as usize;
    let dw_u = dw as usize;
    for y in y0..y1 {
        let s_row = (y - at_y) as usize * sw_u + (x0 - at_x) as usize;
        let d_row = y as usize * dw_u + x0 as usize;
        let s_slice = &sd[s_row..s_row + n];
        let d_slice = &mut dd[d_row..d_row + n];
        let (s_chunks, s_rem) = s_slice.as_chunks::<4>();
        let (d_chunks, d_rem) = d_slice.as_chunks_mut::<4>();
        for (dc, sc) in d_chunks.iter_mut().zip(s_chunks) {
            if (sc[0][3] | sc[1][3] | sc[2][3] | sc[3][3]) == 0 {
                continue;
            }
            if (sc[0][3] & sc[1][3] & sc[2][3] & sc[3][3]) == 255 {
                *dc = *sc;
                continue;
            }
            for (d, &s) in dc.iter_mut().zip(sc) {
                match s[3] {
                    0 => {}
                    255 => *d = s,
                    a => *d = blend_over_swar(*d, s, a),
                }
            }
        }
        for (d, &s) in d_rem.iter_mut().zip(s_rem) {
            match s[3] {
                0 => {}
                255 => *d = s,
                a => *d = blend_over_swar(*d, s, a),
            }
        }
    }
}

/// Restore static `face-3d.png` pixels inside `clip` into `dst`.
fn restore_face_rect(dst: &mut Pixmap, face: &Pixmap, clip: FaceRect) {
    let w = dst.width() as i32;
    let h = dst.height() as i32;
    let Some(r) = clip.clamp(w, h) else { return };
    if r.x0 == 0 && r.y0 == 0 && r.x1 == w && r.y1 == h {
        dst.data_mut().copy_from_slice(face.data());
        return;
    }
    let stride = w as usize * 4;
    let n = (r.x1 - r.x0) as usize * 4;
    let src = face.data();
    let dd = dst.data_mut();
    for y in r.y0..r.y1 {
        let off = y as usize * stride + r.x0 as usize * 4;
        dd[off..off + n].copy_from_slice(&src[off..off + n]);
    }
}

/// Cached per-control rendered pixmap so static knobs/switches cost 0 ms!
struct ControlCache {
    last_val: Option<f32>,
    pixmap: Option<Pixmap>,
    rect: FaceRect,
}

/// High-FPS native 4K Cycles panel compositor with dirty-rect tracking and per-control caches.
pub struct Panel3DRenderer {
    assets: Panel3DAssets,
    frame: Pixmap,
    caches: Vec<ControlCache>,
    has_prev: bool,
    prev_values: Vec<f32>,
    prev_lamp_drives: Vec<f32>,
    prev_quality_opening: Option<Opening>,
    quality: Option<QualityOpening>,
    sprite_falloff: [f32; 2],
}

struct QualityOpening {
    painter: Renderer,
    control: usize,
    switch: Control,
    scale: f64,
    origin: (f64, f64),
    shown: Option<Opening>,
    layers: Vec<(i32, i32, Pixmap)>,
}

impl QualityOpening {
    fn new(manifest: &Manifest) -> Option<Self> {
        let [x, y] = manifest.quality_opening?;
        let control = manifest
            .controls
            .iter()
            .position(|c| c.param == "quality")?;
        let switch = *Arrangement::official()
            .controls
            .iter()
            .find(|c| c.param == "quality")?;
        let scale = f64::from(manifest.face.px_per_unit);
        Some(Self {
            painter: Renderer::for_parts(Skin::Worn, scale),
            control,
            switch,
            scale,
            origin: (f64::from(x) / scale, f64::from(y) / scale),
            shown: None,
            layers: Vec::new(),
        })
    }

    fn paint_switch(&mut self, pos: [f32; 2], value: f32) -> Option<(i32, i32, Pixmap)> {
        let mut layer = art::control_worn(&self.switch, f64::from(value), 0.0);
        layer.origin = (
            f64::from(pos[0]) / self.scale,
            f64::from(pos[1]) / self.scale,
        );
        self.painter.paint_layer(&layer)
    }

    fn rect(&self) -> Option<FaceRect> {
        let (x, y, pixels) = self.layers.first()?;
        Some(FaceRect {
            x0: *x,
            y0: *y,
            x1: x + pixels.width() as i32,
            y1: y + pixels.height() as i32,
        })
    }

    fn update(&mut self, state: &Panel3DState) -> Option<FaceRect> {
        let opening = state.quality_opening.unwrap_or_else(|| {
            let value = state.values.get(self.control).copied().unwrap_or(0.5);
            match (value.clamp(0.0, 1.0) * 2.0).round() as u32 {
                0 => Opening {
                    hamster: 1.0,
                    asleep: 1.0,
                    ..Opening::default()
                },
                1 => Opening {
                    lamp: 1.0,
                    ..Opening::default()
                },
                _ => Opening {
                    coil: 1.0,
                    ..Opening::default()
                },
            }
        });
        if self.shown == Some(opening) {
            return None;
        }
        let previous = self.rect();
        self.shown = Some(opening);
        self.layers.clear();
        if !opening.hidden {
            self.layers
                .extend(ultra_worn(&opening).into_iter().filter_map(|mut layer| {
                    layer.origin = self.origin;
                    self.painter.paint_layer(&layer)
                }));
        }
        previous
            .into_iter()
            .chain(self.rect())
            .reduce(FaceRect::union)
    }
}

impl std::fmt::Debug for Panel3DRenderer {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Panel3DRenderer")
            .field("size", &(self.frame.width(), self.frame.height()))
            .field("controls", &self.caches.len())
            .finish()
    }
}

impl Panel3DRenderer {
    pub fn new(assets: Panel3DAssets) -> Self {
        Self::with_sprite_falloff(assets, [1.0, 1.0])
    }

    /// Match reusable sprites to the measured falloff from the top to the bottom of this face.
    pub fn with_sprite_falloff(assets: Panel3DAssets, sprite_falloff: [f32; 2]) -> Self {
        let frame = assets.face.clone();
        let quality = QualityOpening::new(&assets.manifest);
        let caches = assets
            .manifest
            .controls
            .iter()
            .map(|c| {
                let rect = Self::control_rect(&assets.manifest, c);
                ControlCache {
                    last_val: None,
                    pixmap: None,
                    rect,
                }
            })
            .collect();
        let n_controls = assets.manifest.controls.len();
        let n_lamps = assets.manifest.lamps.len();
        Self {
            assets,
            frame,
            caches,
            has_prev: false,
            prev_values: Vec::with_capacity(n_controls),
            prev_lamp_drives: Vec::with_capacity(n_lamps),
            prev_quality_opening: None,
            quality,
            sprite_falloff,
        }
    }

    pub fn manifest(&self) -> &Manifest {
        &self.assets.manifest
    }

    pub fn frame(&self) -> &Pixmap {
        &self.frame
    }

    pub fn invalidate_all(&mut self) {
        self.has_prev = false;
    }

    fn control_rect(manifest: &Manifest, c: &ControlSpec) -> FaceRect {
        let Some(sp) = manifest.sprites.get(&c.sprite) else {
            return FaceRect {
                x0: 0,
                y0: 0,
                x1: 0,
                y1: 0,
            };
        };
        let x0 = (c.pos[0] - sp.anchor[0]).round() as i32;
        let y0 = (c.pos[1] - sp.anchor[1]).round() as i32;
        FaceRect {
            x0,
            y0,
            x1: x0 + sp.cell_w as i32,
            y1: y0 + sp.cell_h as i32,
        }
    }

    fn update_control_cache(&mut self, idx: usize, val: f32) {
        if self.caches[idx]
            .last_val
            .is_some_and(|v| (v - val).abs() < 1e-6)
            && self.caches[idx].pixmap.is_some()
        {
            return;
        }
        let c = &self.assets.manifest.controls[idx];
        if let Some(quality) = &mut self.quality
            && quality.control == idx
            && let Some((x, y, px)) = quality.paint_switch(c.pos, val)
        {
            self.caches[idx] = ControlCache {
                rect: FaceRect {
                    x0: x,
                    y0: y,
                    x1: x + px.width() as i32,
                    y1: y + px.height() as i32,
                },
                last_val: Some(val),
                pixmap: Some(px),
            };
            return;
        }
        let Some(sp) = self.assets.manifest.sprites.get(&c.sprite) else {
            return;
        };
        let Some(atlas) = self.assets.atlases.get(&c.sprite) else {
            return;
        };
        let face_h = self.assets.manifest.face.h as f32;
        let v = (c.pos[1] / face_h).clamp(0.0, 1.0);
        let [top, bottom] = self.sprite_falloff;
        let gain = studio_light_gain(c.pos, self.assets.manifest.face.w as f32, face_h)
            * (top + (bottom - top) * v);
        let cache = &mut self.caches[idx];
        match c.kind.as_str() {
            "knob" => render_knob_smooth_into(atlas, sp, val, gain, &mut cache.pixmap),
            "selector" => {
                let steps = c.steps.unwrap_or(sp.frames as usize).max(2);
                let frame_idx = (val.clamp(0.0, 1.0) * (steps - 1) as f32).round() as u32;
                extract_cell_lit_into(atlas, sp, frame_idx, gain, &mut cache.pixmap);
            }
            "rocker" => {
                let frame_idx = u32::from(val >= 0.5);
                extract_cell_lit_into(atlas, sp, frame_idx, gain, &mut cache.pixmap);
            }
            "toggle" => {
                let frame_idx = (val.clamp(0.0, 1.0) * 2.0).round() as u32;
                extract_cell_lit_into(atlas, sp, frame_idx, gain, &mut cache.pixmap);
            }
            _ => extract_cell_lit_into(atlas, sp, 0, gain, &mut cache.pixmap),
        }
        cache.last_val = Some(val);
    }

    fn state_matches_prev(&self, state: &Panel3DState) -> bool {
        self.has_prev
            && self.prev_quality_opening == state.quality_opening
            && self.prev_values == state.values
            && self.prev_lamp_drives == state.lamp_drives
    }

    fn record_prev(&mut self, state: &Panel3DState) {
        self.prev_values.clear();
        self.prev_values.extend_from_slice(&state.values);
        self.prev_lamp_drives.clear();
        self.prev_lamp_drives.extend_from_slice(&state.lamp_drives);
        self.prev_quality_opening = state.quality_opening;
        self.has_prev = true;
    }

    /// Render only changed controls & lamps, appending the exact face-space dirty rects into `out`
    /// without heap allocation when `out` has sufficient capacity.
    pub fn render_dirty_into(&mut self, state: &Panel3DState, out: &mut Vec<FaceRect>) {
        out.clear();
        let fw = self.frame.width() as i32;
        let fh = self.frame.height() as i32;
        let full = FaceRect {
            x0: 0,
            y0: 0,
            x1: fw,
            y1: fh,
        };

        if self.state_matches_prev(state) {
            return;
        }

        if !self.has_prev {
            out.push(full);
            for i in 0..self.caches.len() {
                let v = state.values.get(i).copied().unwrap_or(0.0);
                self.update_control_cache(i, v);
            }
        } else {
            for i in 0..self.caches.len() {
                let v = state.values.get(i).copied().unwrap_or(0.0);
                let pv = self.prev_values.get(i).copied().unwrap_or(0.0);
                if (v - pv).abs() > 1e-6 {
                    self.update_control_cache(i, v);
                    if let Some(r) = self.caches[i].rect.clamp(fw, fh) {
                        out.push(r);
                    }
                }
            }
            for (i, lamp) in self.assets.manifest.lamps.iter().enumerate() {
                let b = state.lamp_drives.get(i).copied().unwrap_or(0.0);
                let pb = self.prev_lamp_drives.get(i).copied().unwrap_or(0.0);
                if (b - pb).abs() > 1e-4
                    && let Some(r) = lamp_dirty_rect(lamp).clamp(fw, fh)
                {
                    out.push(r);
                }
            }
        }

        if let Some(rect) = self
            .quality
            .as_mut()
            .and_then(|quality| quality.update(state))
            && let Some(rect) = rect.clamp(fw, fh)
        {
            out.push(rect);
        }

        self.record_prev(state);
        if out.is_empty() {
            return;
        }

        // Merge overlapping/adjacent dirty rects in-place.
        merge_rects_in_place(out, 8);
        for &clip in out.iter() {
            restore_face_rect(&mut self.frame, &self.assets.face, clip);
            for cache in &self.caches {
                if cache.rect.intersects(clip)
                    && let Some(px) = &cache.pixmap
                {
                    composite_clipped(&mut self.frame, px, cache.rect.x0, cache.rect.y0, clip);
                }
            }
            if let Some(quality) = &self.quality
                && quality.rect().is_some_and(|rect| rect.intersects(clip))
            {
                for (x, y, pixels) in &quality.layers {
                    composite_clipped(&mut self.frame, pixels, *x, *y, clip);
                }
            }
            for (i, lamp) in self.assets.manifest.lamps.iter().enumerate() {
                let drive = state.lamp_drives.get(i).copied().unwrap_or(0.0);
                if drive > 0.004 && lamp_dirty_rect(lamp).intersects(clip) {
                    render_lamp_linear(&mut self.frame, lamp, drive, clip);
                }
            }
        }
    }

    /// Render only changed controls & lamps, returning the exact face-space dirty rects.
    /// Returns an empty `Vec` in `< 0.05 ms` when nothing changed!
    pub fn render_dirty(&mut self, state: &Panel3DState) -> Vec<FaceRect> {
        let mut out = Vec::new();
        self.render_dirty_into(state, &mut out);
        out
    }
}

fn merge_rects_in_place(rects: &mut Vec<FaceRect>, pad: i32) {
    'outer: loop {
        for i in 0..rects.len() {
            for j in (i + 1)..rects.len() {
                let a = rects[i];
                let b = rects[j];
                if a.x0 - pad < b.x1 && b.x0 - pad < a.x1 && a.y0 - pad < b.y1 && b.y0 - pad < a.y1
                {
                    rects[i] = a.union(b);
                    rects.swap_remove(j);
                    continue 'outer;
                }
            }
        }
        break;
    }
}

#[inline(always)]
fn unpack_rgb_16(px: [u8; 4]) -> u64 {
    let v = u64::from(u32::from_le_bytes(px));
    (v & 0x00ff_00ff) | ((v & 0x0000_ff00) << 24)
}

#[allow(clippy::too_many_arguments)]
#[inline(always)]
fn bilerp_0rgb(
    p00: [u8; 4],
    p10: [u8; 4],
    p01: [u8; 4],
    p11: [u8; 4],
    wx: u64,
    iwx: u64,
    wy: u64,
    iwy: u64,
) -> u32 {
    let h0 = unpack_rgb_16(p00) * iwx + unpack_rgb_16(p10) * wx;
    let h1 = unpack_rgb_16(p01) * iwx + unpack_rgb_16(p11) * wx;
    // Place B in bits 0..16 and R in bits 32..48 so one 64-bit multiply-add handles both lanes.
    let h0_br = ((h0 >> 16) & 0xffff) | ((h0 & 0xffff) << 32);
    let h1_br = ((h1 >> 16) & 0xffff) | ((h1 & 0xffff) << 32);
    let br_sum = h0_br * iwy + h1_br * wy;
    let r = ((br_sum >> 32) as u32) & 0x00ff_0000;
    let b = ((br_sum >> 16) as u32) & 0xff;
    let g = (((h0 >> 32) * iwy + (h1 >> 32) * wy) >> 16) as u32;
    r | (g << 8) | b
}

#[inline(always)]
fn rgba_to_0rgb(s: [u8; 4]) -> u32 {
    u32::from_le_bytes(s).swap_bytes() >> 8
}

#[inline(always)]
fn unpack_brg_16(px: [u8; 4]) -> u64 {
    // Lane 0 (0..16): B, Lane 1 (16..32): R, Lane 2 (32..48): G
    let v = u64::from(u32::from_le_bytes(px));
    ((v >> 16) & 0xff) | ((v & 0xff) << 16) | ((v & 0xff00) << 24)
}

#[inline(always)]
fn lerp_1d_0rgb(p0: [u8; 4], p1: [u8; 4], w: u64, iw: u64) -> u32 {
    let sum = unpack_brg_16(p0) * iw + unpack_brg_16(p1) * w;
    (((sum >> 8) as u32) & 0x00ff_00ff) | (((sum >> 32) as u32) & 0xff00)
}

/// Inline 16.16 fixed-point bilinear dirty-rect blit directly from 4K `Pixmap` into a `softbuffer`
/// `0x00RRGGBB` `u32` buffer (with 1:1 fast copy when sizes match), writing scaled destination
/// damage rectangles `[x, y, w, h]` into `out_damage` with zero allocations when capacity suffices.
pub fn blit_dirty_to_u32_into(
    src: &Pixmap,
    dirty: &[FaceRect],
    dst: &mut [u32],
    dst_w: u32,
    dst_h: u32,
    out_damage: &mut Vec<[u32; 4]>,
) {
    out_damage.clear();
    let sw = src.width();
    let sh = src.height();
    let spx = src.data().as_chunks::<4>().0;
    if dst_w == 0 || dst_h == 0 || sw == 0 || sh == 0 || dst.len() < (dst_w * dst_h) as usize {
        return;
    }

    if sw == dst_w && sh == dst_h {
        let sw_u = sw as usize;
        for &r in dirty {
            let Some(r) = r.clamp(sw as i32, sh as i32) else {
                continue;
            };
            let x0 = r.x0 as usize;
            let x1 = r.x1 as usize;
            for y in r.y0..r.y1 {
                let row = y as usize * sw_u;
                let s_row = &spx[row + x0..row + x1];
                let d_row = &mut dst[row + x0..row + x1];
                for (d, &s) in d_row.iter_mut().zip(s_row) {
                    *d = rgba_to_0rgb(s);
                }
            }
            out_damage.push([
                r.x0 as u32,
                r.y0 as u32,
                (r.x1 - r.x0) as u32,
                (r.y1 - r.y0) as u32,
            ]);
        }
        return;
    }

    // 16.16 fixed-point bilinear downscale/upscale over only the dirty destination rects
    let step_x = ((u64::from(sw) << 16) / u64::from(dst_w)) as u32;
    let step_y = ((u64::from(sh) << 16) / u64::from(dst_h)) as u32;
    let max_sx = sw - 1;
    let max_sy = sh - 1;
    let max_sx_u = max_sx as usize;
    let sw_u = sw as usize;
    let dst_w_u = dst_w as usize;
    let scale_x = dst_w as f32 / sw as f32;
    let scale_y = dst_h as f32 / sh as f32;
    let exact_int_x = (step_x & 0xffff) == 0;
    let step_x_int = (step_x >> 16) as usize;

    for &r in dirty {
        let dx0 = ((r.x0 as f32 * scale_x).floor() as i32 - 1).clamp(0, dst_w as i32) as u32;
        let dy0 = ((r.y0 as f32 * scale_y).floor() as i32 - 1).clamp(0, dst_h as i32) as u32;
        let dx1 = ((r.x1 as f32 * scale_x).ceil() as i32 + 1).clamp(0, dst_w as i32) as u32;
        let dy1 = ((r.y1 as f32 * scale_y).ceil() as i32 + 1).clamp(0, dst_h as i32) as u32;
        if dx1 <= dx0 || dy1 <= dy0 {
            continue;
        }
        // Largest `dx` in `dx0..dx1` whose `sx0 = (dx * step_x) >> 16` is strictly `< max_sx`
        // so `sx1 == sx0 + 1` holds without clamping.
        let inner_end = if step_x == 0 {
            dx1
        } else {
            let limit = (u64::from(max_sx) << 16).div_ceil(u64::from(step_x));
            dx1.min(limit as u32).max(dx0)
        };
        let mut fy = dy0.saturating_mul(step_y);
        for dy in dy0..dy1 {
            let sy0 = (fy >> 16).min(max_sy);
            let sy1 = (sy0 + 1).min(max_sy);
            let wy = u64::from((fy >> 8) & 0xff);
            let iwy = 256 - wy;
            fy = fy.saturating_add(step_y);
            let r0 = &spx[sy0 as usize * sw_u..(sy0 as usize + 1) * sw_u];
            let r1 = &spx[sy1 as usize * sw_u..(sy1 as usize + 1) * sw_u];
            let drow = dy as usize * dst_w_u;

            if exact_int_x && step_x_int >= 1 {
                let n_fit = (sw_u.saturating_sub(dx0 as usize * step_x_int)) / step_x_int;
                let fast_n = ((dx1 - dx0) as usize).min(n_fit);
                let fast_end = dx0 as usize + fast_n;
                let s_start = dx0 as usize * step_x_int;
                let s_end = s_start + fast_n * step_x_int;
                let d_fast = &mut dst[drow + dx0 as usize..drow + fast_end];
                if wy == 0 {
                    for (d, c0) in d_fast
                        .iter_mut()
                        .zip(r0[s_start..s_end].chunks_exact(step_x_int))
                    {
                        *d = rgba_to_0rgb(c0[0]);
                    }
                } else {
                    for ((d, c0), c1) in d_fast
                        .iter_mut()
                        .zip(r0[s_start..s_end].chunks_exact(step_x_int))
                        .zip(r1[s_start..s_end].chunks_exact(step_x_int))
                    {
                        *d = lerp_1d_0rgb(c0[0], c1[0], wy, iwy);
                    }
                }
                if fast_end < dx1 as usize {
                    let mut sx = fast_end * step_x_int;
                    for d in &mut dst[drow + fast_end..drow + dx1 as usize] {
                        let s = sx.min(max_sx_u);
                        sx = sx.saturating_add(step_x_int);
                        *d = if wy == 0 {
                            rgba_to_0rgb(r0[s])
                        } else {
                            lerp_1d_0rgb(r0[s], r1[s], wy, iwy)
                        };
                    }
                }
                continue;
            }

            let mut fx = dx0.saturating_mul(step_x);
            let d_inner = &mut dst[drow + dx0 as usize..drow + inner_end as usize];
            if wy == 0 {
                for d in d_inner {
                    let sx0 = (fx >> 16) as usize;
                    let wx = u64::from((fx >> 8) & 0xff);
                    let iwx = 256 - wx;
                    fx = fx.wrapping_add(step_x);
                    *d = lerp_1d_0rgb(r0[sx0], r0[sx0 + 1], wx, iwx);
                }
            } else {
                for d in d_inner {
                    let sx0 = (fx >> 16) as usize;
                    let wx = u64::from((fx >> 8) & 0xff);
                    let iwx = 256 - wx;
                    fx = fx.wrapping_add(step_x);
                    *d = bilerp_0rgb(r0[sx0], r0[sx0 + 1], r1[sx0], r1[sx0 + 1], wx, iwx, wy, iwy);
                }
            }
            if inner_end < dx1 {
                let d_tail = &mut dst[drow + inner_end as usize..drow + dx1 as usize];
                for d in d_tail {
                    let sx0 = ((fx >> 16) as usize).min(max_sx_u);
                    let sx1 = (sx0 + 1).min(max_sx_u);
                    let wx = u64::from((fx >> 8) & 0xff);
                    let iwx = 256 - wx;
                    fx = fx.saturating_add(step_x);
                    *d = bilerp_0rgb(r0[sx0], r0[sx1], r1[sx0], r1[sx1], wx, iwx, wy, iwy);
                }
            }
        }
        out_damage.push([dx0, dy0, dx1 - dx0, dy1 - dy0]);
    }
}

/// Inline 16.16 fixed-point bilinear dirty-rect blit directly from 4K `Pixmap` into a `softbuffer`
/// `0x00RRGGBB` `u32` buffer (with 1:1 fast copy when sizes match). Returns scaled destination
/// damage rectangles `[x, y, w, h]` ready for `buffer.present_with_damage(&damage)`.
pub fn blit_dirty_to_u32(
    src: &Pixmap,
    dirty: &[FaceRect],
    dst: &mut [u32],
    dst_w: u32,
    dst_h: u32,
) -> Vec<[u32; 4]> {
    let mut out_damage = Vec::with_capacity(dirty.len());
    blit_dirty_to_u32_into(src, dirty, dst, dst_w, dst_h, &mut out_damage);
    out_damage
}

/// Active drag session keeping an **unquantized** `accum: f32` so discrete selectors NEVER lock up
/// on small mouse movements (`vst-3d-ui` Section 5).
#[derive(Clone, Copy, Debug)]
pub struct ActiveDrag {
    pub control_idx: usize,
    pub accum: f32,
    pub moved_px: f32,
}

/// Interactive input controller for the 3D panel supporting continuous knobs, unquantized
/// discrete selector drags (vertical + horizontal + single-click cycle + scroll wheel),
/// rockers, and 3-way toggles.
#[derive(Clone, Debug, Default)]
pub struct DragController {
    pub active: Option<ActiveDrag>,
}

impl DragController {
    pub fn hit_test(manifest: &Manifest, fx: f32, fy: f32) -> Option<usize> {
        for (i, c) in manifest.controls.iter().enumerate() {
            let dx = fx - c.pos[0];
            let dy = fy - c.pos[1];
            let hit = if let Some(r) = c.hit_r {
                dx.hypot(dy) <= r
            } else {
                let hw = c.hit_w.unwrap_or(60.0) * 0.5 + 6.0;
                let hh = c.hit_h.unwrap_or(60.0) * 0.5 + 6.0;
                dx.abs() <= hw && dy.abs() <= hh
            };
            if hit {
                return Some(i);
            }
        }
        None
    }

    pub fn begin_drag(
        &mut self,
        manifest: &Manifest,
        state: &mut Panel3DState,
        fx: f32,
        fy: f32,
    ) -> Option<usize> {
        let idx = Self::hit_test(manifest, fx, fy)?;
        let c = &manifest.controls[idx];
        match c.kind.as_str() {
            "rocker" => {
                state.values[idx] = if state.values[idx] >= 0.5 { 0.0 } else { 1.0 };
                Some(idx)
            }
            "toggle" => {
                let dx = fx - c.pos[0];
                let dy = fy - c.pos[1];
                let across = c.across.unwrap_or(false);
                let nut = 16.0 * manifest.face.px_per_unit;
                state.values[idx] = if across {
                    if dx < -nut {
                        0.0
                    } else if dx > nut {
                        1.0
                    } else {
                        0.5
                    }
                } else if dy < -nut {
                    1.0
                } else if dy > nut {
                    0.0
                } else {
                    0.5
                };
                Some(idx)
            }
            _ => {
                self.active = Some(ActiveDrag {
                    control_idx: idx,
                    accum: state.values[idx],
                    moved_px: 0.0,
                });
                Some(idx)
            }
        }
    }

    /// Apply incremental mouse movement `(dx, dy)` in logical pixels without re-reading quantized values.
    pub fn update_drag(
        &mut self,
        manifest: &Manifest,
        state: &mut Panel3DState,
        dx: f32,
        dy: f32,
        shift: bool,
    ) {
        let Some(drag) = &mut self.active else {
            return;
        };
        let c = &manifest.controls[drag.control_idx];
        drag.moved_px += dx.hypot(dy);
        let sens = if shift { 0.0005 } else { 0.0042 };
        // Support both vertical + horizontal drag on selectors (dx - dy); vertical on knobs (-dy)
        let delta = if c.kind == "selector" {
            (dx - dy) * sens * 1.4
        } else {
            -dy * sens
        };
        drag.accum = (drag.accum + delta).clamp(0.0, 1.0);
        if let Some(steps) = c.steps.filter(|&s| s >= 2) {
            let n = (steps - 1) as f32;
            state.values[drag.control_idx] = (drag.accum * n).round() / n;
        } else {
            state.values[drag.control_idx] = drag.accum;
        }
    }

    /// Release drag; a crisp click (< 4 px travel) on a discrete selector cycles to the next detent!
    pub fn end_drag(&mut self, manifest: &Manifest, state: &mut Panel3DState) {
        if let Some(drag) = self.active.take() {
            let c = &manifest.controls[drag.control_idx];
            if c.kind == "selector"
                && drag.moved_px < 4.0
                && let Some(steps) = c.steps.filter(|&s| s >= 2)
            {
                let cur = (state.values[drag.control_idx] * (steps - 1) as f32).round() as usize;
                let next = (cur + 1) % steps;
                state.values[drag.control_idx] = next as f32 / (steps - 1) as f32;
            }
        }
    }

    /// Scroll wheel step: exact `±1 / (steps - 1)` on discrete selectors/toggles, smooth on knobs.
    pub fn scroll(
        manifest: &Manifest,
        state: &mut Panel3DState,
        fx: f32,
        fy: f32,
        delta_steps: f32,
        shift: bool,
    ) -> bool {
        let Some(idx) = Self::hit_test(manifest, fx, fy) else {
            return false;
        };
        let c = &manifest.controls[idx];
        if let Some(steps) = c.steps.filter(|&s| s >= 2) {
            let n = (steps - 1) as f32;
            let step = if delta_steps > 0.0 { 1.0 } else { -1.0 };
            let cur = (state.values[idx] * n).round();
            state.values[idx] = (cur + step).clamp(0.0, n) / n;
        } else if c.kind == "rocker" {
            state.values[idx] = if delta_steps > 0.0 { 1.0 } else { 0.0 };
        } else {
            let step = if shift { 0.004 } else { 0.025 };
            state.values[idx] = (state.values[idx] + delta_steps * step).clamp(0.0, 1.0);
        }
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn test_manifest() -> Manifest {
        Manifest {
            format: "ca72-3d-sprite-pack-v1".into(),
            projection: "flat-orthographic-0deg".into(),
            face: FaceSpec {
                file: "face-3d.png".into(),
                w: 3840,
                h: 1135,
                px_per_m: 5396.97,
                px_per_unit: 1.18081,
                faceplate_rect_px: [85.0, 153.5, 3755.0, 1092.0],
            },
            sprites: HashMap::new(),
            controls: vec![ControlSpec {
                param: "osc1_range".into(),
                label: "OSC 1 RANGE".into(),
                kind: "selector".into(),
                sprite: "knob_pointer".into(),
                pos: [800.0, 350.0],
                hit_r: Some(70.0),
                hit_w: None,
                hit_h: None,
                steps: Some(6),
                places: vec![0, 1, 2, 3, 4, 5],
                angles_deg: vec![-83.75, -50.25, -16.75, 16.75, 50.25, 83.75],
                orient: None,
                colour: None,
                across: None,
                default: 0.4,
            }],
            lamps: vec![LampSpec {
                id: "power".into(),
                name: "POWER".into(),
                pos: [100.0, 100.0],
                dome_r: 16.0,
                bezel_outer_r: 24.0,
                color_srgb: [255, 36, 18],
                core_srgb: [255, 224, 170],
                faceted: true,
                default_drive: 0.9,
            }],
            quality_opening: None,
        }
    }

    #[test]
    fn discrete_selector_drag_never_locks_up_on_tiny_deltas() {
        let m = test_manifest();
        let mut s = Panel3DState::from_defaults(&m);
        let mut ctl = DragController::default();
        ctl.begin_drag(&m, &mut s, 800.0, 350.0);
        // 80 tiny 1-pixel horizontal drags: a naive quantized drag would round back to 0.4 forever!
        for _ in 0..80 {
            ctl.update_drag(&m, &mut s, 1.0, 0.0, false);
        }
        assert!(
            s.values[0] > 0.79,
            "unquantized accum must advance across detents, got {}",
            s.values[0]
        );
        ctl.end_drag(&m, &mut s);
        // Single click cycles to the next detent
        let before = s.values[0];
        ctl.begin_drag(&m, &mut s, 800.0, 350.0);
        ctl.end_drag(&m, &mut s);
        assert_ne!(s.values[0], before, "single click must cycle selector");
    }

    #[test]
    fn lamp_spill_matches_the_linear_light_formula_across_1001_drives() {
        // A patch starting at the bezel samples both spill paths. A fractional
        // center exposes distance rounding that can change the final byte.
        let mut lamp = test_manifest().lamps.remove(0);
        lamp.pos = [3654.61 - 3584.0, 656.65 - 680.0];
        lamp.bezel_outer_r = 23.62;
        lamp.dome_r = 15.94;
        let mut frame = Pixmap::new(96, 40).unwrap();
        let clip = FaceRect {
            x0: 0,
            y0: 0,
            x1: 96,
            y1: 40,
        };
        let base = [37, 40, 42].map(srgb_to_lin_exact);
        let luma = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2];
        let steel =
            (0.35 + 1.15 * luma.min(0.18)) * (1.0 - 0.55 * smoothstep_f32(0.25, 0.70, luma));
        let bezel = lamp.bezel_outer_r;
        let reach = bezel * 3.8;
        let sigma = lamp.dome_r * 1.15;
        for step in 0..=1000 {
            let drive = step as f32 / 1000.0;
            frame.fill(resvg::tiny_skia::Color::from_rgba8(37, 40, 42, 255));
            render_lamp_linear(&mut frame, &lamp, drive, clip);
            for (i, pixel) in frame.pixels().iter().enumerate() {
                let dx = (i % 96) as f32 + 0.5 - lamp.pos[0];
                let dy = (i / 96) as f32 + 0.5 - lamp.pos[1];
                let r = dx.hypot(dy);
                let d = (r - bezel).max(0.0);
                let falloff = 1.0 / (1.0 + (d / sigma).powf(2.25));
                let fade = 1.0 - smoothstep_f32(reach * 0.72, reach, r);
                let outside = smoothstep_f32(bezel - 0.8, bezel + 1.0, r);
                let spill = falloff * fade * outside * 0.28 * drive.powf(1.65) * steel;
                // The red channel of the test lamp is at full intensity.
                let expected = if drive <= 0.004 {
                    37
                } else {
                    lin_to_srgb_exact(filmic_rolloff(base[0] + spill))
                };
                assert_eq!(pixel.red(), expected, "drive={drive}, pixel={i}");
            }
        }
    }

    #[test]
    fn linear_light_lamp_preserves_bezel_and_scales_with_drive() {
        let m = test_manifest();
        let lamp = &m.lamps[0];
        let mut dark = Pixmap::new(200, 200).expect("pixmap");
        let mut mid = Pixmap::new(200, 200).expect("pixmap");
        let mut full = Pixmap::new(200, 200).expect("pixmap");
        for p in [&mut dark, &mut mid, &mut full] {
            p.fill(resvg::tiny_skia::Color::from_rgba8(24, 24, 24, 255));
        }
        let clip = FaceRect {
            x0: 0,
            y0: 0,
            x1: 200,
            y1: 200,
        };
        render_lamp_linear(&mut dark, lamp, 0.0, clip);
        render_lamp_linear(&mut mid, lamp, 0.35, clip);
        render_lamp_linear(&mut full, lamp, 1.0, clip);
        let center_r = |p: &Pixmap| p.pixel(100, 100).map_or(0, |c| c.red());
        assert_eq!(center_r(&dark), 24);
        assert!(center_r(&mid) > center_r(&dark) + 80);
        assert!(center_r(&full) > center_r(&mid));
        // Far outside spill stays clean
        assert_eq!(full.pixel(5, 5).map_or(0, |c| c.red()), 24);
    }

    #[test]
    fn fixed_point_dirty_blit_matches_dimensions_and_damage() {
        let mut src = Pixmap::new(64, 32).expect("src");
        src.fill(resvg::tiny_skia::Color::from_rgba8(200, 100, 50, 255));
        let mut dst = vec![0u32; 32 * 16];
        let dmg = blit_dirty_to_u32(
            &src,
            &[FaceRect {
                x0: 8,
                y0: 4,
                x1: 40,
                y1: 20,
            }],
            &mut dst,
            32,
            16,
        );
        assert_eq!(dmg.len(), 1);
        assert_eq!(dst[6 * 32 + 10], (200 << 16) | (100 << 8) | 50);
    }

    #[test]
    fn swar_blend_over_matches_scalar_exhaustively() {
        for a in 1u8..=254 {
            let keep = 255 - u16::from(a);
            for d in 0u8..=255 {
                let dst = [d, 255 - d, d.wrapping_mul(7), d ^ 0x55];
                let src = [a / 2, a, 240, a];
                let got = blend_over_swar(dst, src, a);
                for c in 0..4 {
                    let prod = u16::from(dst[c]) * keep + 128;
                    let blend = ((prod + (prod >> 8)) >> 8) as u8;
                    let expected = src[c].saturating_add(blend);
                    assert_eq!(got[c], expected, "a={a} c={c}");
                }
            }
        }
    }

    #[test]
    fn srgb_luts_match_exact_powf_across_all_thresholds() {
        for u in 0u8..=255 {
            assert_eq!(srgb_to_lin(u).to_bits(), srgb_to_lin_exact(u).to_bits());
        }
        let lut = lin_to_srgb_table();
        // Check around every threshold +-8 ULPs and across 20,000 samples in [0, 1].
        for &th in &lut.thresh[1..256] {
            let bits = th.to_bits();
            for delta in -8i32..=8 {
                let x = f32::from_bits(bits.wrapping_add_signed(delta));
                assert_eq!(lin_to_srgb(x), lin_to_srgb_exact(x), "x={x:?}");
            }
        }
        for i in 0..=20_000 {
            let x = i as f32 / 20_000.0;
            assert_eq!(lin_to_srgb(x), lin_to_srgb_exact(x), "x={x:?}");
        }
        assert_eq!(lin_to_srgb(-0.1), 0);
        assert_eq!(lin_to_srgb(1.5), 255);
    }

    #[test]
    fn swar_bilinear_and_1d_blit_match_scalar_reference() {
        let pixels = [
            [17u8, 83, 211, 255],
            [244, 19, 128, 255],
            [99, 200, 5, 255],
            [12, 155, 250, 255],
        ];
        for wx in [0u64, 1, 64, 127, 128, 255] {
            let iwx = 256 - wx;
            for wy in [0u64, 1, 63, 128, 200, 255] {
                let iwy = 256 - wy;
                let got = bilerp_0rgb(pixels[0], pixels[1], pixels[2], pixels[3], wx, iwx, wy, iwy);
                let w00 = (iwx * iwy) as u32;
                let w10 = (wx * iwy) as u32;
                let w01 = (iwx * wy) as u32;
                let w11 = (wx * wy) as u32;
                let r = (u32::from(pixels[0][0]) * w00
                    + u32::from(pixels[1][0]) * w10
                    + u32::from(pixels[2][0]) * w01
                    + u32::from(pixels[3][0]) * w11)
                    >> 16;
                let g = (u32::from(pixels[0][1]) * w00
                    + u32::from(pixels[1][1]) * w10
                    + u32::from(pixels[2][1]) * w01
                    + u32::from(pixels[3][1]) * w11)
                    >> 16;
                let b = (u32::from(pixels[0][2]) * w00
                    + u32::from(pixels[1][2]) * w10
                    + u32::from(pixels[2][2]) * w01
                    + u32::from(pixels[3][2]) * w11)
                    >> 16;
                assert_eq!(got, (r << 16) | (g << 8) | b, "wx={wx} wy={wy}");
                if wx == 0 {
                    let got_1d = lerp_1d_0rgb(pixels[0], pixels[2], wy, iwy);
                    assert_eq!(got_1d, got, "1d wy={wy}");
                }
            }
        }
    }
}
