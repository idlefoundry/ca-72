//! Premultiplied pixels. Source and destination pivots lie on pixel boundaries,
//! so sample the centre of each destination pixel and subtract half a source pixel.
use super::{Pixmap, book, panel3d, skin};
use resvg::tiny_skia::IntRect;

pub(super) struct Atlas {
    pub pix: Pixmap,
    pub spec: panel3d::SpriteSpec,
    zoom: f64,
    runs: Vec<Vec<(usize, usize)>>,
}

impl Atlas {
    pub fn new(name: &str, pix: &Pixmap, scale: f64) -> Self {
        let c = &book().sprites[name];
        let [w, h] = c.cell;
        // Mip levels keep the smallest teeth legible. Use the exact inverse
        // transform below, even if the current editor width is odd.
        let mip = if scale < 0.5 { 0.5 } else { 1. };
        let ratio = if c.body.is_some() {
            scale.min(1.)
        } else if c.frames > 1
            || matches!(
                name,
                "bezel"
                    | "glass"
                    | "stops"
                    | "bed"
                    | "power"
                    | "slider"
                    | "fork-left"
                    | "fork-right"
            )
        {
            scale
        } else {
            mip
        };
        let dim = |v: u32| (f64::from(v) * ratio).round().max(1.) as u32;
        let (cw, ch) = (dim(w), dim(h));
        let r = f64::from(cw) / f64::from(w);
        let pix = if (cw, ch) == (w, h) {
            pix.clone()
        } else {
            skin::resample(pix, cw * c.cols, ch * c.frames.div_ceil(c.cols))
        };
        let spec = panel3d::SpriteSpec {
            file: String::new(),
            kind: String::new(),
            cell_w: cw,
            cell_h: ch,
            anchor: c.anchor.map(|x| (x * r - 0.5) as f32),
            body_r: c.body.map(|x| (x * r) as f32),
            body_w: None,
            body_h: None,
            cols: c.cols,
            rows: c.frames.div_ceil(c.cols),
            frames: c.frames,
            angles_deg: c.angles.iter().flatten().map(|&x| x as f32).collect(),
        };
        let mut runs = Vec::new();
        if matches!(name, "bezel" | "bed" | "stops" | "fork-left" | "fork-right") {
            for row in pix.data().as_chunks::<4>().0.chunks_exact(cw as usize) {
                let mut spans = Vec::new();
                let mut i = 0;
                while i < row.len() {
                    if row[i][3] == 0 {
                        i += 1;
                        continue;
                    }
                    let start = i;
                    while i < row.len() && row[i][3] != 0 {
                        i += 1
                    }
                    spans.push((start, i - start));
                }
                runs.push(spans);
            }
        }
        Self {
            runs,
            pix,
            spec,
            zoom: scale / r,
        }
    }
    pub fn fixed(&self, [x, y]: [f64; 2]) -> Fixed<'_> {
        let (w, h) = (self.pix.width(), self.pix.height());
        Fixed {
            src: self.pix.data().as_chunks::<4>().0,
            runs: &self.runs,
            width: w as usize,
            x: (x - f64::from(w) * 0.5).round() as isize,
            y: (y - f64::from(h) * 0.5).round() as usize,
        }
    }
    pub fn turn(&self, pivot: [f64; 2], angle: f64, inner: f64) -> Turn<'_> {
        Turn::new(&self.pix, pivot, angle, inner, self.zoom)
    }
    /// A discrete cell, or a smooth knob frame drawn here on one thread.
    pub fn frame(&self, value: f64, smooth: bool) -> Pixmap {
        let sp = &self.spec;
        if smooth {
            panel3d::render_knob_smooth(&self.pix, sp, value as f32, 1.).expect("knob cell")
        } else {
            let index = (value.clamp(0., 1.) * f64::from(sp.frames - 1)).round() as u32;
            let cell = IntRect::from_xywh(
                ((index % sp.cols) * sp.cell_w) as i32,
                ((index / sp.cols) * sp.cell_h) as i32,
                sp.cell_w,
                sp.cell_h,
            )
            .expect("cell");
            self.pix.clone_rect(cell).expect("atlas")
        }
    }
    /// A frame at its width on the face.
    pub fn fit(&self, frame: Pixmap, width: f64) -> Pixmap {
        let sp = &self.spec;
        let w = width.round().max(1.) as u32;
        if sp.cell_w == w {
            frame
        } else {
            skin::resample(
                &frame,
                w,
                (width * f64::from(sp.cell_h) / f64::from(sp.cell_w))
                    .round()
                    .max(1.) as u32,
            )
        }
    }
}

pub(super) struct Turn<'a> {
    src: &'a [[u8; 4]],
    side: usize,
    pivot: [f64; 2],
    inner: f64,
    outer: f64,
    cos: f64,
    sin: f64,
}

// Four independent unsigned lanes with room for eight fractional bits.
const MASK: u64 = 0x00ff_00ff_00ff_00ff;
#[inline(always)]
fn lanes(p: [u8; 4]) -> u64 {
    let v = u64::from(u32::from_le_bytes(p));
    (v | v << 24) & MASK
}
#[inline(always)]
fn mix(a: u64, b: u64, t: u64) -> u64 {
    ((a * (256 - t) + b * t + 0x0080_0080_0080_0080) >> 8) & MASK
}

// Source-over on the opaque face. Rounding avoids a one-level alpha loss.
#[inline(always)]
fn blend(d: [u8; 4], p: u64) -> [u8; 4] {
    let a = p >> 48;
    let out = p + mix(lanes(d), 0, a + (a >> 7));
    ((out & 0xff00ff | (out >> 24) & 0xff00ff00) as u32).to_le_bytes()
}

pub(super) fn over(dst: &mut [[u8; 4]], src: &[[u8; 4]]) {
    for (d, &s) in dst.iter_mut().zip(src) {
        match s[3] {
            0 => {}
            255 => *d = s,
            _ => *d = blend(*d, lanes(s)),
        }
    }
}

pub(crate) fn blit(dst: &mut Pixmap, src: &Pixmap, x: i32, y: i32, [l, t, r, b]: [i32; 4]) {
    let x0 = l.max(x);
    let x1 = r.min(x + src.width() as i32);
    if x0 >= x1 {
        return;
    }
    let n = (x1 - x0) as usize;
    let w = dst.width() as usize;
    let pixels = dst.data_mut().as_chunks_mut::<4>().0;
    let source = src.data().as_chunks::<4>().0;
    for row in t.max(y)..b.min(y + src.height() as i32) {
        let i = (row - y) as usize * src.width() as usize + (x0 - x) as usize;
        let j = row as usize * w + x0 as usize;
        over(&mut pixels[j..j + n], &source[i..i + n]);
    }
}

impl<'a> Turn<'a> {
    pub(super) fn new(pix: &'a Pixmap, pivot: [f64; 2], angle: f64, inner: f64, zoom: f64) -> Self {
        let (sin, cos) = angle.to_radians().sin_cos();
        let radius = f64::from(pix.width()) * zoom * 0.5;
        Turn {
            src: pix.data().as_chunks::<4>().0,
            side: pix.width() as usize,
            pivot,
            inner,
            outer: radius,
            cos: cos / zoom,
            sin: sin / zoom,
        }
    }

    #[inline(always)]
    fn span(&self, row: &mut [[u8; 4]], lo: f64, hi: f64, dy: f64) {
        let x0 = (self.pivot[0] + lo).floor().max(0.) as usize;
        let x1 = ((self.pivot[0] + hi).ceil() as usize).min(row.len());
        if x0 >= x1 {
            return;
        }
        let dx = x0 as f64 + 0.5 - self.pivot[0];
        let mid = (self.side as f64 - 1.) * 0.5;
        let mut u = ((mid + dx * self.cos + dy * self.sin) * 65536.).round() as i64;
        let mut v = ((mid + dy * self.cos - dx * self.sin) * 65536.).round() as i64;
        let du = (self.cos * 65536.).round() as i64;
        let dv = (-self.sin * 65536.).round() as i64;
        for dst in &mut row[x0..x1] {
            let (i, j) = ((u >> 16) as usize, (v >> 16) as usize);
            let (tx, ty) = (((u >> 8) & 255) as u64, ((v >> 8) & 255) as u64);
            u += du;
            v += dv;
            if i >= self.side - 1 || j >= self.side - 1 {
                continue;
            }
            let at = j * self.side + i;
            if self.src[at][3]
                | self.src[at + 1][3]
                | self.src[at + self.side][3]
                | self.src[at + self.side + 1][3]
                == 0
            {
                continue;
            }
            let pair = |k: usize| mix(lanes(self.src[k]), lanes(self.src[k + 1]), tx);
            let p = mix(pair(at), pair(at + self.side), ty);
            let a = p >> 48;
            if a == 0 {
                continue;
            }
            *dst = blend(*dst, p);
        }
    }
    pub(super) fn row(&self, row: &mut [[u8; 4]], y: usize) {
        let dy = y as f64 + 0.5 - self.pivot[1];
        if dy.abs() >= self.outer {
            return;
        }
        let outer = (self.outer * self.outer - dy * dy).sqrt();
        if dy.abs() < self.inner {
            let r = (self.inner * self.inner - dy * dy).sqrt();
            self.span(row, -outer, -r, dy);
            self.span(row, r, outer, dy);
        } else {
            self.span(row, -outer, outer, dy)
        }
    }
}

pub(super) struct Fixed<'a> {
    src: &'a [[u8; 4]],
    runs: &'a [Vec<(usize, usize)>],
    width: usize,
    x: isize,
    y: usize,
}

impl Fixed<'_> {
    /// Moves the sheet `dx` pixels left, into a stripe that starts there.
    pub fn shift(mut self, dx: usize) -> Self {
        self.x -= dx as isize;
        self
    }
    pub fn row(&self, pixels: &mut [[u8; 4]], y: usize) {
        let row = y.wrapping_sub(self.y);
        let Some(spans) = self.runs.get(row) else {
            return;
        };
        for &(col, n) in spans {
            let to = self.x + col as isize;
            let (lo, hi) = (to.max(0), (to + n as isize).min(pixels.len() as isize));
            if lo >= hi {
                continue;
            }
            let from = row * self.width + col + (lo - to) as usize;
            let n = (hi - lo) as usize;
            over(
                &mut pixels[lo as usize..hi as usize],
                &self.src[from..from + n],
            );
        }
    }
}

/// One stripe of the staged box: rows from `top`, columns from `left`. Copy
/// only the damaged spans, then paint each shaft, its fixed bearing and the
/// front bridges. Every sheet arrives already moved to the stripe's columns.
#[allow(clippy::too_many_arguments)]
pub(super) fn animate(
    pixels: &mut [[u8; 4]],
    width: usize,
    [left, top]: [usize; 2],
    clean: &Pixmap,
    rects: &[[i32; 4]],
    gears: &[Turn<'_>],
    fixtures: &[Fixed<'_>],
    arms: &[Turn<'_>],
) {
    let face = clean.width() as usize;
    let src = clean.data().as_chunks::<4>().0;
    for (row, line) in pixels.chunks_exact_mut(width).enumerate() {
        let y = top + row;
        for &[x0, y0, x1, y1] in rects {
            if (y0..y1).contains(&(y as i32)) {
                let (lo, hi) = (x0 as usize, x1 as usize);
                line[lo - left..hi - left].copy_from_slice(&src[y * face + lo..y * face + hi]);
            }
        }
        for g in gears {
            g.row(line, y);
        }
        for f in fixtures {
            f.row(line, y);
        }
        for a in arms {
            a.row(line, y);
        }
    }
}

/// Crossfade adjacent poses of a tread or a glass inclusion in premultiplied space.
pub(crate) fn dissolve(dst: &mut [[u8; 4]], a: &[[u8; 4]], b: &[[u8; 4]], weight: u64) {
    for ((d, &a), &b) in dst.iter_mut().zip(a).zip(b) {
        *d = blend(*d, mix(lanes(a), lanes(b), weight));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rotation_can_miss_a_narrow_damage_span_on_either_side() {
        let image = Pixmap::new(40, 40).unwrap();
        let mut pixels = [[17; 4]; 8];
        for x in [-30., 38.] {
            Turn::new(&image, [x, 12.], 30., 6., 1.).row(&mut pixels, 12);
        }
        assert_eq!(pixels, [[17; 4]; 8]);
    }
}
