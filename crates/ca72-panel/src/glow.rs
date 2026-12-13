//! Phosphor light drawn by code, not by SVG filters (decisions.md R-LFO): a stroke's or a
//! disc's coverage as a mask, blurred by three box passes (a Gaussian's likeness, its spread
//! `sigma` pixels), then laid in a colour. resvg's blurs cost milliseconds a scope (the mock-ups'
//! 9.6 ms a screen at 0.44, 35 ms at 0.87); these a fraction of one, so that a scope's trace is
//! drawn again as a knob turns.

use std::cell::RefCell;

use resvg::tiny_skia::{
    FillRule, LineCap, LineJoin, Paint, Path, PathBuilder, Pixmap, Stroke, Transform,
};

/// Maximum element count kept per pooled coverage buffer (~24 MiB) so thread-local scratch
/// stays bounded while covering 4K/5K scopes and overlays without reallocation.
const MAX_POOLED_FLOATS: usize = 6_000_000;
const MAX_POOLED_COV_BUFS: usize = 4;
const MAX_POOLED_PIXELS: usize = 6_000_000;

struct GlowScratch {
    /// Pooled coverage buffers whose elements are guaranteed to be `0.0`.
    cov_pool: Vec<Vec<f32>>,
    blur_tmp: Vec<f32>,
    blur_sums: Vec<f32>,
    raster: Option<Pixmap>,
    raster_dirty: [usize; 4],
}

impl GlowScratch {
    const fn new() -> Self {
        Self {
            cov_pool: Vec::new(),
            blur_tmp: Vec::new(),
            blur_sums: Vec::new(),
            raster: None,
            raster_dirty: [0; 4],
        }
    }

    fn take_cov(&mut self, len: usize) -> Vec<f32> {
        let mut buf = self.cov_pool.pop().unwrap_or_default();
        // Pooled buffers are already zeroed over `0..buf.len()`.
        if buf.len() < len {
            buf.resize(len, 0.0);
        } else {
            buf.truncate(len);
        }
        buf
    }

    fn put_cov(&mut self, mut buf: Vec<f32>, w: usize, dirty: Option<[usize; 4]>) {
        if buf.capacity() <= MAX_POOLED_FLOATS && self.cov_pool.len() < MAX_POOLED_COV_BUFS {
            if let Some([x0, y0, x1, y1]) = dirty {
                for y in y0..y1 {
                    let off = y * w;
                    buf[off + x0..off + x1].fill(0.0);
                }
            }
            self.cov_pool.push(buf);
        }
    }

    fn raster_for(&mut self, w: u32, h: u32, next_dirty: [usize; 4]) -> Option<&mut Pixmap> {
        let reuse = self
            .raster
            .as_ref()
            .is_some_and(|p| p.width() == w && p.height() == h);
        if reuse {
            if let Some(p) = self.raster.as_mut() {
                let [x0, y0, x1, y1] = self.raster_dirty;
                if x0 < x1 && y0 < y1 {
                    let stride = w as usize * 4;
                    let data = p.data_mut();
                    for y in y0..y1 {
                        let off = y * stride;
                        data[off + x0 * 4..off + x1 * 4].fill(0);
                    }
                }
            }
        } else {
            self.raster = Some(Pixmap::new(w, h)?);
        }
        self.raster_dirty = next_dirty;
        self.raster.as_mut()
    }
}

thread_local! {
    #[allow(clippy::missing_const_for_thread_local)]
    static SCRATCH: RefCell<GlowScratch> = const { RefCell::new(GlowScratch::new()) };
}

/// Round a finite float to `u8` identically to `v.round().min(255.0) as u8` (round-half-away-from-zero
/// for non-negative values, clamping negative values to 0 and values >= 255 to 255) without a libm call.
#[inline(always)]
fn round_clamped_u8(v: f32) -> u8 {
    let clamped = v.clamp(0.0, 255.0);
    let t = clamped as u32;
    (t + u32::from(clamped - t as f32 >= 0.5)) as u8
}

/// A coverage mask `w` by `h` pixels.
pub(crate) struct Coverage {
    w: usize,
    h: usize,
    a: Vec<f32>,
    /// None means every sample is zero. Otherwise all writes, including blur
    /// residue, lie inside this half-open rectangle, which is cleared on drop.
    dirty: Option<[usize; 4]>,
}

impl Drop for Coverage {
    fn drop(&mut self) {
        let buf = std::mem::take(&mut self.a);
        let w = self.w;
        let dirty = self.dirty;
        let _ = SCRATCH.try_with(|cell| {
            if let Ok(mut scratch) = cell.try_borrow_mut() {
                scratch.put_cov(buf, w, dirty);
            }
        });
    }
}

impl Coverage {
    pub(crate) fn new(w: u32, h: u32) -> Self {
        let len = w as usize * h as usize;
        let a = SCRATCH
            .try_with(|cell| {
                cell.try_borrow_mut()
                    .map(|mut scratch| scratch.take_cov(len))
                    .unwrap_or_else(|_| vec![0.0; len])
            })
            .unwrap_or_else(|_| vec![0.0; len]);
        Self {
            w: w as usize,
            h: h as usize,
            a,
            dirty: None,
        }
    }

    fn record_dirty(&mut self, rect: [usize; 4]) {
        self.dirty = Some(match self.dirty {
            Some([x0, y0, x1, y1]) => [
                x0.min(rect[0]),
                y0.min(rect[1]),
                x1.max(rect[2]),
                y1.max(rect[3]),
            ],
            None => rect,
        });
    }

    /// Register the write before exposing only the affected samples.
    fn rows_mut(&mut self, rect: [usize; 4]) -> impl Iterator<Item = &mut [f32]> {
        self.record_dirty(rect);
        let [x0, y0, x1, y1] = rect;
        self.a[y0 * self.w..y1 * self.w]
            .chunks_exact_mut(self.w)
            .map(move |row| &mut row[x0..x1])
    }

    fn padded_rect(&self, left: f32, top: f32, right: f32, bottom: f32, pad: f32) -> [usize; 4] {
        let x0 = ((left - pad).floor() as i32).clamp(0, self.w as i32) as usize;
        let y0 = ((top - pad).floor() as i32).clamp(0, self.h as i32) as usize;
        let x1 = ((right + pad).ceil() as i32).clamp(0, self.w as i32) as usize;
        let y1 = ((bottom + pad).ceil() as i32).clamp(0, self.h as i32) as usize;
        [x0, y0, x1, y1]
    }

    /// `path` stroked `width` pixels wide into it, at `alpha`.
    pub(crate) fn stroke(&mut self, path: &Path, width: f32, alpha: f32) {
        let (w, h) = (self.w as u32, self.h as u32);
        if w == 0 || h == 0 {
            return;
        }
        let b = path.bounds();
        let rect = self.padded_rect(b.left(), b.top(), b.right(), b.bottom(), width * 0.5 + 3.0);
        if rect[0] >= rect[2] || rect[1] >= rect[3] {
            return;
        }
        let stroke = Stroke {
            width,
            line_cap: LineCap::Round,
            line_join: LineJoin::Round,
            ..Stroke::default()
        };
        let mut paint = Paint::default();
        paint.set_color_rgba8(255, 255, 255, 255);
        paint.anti_alias = true;
        SCRATCH.with(|cell| {
            let mut scratch = cell.borrow_mut();
            let Some(p) = scratch.raster_for(w, h, rect) else {
                return;
            };
            p.stroke_path(path, &paint, &stroke, Transform::identity(), None);
            self.add_pixmap_alpha_rect(p.data(), alpha, rect);
            if self.w * self.h > MAX_POOLED_PIXELS {
                scratch.raster = None;
                scratch.raster_dirty = [0; 4];
            }
        });
    }

    /// A disc of radius `r` about (`x`, `y`) filled into it, at `alpha`.
    pub(crate) fn disc(&mut self, (x, y): (f32, f32), r: f32, alpha: f32) {
        let (w, h) = (self.w as u32, self.h as u32);
        if w == 0 || h == 0 {
            return;
        }
        let rad = r.max(0.1);
        let rect = self.padded_rect(x - rad, y - rad, x + rad, y + rad, 3.0);
        if rect[0] >= rect[2] || rect[1] >= rect[3] {
            return;
        }
        let Some(path) = PathBuilder::from_circle(x, y, rad) else {
            return;
        };
        let mut paint = Paint::default();
        paint.set_color_rgba8(255, 255, 255, 255);
        paint.anti_alias = true;
        SCRATCH.with(|cell| {
            let mut scratch = cell.borrow_mut();
            let Some(p) = scratch.raster_for(w, h, rect) else {
                return;
            };
            p.fill_path(
                &path,
                &paint,
                FillRule::Winding,
                Transform::identity(),
                None,
            );
            self.add_pixmap_alpha_rect(p.data(), alpha, rect);
            if self.w * self.h > MAX_POOLED_PIXELS {
                scratch.raster = None;
                scratch.raster_dirty = [0; 4];
            }
        });
    }

    fn add_pixmap_alpha_rect(&mut self, rgba: &[u8], alpha: f32, [x0, y0, x1, y1]: [usize; 4]) {
        let pixels = rgba.as_chunks::<4>().0;
        let w = self.w;
        let mut lut = [0.0f32; 256];
        for (i, slot) in lut.iter_mut().enumerate() {
            *slot = f32::from(i as u8) / 255.0 * alpha;
        }
        for (y, dst_row) in (y0..y1).zip(self.rows_mut([x0, y0, x1, y1])) {
            let off = y * w;
            let src_row = &pixels[off + x0..off + x1];
            let (d_chunks, d_rem) = dst_row.as_chunks_mut::<4>();
            let (s_chunks, s_rem) = src_row.as_chunks::<4>();
            for (dc, sc) in d_chunks.iter_mut().zip(s_chunks) {
                if (sc[0][3] | sc[1][3] | sc[2][3] | sc[3][3]) == 0 {
                    continue;
                }
                for (d, px) in dc.iter_mut().zip(sc) {
                    let s = px[3];
                    if s != 0 {
                        *d = (*d + lut[usize::from(s)]).min(1.0);
                    }
                }
            }
            for (d, px) in d_rem.iter_mut().zip(s_rem) {
                let s = px[3];
                if s != 0 {
                    *d = (*d + lut[usize::from(s)]).min(1.0);
                }
            }
        }
    }

    /// Blurred, about `sigma` pixels (three box passes each way).
    pub(crate) fn blur(&mut self, sigma: f32) {
        if sigma < 0.3 || self.w == 0 || self.h == 0 {
            return;
        }
        // (Three boxes' widths for a Gaussian's sigma.)
        let r = (((12.0 * sigma * sigma / 3.0 + 1.0).sqrt() - 1.0) / 2.0)
            .round()
            .max(1.0) as usize;
        let Some([x0, y0, _, _]) = self.dirty else {
            return;
        };
        // Leading zeros can be skipped beyond the three kernels' reach.
        // Sliding sums may retain rounding residue all the way to the right
        // and bottom edges. Later passes read that residue back into the glow.
        let spread = 3 * r;
        let w = self.w;
        let rect = [
            x0.saturating_sub(spread),
            y0.saturating_sub(spread),
            w,
            self.h,
        ];
        self.dirty = Some(rect);
        let rw = rect[2] - rect[0];
        let rh = rect[3] - rect[1];
        let tmp_len = rw * rh;
        SCRATCH.with(|cell| {
            let mut scratch = cell.borrow_mut();
            let GlowScratch {
                blur_tmp,
                blur_sums,
                ..
            } = &mut *scratch;
            if blur_tmp.len() < tmp_len {
                blur_tmp.resize(tmp_len, 0.0);
            }
            if blur_sums.len() < rw {
                blur_sums.resize(rw, 0.0);
            }
            let tmp = &mut blur_tmp[..tmp_len];
            let sums = &mut blur_sums[..rw];
            for _ in 0..3 {
                box_pass_horiz_rect(&self.a, w, tmp, rect, r);
                box_pass_vert_rect(tmp, &mut self.a, w, rect, r, sums);
            }
            if blur_tmp.capacity() > MAX_POOLED_FLOATS {
                blur_tmp.clear();
                blur_tmp.shrink_to_fit();
            }
        });
    }

    /// Laid over `dst` (premultiplied) in `rgb` at `opacity`, its top left corner at `at` in
    /// `dst`'s pixels.
    pub(crate) fn tint(&self, dst: &mut Pixmap, rgb: [u8; 3], opacity: f32, at: (i32, i32)) {
        if opacity <= 0.0 {
            return;
        }
        let Some([rx0, ry0, rx1, ry1]) = self.dirty else {
            return;
        };
        let (dw, dh) = (dst.width() as i32, dst.height() as i32);
        let x0 = (-at.0).max(rx0 as i32);
        let x1 = (dw - at.0).min(rx1 as i32);
        let y0 = (-at.1).max(ry0 as i32);
        let y1 = (dh - at.1).min(ry1 as i32);
        if x1 <= x0 || y1 <= y0 {
            return;
        }
        let (rf, gf, bf) = (f32::from(rgb[0]), f32::from(rgb[1]), f32::from(rgb[2]));
        let n = (x1 - x0) as usize;
        let dst_px = dst.data_mut().as_chunks_mut::<4>().0;
        let dw_u = dw as usize;
        for y in y0..y1 {
            let ty = (y + at.1) as usize;
            let src_off = y as usize * self.w + x0 as usize;
            let dst_off = ty * dw_u + (x0 + at.0) as usize;
            let src_row = &self.a[src_off..src_off + n];
            let dst_row = &mut dst_px[dst_off..dst_off + n];
            for (d, &cov) in dst_row.iter_mut().zip(src_row) {
                if cov <= 0.0 {
                    continue;
                }
                let a = cov * opacity;
                let keep = 1.0 - a;
                d[0] = round_clamped_u8(rf * a + f32::from(d[0]) * keep);
                d[1] = round_clamped_u8(gf * a + f32::from(d[1]) * keep);
                d[2] = round_clamped_u8(bf * a + f32::from(d[2]) * keep);
                d[3] = round_clamped_u8(255.0 * a + f32::from(d[3]) * keep);
            }
        }
    }
}

#[inline]
fn box_pass_horiz_row(src: &[f32], dst: &mut [f32], rw: usize, r: usize, k: f32) {
    let init_end = r.min(rw - 1);
    let mut sum = 0.0f32;
    for &v in &src[..=init_end] {
        sum += v;
    }
    if rw > 2 * r + 1 {
        let mid_end = rw - r - 1;
        for i in 0..r {
            dst[i] = sum * k;
            sum += src[i + r + 1];
        }
        for i in r..mid_end {
            dst[i] = sum * k;
            sum += src[i + r + 1] - src[i - r];
        }
        for i in mid_end..rw {
            dst[i] = sum * k;
            let add = if i + r + 1 < rw { src[i + r + 1] } else { 0.0 };
            sum += add - src[i - r];
        }
    } else {
        for i in 0..rw {
            dst[i] = sum * k;
            let add = if i + r + 1 < rw { src[i + r + 1] } else { 0.0 };
            let sub = if i >= r { src[i - r] } else { 0.0 };
            sum += add - sub;
        }
    }
}

/// Horizontal box pass of radius `r` over `rect` (`from` has stride `stride`, `to` is packed `rw x rh`),
/// processing 4 rows concurrently to hide scalar `f32` addition latency while staying bit-exact.
fn box_pass_horiz_rect(
    from: &[f32],
    stride: usize,
    to: &mut [f32],
    [x0, y0, x1, y1]: [usize; 4],
    r: usize,
) {
    let rw = x1 - x0;
    let rh = y1 - y0;
    let k = 1.0 / (2 * r + 1) as f32;
    let mut ry = 0usize;
    if rw > 2 * r + 1 {
        let mid_end = rw - r - 1;
        while ry + 4 <= rh {
            let s0 = &from[(y0 + ry) * stride + x0..(y0 + ry) * stride + x1];
            let s1 = &from[(y0 + ry + 1) * stride + x0..(y0 + ry + 1) * stride + x1];
            let s2 = &from[(y0 + ry + 2) * stride + x0..(y0 + ry + 2) * stride + x1];
            let s3 = &from[(y0 + ry + 3) * stride + x0..(y0 + ry + 3) * stride + x1];
            let (d01, d23) = to[ry * rw..(ry + 4) * rw].split_at_mut(2 * rw);
            let (d0, d1) = d01.split_at_mut(rw);
            let (d2, d3) = d23.split_at_mut(rw);
            let (mut sum0, mut sum1, mut sum2, mut sum3) = (0.0f32, 0.0f32, 0.0f32, 0.0f32);
            for i in 0..=r {
                sum0 += s0[i];
                sum1 += s1[i];
                sum2 += s2[i];
                sum3 += s3[i];
            }
            for i in 0..r {
                d0[i] = sum0 * k;
                d1[i] = sum1 * k;
                d2[i] = sum2 * k;
                d3[i] = sum3 * k;
                sum0 += s0[i + r + 1];
                sum1 += s1[i + r + 1];
                sum2 += s2[i + r + 1];
                sum3 += s3[i + r + 1];
            }
            for i in r..mid_end {
                d0[i] = sum0 * k;
                d1[i] = sum1 * k;
                d2[i] = sum2 * k;
                d3[i] = sum3 * k;
                sum0 += s0[i + r + 1] - s0[i - r];
                sum1 += s1[i + r + 1] - s1[i - r];
                sum2 += s2[i + r + 1] - s2[i - r];
                sum3 += s3[i + r + 1] - s3[i - r];
            }
            for i in mid_end..rw {
                d0[i] = sum0 * k;
                d1[i] = sum1 * k;
                d2[i] = sum2 * k;
                d3[i] = sum3 * k;
                if i + r + 1 < rw {
                    sum0 += s0[i + r + 1] - s0[i - r];
                    sum1 += s1[i + r + 1] - s1[i - r];
                    sum2 += s2[i + r + 1] - s2[i - r];
                    sum3 += s3[i + r + 1] - s3[i - r];
                } else {
                    sum0 += 0.0 - s0[i - r];
                    sum1 += 0.0 - s1[i - r];
                    sum2 += 0.0 - s2[i - r];
                    sum3 += 0.0 - s3[i - r];
                }
            }
            ry += 4;
        }
    }
    while ry < rh {
        let src = &from[(y0 + ry) * stride + x0..(y0 + ry) * stride + x1];
        let dst = &mut to[ry * rw..(ry + 1) * rw];
        box_pass_horiz_row(src, dst, rw, r, k);
        ry += 1;
    }
}

/// Cache-friendly row-wise vertical box pass of radius `r`, `from` (packed `rw x rh`) into
/// `to` (stride `stride`, clipped to `rect`), bit-identical to the column-striding sliding sum.
fn box_pass_vert_rect(
    from: &[f32],
    to: &mut [f32],
    stride: usize,
    [x0, y0, x1, y1]: [usize; 4],
    r: usize,
    sums: &mut [f32],
) {
    let rw = x1 - x0;
    let rh = y1 - y0;
    let k = 1.0 / (2 * r + 1) as f32;
    sums.fill(0.0);
    let init_end = r.min(rh - 1);
    for ry in 0..=init_end {
        let row = &from[ry * rw..(ry + 1) * rw];
        for (s, &v) in sums.iter_mut().zip(row) {
            *s += v;
        }
    }
    for ry in 0..rh {
        let dst_off = (y0 + ry) * stride;
        let dst = &mut to[dst_off + x0..dst_off + x1];
        for (d, &s) in dst.iter_mut().zip(sums.iter()) {
            *d = s * k;
        }
        let add_y = ry + r + 1;
        let has_add = add_y < rh;
        let has_sub = ry >= r;
        match (has_add, has_sub) {
            (true, true) => {
                let add_row = &from[add_y * rw..(add_y + 1) * rw];
                let sub_row = &from[(ry - r) * rw..(ry - r + 1) * rw];
                for ((s, &a), &b) in sums.iter_mut().zip(add_row).zip(sub_row) {
                    *s += a - b;
                }
            }
            (true, false) => {
                let add_row = &from[add_y * rw..(add_y + 1) * rw];
                for (s, &a) in sums.iter_mut().zip(add_row) {
                    *s += a;
                }
            }
            (false, true) => {
                let sub_row = &from[(ry - r) * rw..(ry - r + 1) * rw];
                for (s, &b) in sums.iter_mut().zip(sub_row) {
                    *s += 0.0 - b;
                }
            }
            (false, false) => {}
        }
    }
}

const LO_MASK: u64 = 0x00ff_00ff_00ff_00ff;
const HALF_128: u64 = 0x0080_0080_0080_0080;
const CARRY_256: u64 = 0x0100_0100_0100_0100;

#[inline(always)]
fn unpack4(px: [u8; 4]) -> u64 {
    let v = u64::from(u32::from_le_bytes(px));
    (v | (v << 24)) & LO_MASK
}

#[inline(always)]
fn pack4(v: u64) -> [u8; 4] {
    (((v & 0x00ff_00ff) | ((v >> 24) & 0xff00_ff00)) as u32).to_le_bytes()
}

/// Branchless 4x16-bit SWAR source-over blend, mathematically identical to
/// `(u16::from(s[c]) + (u16::from(d[c]) * (255 - s[3]) + 127) / 255).min(255) as u8`
/// across all 256^3 inputs.
#[inline(always)]
fn lay_pixel_swar(d: [u8; 4], s: [u8; 4], a: u8) -> [u8; 4] {
    let keep = u64::from(255 - a);
    let prod = unpack4(d) * keep + HALF_128;
    let blend = ((prod + ((prod >> 8) & LO_MASK)) >> 8) & LO_MASK;
    let sum = unpack4(s) + blend;
    let sat = ((sum & CARRY_256) >> 8) * 0xff;
    pack4((sum | sat) & LO_MASK)
}

/// `src` (premultiplied) laid over `dst` with its top left corner at `at`, only inside `clip`
/// (left, top, right, bottom: `dst`'s pixels).
pub(crate) fn lay(dst: &mut Pixmap, src: &Pixmap, at: (i32, i32), clip: [i32; 4]) {
    let (w, h) = (dst.width() as i32, dst.height() as i32);
    let (sw, sh) = (src.width() as i32, src.height() as i32);
    let x0 = clip[0].max(0).max(at.0);
    let x1 = clip[2].min(w).min(at.0 + sw);
    let y0 = clip[1].max(0).max(at.1);
    let y1 = clip[3].min(h).min(at.1 + sh);
    if x1 <= x0 || y1 <= y0 {
        return;
    }
    let n = (x1 - x0) as usize;
    let src_px = src.data().as_chunks::<4>().0;
    let dst_px = dst.data_mut().as_chunks_mut::<4>().0;
    let sw_u = sw as usize;
    let w_u = w as usize;
    for y in y0..y1 {
        let s0 = (y - at.1) as usize * sw_u + (x0 - at.0) as usize;
        let d0 = y as usize * w_u + x0 as usize;
        let s_row = &src_px[s0..s0 + n];
        let d_row = &mut dst_px[d0..d0 + n];
        let (s_chunks, s_rem) = s_row.as_chunks::<4>();
        let (d_chunks, d_rem) = d_row.as_chunks_mut::<4>();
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
                    a => *d = lay_pixel_swar(*d, s, a),
                }
            }
        }
        for (d, &s) in d_rem.iter_mut().zip(s_rem) {
            match s[3] {
                0 => {}
                255 => *d = s,
                a => *d = lay_pixel_swar(*d, s, a),
            }
        }
    }
}

/// `src` copied into `dst` (opaque or not, replacing what is there) with its top left corner at
/// `at`, only inside `clip`.
pub(crate) fn copy_in(dst: &mut Pixmap, src: &Pixmap, at: (i32, i32), clip: [i32; 4]) {
    let (w, h) = (dst.width() as i32, dst.height() as i32);
    let (sw, sh) = (src.width() as i32, src.height() as i32);
    let x0 = clip[0].max(0).max(at.0);
    let x1 = clip[2].min(w).min(at.0 + sw);
    let y0 = clip[1].max(0).max(at.1);
    let y1 = clip[3].min(h).min(at.1 + sh);
    if x1 <= x0 || y1 <= y0 {
        return;
    }
    let n = (x1 - x0) as usize * 4;
    for y in y0..y1 {
        let s0 = (((y - at.1) * sw + x0 - at.0) * 4) as usize;
        let d0 = ((y * w + x0) * 4) as usize;
        dst.data_mut()[d0..d0 + n].copy_from_slice(&src.data()[s0..s0 + n]);
    }
}

/// `src`'s pixels inside `r` (its own pixels), as a pixmap of their own; none if `r` is outside.
pub(crate) fn crop(src: &Pixmap, r: [i32; 4]) -> Option<Pixmap> {
    let r = [
        r[0].max(0),
        r[1].max(0),
        r[2].min(src.width() as i32),
        r[3].min(src.height() as i32),
    ];
    if r[2] <= r[0] || r[3] <= r[1] {
        return None;
    }
    let mut p = Pixmap::new((r[2] - r[0]) as u32, (r[3] - r[1]) as u32)?;
    copy_in(
        &mut p,
        src,
        (-r[0], -r[1]),
        [0, 0, r[2] - r[0], r[3] - r[1]],
    );
    Some(p)
}

/// The colours a phosphor of glow `rgb` lights with: its trace's white-hot core, its bloom (the
/// colour itself), its halo (deeper, the colour squared), its unlit face (the colour, faint).
pub(crate) struct Phosphor {
    pub(crate) core: [u8; 3],
    pub(crate) bloom: [u8; 3],
    pub(crate) halo: [u8; 3],
    pub(crate) face: ([u8; 3], [u8; 3]),
}

impl Phosphor {
    pub(crate) fn of(rgb: [u8; 3]) -> Self {
        let f = |k: f64| rgb.map(|c| (f64::from(c) * k).round() as u8);
        Self {
            core: rgb.map(|c| (f64::from(c) + (255.0 - f64::from(c)) * 0.72).round() as u8),
            bloom: rgb,
            halo: rgb.map(|c| (f64::from(c) * f64::from(c) / 255.0).round() as u8),
            face: (f(0.078), f(0.02)),
        }
    }
}

/// `#rrggbb`.
pub(crate) fn hex(c: [u8; 3]) -> String {
    format!("#{:02x}{:02x}{:02x}", c[0], c[1], c[2])
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The blur spreads a point's light without losing it (its sum kept within a few per cent,
    /// none past the edges), and the amber default comes out near the mock-ups' colours.
    #[test]
    fn the_blur_keeps_the_light_and_amber_is_the_mock_ups() {
        let mut c = Coverage::new(41, 41);
        c.rows_mut([20, 20, 21, 21]).next().unwrap()[0] = 1.0;
        c.blur(3.0);
        let sum: f32 = c.a.iter().sum();
        assert!((sum - 1.0).abs() < 0.03, "{sum}");
        assert!(c.a[20 * 41 + 20] < 0.1 && c.a[20 * 41 + 23] > 0.0);
        let p = Phosphor::of([0xff, 0xb0, 0x20]);
        assert_eq!(p.bloom, [0xff, 0xb0, 0x20]);
        assert!(p.core[1] > 0xe0 && p.halo[1] < 0x80);
    }

    #[test]
    fn pooled_coverage_clears_disjoint_writes_and_blur_residue() {
        let mut mask = Coverage::new(64, 48);
        mask.rows_mut([2, 3, 3, 4]).next().unwrap()[0] = 1.0;
        mask.disc((44.0, 29.0), 5.0, 0.7);
        mask.blur(2.2);
        assert!(mask.a[3 * 64 + 2] > 0.0);
        drop(mask);
        let reused = Coverage::new(64, 48);
        assert!(reused.dirty.is_none());
        assert!(reused.a.iter().all(|&v| v == 0.0));
    }

    #[test]
    fn cropped_blur_matches_full_mask_at_a_tint_rounding_boundary() {
        let mut cropped = Coverage::new(81, 55);
        let mut full = Coverage::new(81, 55);
        full.record_dirty([0, 0, 81, 55]);
        for mask in [&mut cropped, &mut full] {
            mask.disc((6.1160917, 9.659966), 9.293255, 0.45107985);
            mask.blur(8.378049);
        }
        let mut a = Pixmap::new(81, 55).unwrap();
        let mut b = a.clone();
        cropped.tint(&mut a, [55, 15, 205], 0.92863697, (0, 0));
        full.tint(&mut b, [55, 15, 205], 0.92863697, (0, 0));
        assert!(a.data() == b.data());
        assert!(cropped.a == full.a);
    }

    #[test]
    fn swar_lay_matches_exact_division_for_all_pairs() {
        for a in 1u8..=254 {
            let keep = 255 - u16::from(a);
            for d in 0u8..=255 {
                let dst = [d, d.wrapping_add(37), d.wrapping_mul(3), 255 - d];
                let src = [a / 2, a, 250, a];
                let got = lay_pixel_swar(dst, src, a);
                for c in 0..4 {
                    let expected =
                        (u16::from(src[c]) + (u16::from(dst[c]) * keep + 127) / 255).min(255) as u8;
                    assert_eq!(got[c], expected, "a={a} c={c} d={} s={}", dst[c], src[c]);
                }
            }
        }
    }

    #[test]
    fn round_clamped_u8_matches_f32_round_edges() {
        let samples = [
            -10.0f32, -0.5, -0.0, 0.0, 0.49999997, 0.5, 0.50000006, 1.4999999, 1.5, 127.49999,
            127.5, 254.49998, 254.5, 254.99998, 255.0, 255.5, 300.0,
        ];
        for v in samples {
            let expected = v.round().min(255.0) as u8;
            assert_eq!(round_clamped_u8(v), expected, "v={v:?}");
        }
    }
}
