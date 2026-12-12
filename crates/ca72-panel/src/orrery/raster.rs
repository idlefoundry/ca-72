//! Premultiplied pixels. Source and destination pivots lie on pixel boundaries,
//! so sample the centre of each destination pixel and subtract half a source pixel.
use super::{Pixmap, book, panel3d, skin};
use resvg::tiny_skia::IntRect;

pub(super) struct Atlas {
    pix: Pixmap,
    spec: panel3d::SpriteSpec,
    zoom: f64,
    lanes: usize,
    runs: Vec<Vec<(usize, usize)>>,
}

impl Atlas {
    pub fn new(name: &str, pix: Pixmap, scale: f64, lanes: usize) -> Self {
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
            pix
        } else {
            skin::resample(&pix, cw * c.cols, ch * c.frames.div_ceil(c.cols))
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
            lanes,
        }
    }
    pub fn fixed(&self, [x, y]: [f64; 2]) -> Fixed<'_> {
        let (w, h) = (self.pix.width(), self.pix.height());
        Fixed {
            src: self.pix.data().as_chunks::<4>().0,
            runs: &self.runs,
            width: w as usize,
            x: (x - f64::from(w) * 0.5).round() as usize,
            y: (y - f64::from(h) * 0.5).round() as usize,
        }
    }
    pub fn turn(&self, pivot: [f64; 2], angle: f64, inner: f64) -> Turn<'_> {
        let (sin, cos) = angle.to_radians().sin_cos();
        let radius = f64::from(self.pix.width()) * self.zoom * 0.5;
        Turn {
            src: self.pix.data().as_chunks::<4>().0,
            side: self.pix.width() as usize,
            pivot,
            inner,
            outer: radius,
            cos: cos / self.zoom,
            sin: sin / self.zoom,
        }
    }
    pub fn stamp(&self, value: f64, width: f64, smooth: bool) -> Pixmap {
        let sp = &self.spec;
        let frame = if smooth {
            panel3d::render_knob_bands(
                &self.pix,
                sp,
                value as f32,
                1.,
                if sp.cell_w > 190 { self.lanes } else { 1 },
            )
            .expect("knob cell")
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
        };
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

pub(crate) fn restore(bg: &mut Pixmap, clean: &Pixmap, [x0, y0, x1, y1]: [i32; 4]) {
    let n = (x1 - x0) as usize * 4;
    for y in y0..y1 {
        let i = (y as usize * bg.width() as usize + x0 as usize) * 4;
        let j = (y as usize * clean.width() as usize + x0 as usize) * 4;
        bg.data_mut()[i..i + n].copy_from_slice(&clean.data()[j..j + n]);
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

fn over(dst: &mut [[u8; 4]], src: &[[u8; 4]]) {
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

impl Turn<'_> {
    #[inline(always)]
    fn span(&self, row: &mut [[u8; 4]], lo: f64, hi: f64, dy: f64) {
        let x0 = (self.pivot[0] + lo).floor().max(0.) as usize;
        let x1 = ((self.pivot[0] + hi).ceil() as usize).min(row.len());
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
            let pair = |k: usize| mix(lanes(self.src[k]), lanes(self.src[k + 1]), tx);
            let p = mix(pair(at), pair(at + self.side), ty);
            let a = p >> 48;
            if a == 0 {
                continue;
            }
            *dst = blend(*dst, p);
        }
    }
    fn row(&self, row: &mut [[u8; 4]], y: usize) {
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
    x: usize,
    y: usize,
}

impl Fixed<'_> {
    pub fn row(&self, pixels: &mut [[u8; 4]], y: usize) {
        let row = y.wrapping_sub(self.y);
        if let Some(spans) = self.runs.get(row) {
            for &(col, n) in spans {
                let from = row * self.width + col;
                let to = self.x + col;
                over(&mut pixels[to..to + n], &self.src[from..from + n]);
            }
        }
    }
}

/// One pass through the changed scan lines. Copy only the three damaged
/// spans, then paint each shaft, its fixed bearing and the front bridges.
pub(super) fn animate(
    bg: &mut Pixmap,
    clean: &Pixmap,
    rects: &[[i32; 4]],
    gears: &[Turn<'_>],
    fixtures: &[Fixed<'_>],
    arms: &[Turn<'_>],
    lanes: usize,
) {
    let width = bg.width() as usize;
    let src = clean.data().as_chunks::<4>().0;
    let data = bg.data_mut().as_chunks_mut::<4>().0;
    let y0 = rects.iter().map(|r| r[1]).min().unwrap_or(0) as usize;
    let y1 = rects.iter().map(|r| r[3]).max().unwrap_or(0) as usize;
    panel3d::bands(
        &mut data[y0 * width..y1 * width],
        width,
        lanes,
        |row, pixels| {
            let y = row + y0;
            for &[x0, top, x1, bottom] in rects {
                if (top..bottom).contains(&(y as i32)) {
                    let (lo, hi) = (x0 as usize, x1 as usize);
                    pixels[lo..hi].copy_from_slice(&src[y * width + lo..y * width + hi]);
                }
            }
            for g in gears {
                g.row(pixels, y);
            }
            for f in fixtures {
                f.row(pixels, y);
            }
            for a in arms {
                a.row(pixels, y);
            }
        },
    );
}
