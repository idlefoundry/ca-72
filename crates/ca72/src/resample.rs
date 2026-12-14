//! Band-limiting helpers: band-limited steps, impulses and corners at sub-sample times
//! (BLEP and BLAMP, from one windowed sinc), and halfband decimation from the oversampled
//! rate to the output rate.

use std::sync::{Arc, OnceLock};

use crate::shared::Shared;

#[repr(C, align(16))]
#[derive(Debug, Clone, Copy)]
struct TapPair([f64; 2]);

/// The band-limiting kernel's reach either side of an event, samples: a corrected line's
/// values come out this many samples late (decisions.md R-BLEP; the two-point polyBLEP it
/// replaced held one).
pub const BLEP_DELAY: usize = 16;

/// The kernel: a low-pass at 0.48 of the rate, Kaiser-windowed (beta 8) to 32 taps, linear
/// phase; tabulated at 256 points a sample. Chosen by the lab's sweep (R-BLEP): the least
/// aliasing of the sawtooth from 20 Hz to 20 kHz at 44.1 and 48 kHz with every harmonic below
/// 20 kHz within about a decibel of the oscillator's at 8x.
const BLEP_BETA: f64 = 8.0;
const BLEP_CUTOFF: f64 = 0.48;
pub const BLEP_POINTS: usize = 256;

/// The widest rounded corner ([`BlepLine::fillet`]) corrected, samples; a wider one is left
/// as it is sampled (it then has little above the band).
pub const MAX_FILLET: f64 = 24.0;

/// The kernel's tables over `x`, the samples from an event to the sample corrected, from
/// `-BLEP_DELAY` to `BLEP_DELAY` at [`BLEP_POINTS`] a sample: the band-limited impulse (unit
/// area), step (0 to 1) and ramp (its slope 0 to 1 a sample), and the ramp's correction
/// integrated (for rounded corners); the step and ramp also in single precision, for the
/// light model.
#[derive(Debug)]
pub struct BlepTables {
    imp: Vec<f64>,
    step: Vec<f64>,
    ramp: Vec<f64>,
    ramp_sum: Vec<f64>,
    ramp_total: f64,
    pub step32: Vec<f32>,
    pub ramp32: Vec<f32>,
}

/// The kernel's tables, made once a process (with `libm`, so the same on every platform).
pub fn blep_tables() -> &'static BlepTables {
    static T: OnceLock<BlepTables> = OnceLock::new();
    T.get_or_init(BlepTables::new)
}

impl BlepTables {
    fn new() -> BlepTables {
        use core::f64::consts::PI;
        // The impulse at G points a sample, integrated there, and kept at P.
        const G: usize = 4 * BLEP_POINTS;
        let k = BLEP_DELAY as f64;
        let n = 2 * BLEP_DELAY * G;
        let i0b = bessel_i0(BLEP_BETA);
        let h: Vec<f64> = (0..=n)
            .map(|i| {
                let x = -k + i as f64 / G as f64;
                let r = x / k;
                if r.abs() >= 1.0 {
                    return 0.0;
                }
                let w = bessel_i0(BLEP_BETA * libm::sqrt(1.0 - r * r)) / i0b;
                let t = 2.0 * BLEP_CUTOFF * x;
                let s = if t == 0.0 {
                    1.0
                } else {
                    libm::sin(PI * t) / (PI * t)
                };
                2.0 * BLEP_CUTOFF * s * w
            })
            .collect();
        let g = G as f64;
        let area = (h.iter().sum::<f64>() - 0.5 * (h[0] + h[n])) / g;
        let h: Vec<f64> = h.iter().map(|v| v / area).collect();
        let integrate = |v: &[f64]| {
            let mut out = vec![0.0; v.len()];
            for i in 1..v.len() {
                out[i] = out[i - 1] + 0.5 * (v[i - 1] + v[i]) / g;
            }
            out
        };
        let step = integrate(&h);
        let ramp = integrate(&step);
        // The ramp's correction (the band-limited ramp less the ramp), and its integral.
        let residual: Vec<f64> = ramp
            .iter()
            .enumerate()
            .map(|(i, r)| r - (-k + i as f64 / g).max(0.0))
            .collect();
        let ramp_sum = integrate(&residual);
        let keep =
            |v: &[f64]| -> Vec<f64> { (0..=n / 4).map(|i| v[i * (G / BLEP_POINTS)]).collect() };
        let (step, ramp) = (keep(&step), keep(&ramp));
        BlepTables {
            imp: keep(&h),
            step32: step.iter().map(|&v| v as f32).collect(),
            ramp32: ramp.iter().map(|&v| v as f32).collect(),
            step,
            ramp,
            ramp_total: ramp_sum[n],
            ramp_sum: keep(&ramp_sum),
        }
    }

    /// `v` at `x` samples from an event (`v`'s values beyond its ends held).
    #[inline]
    fn at(v: &[f64], x: f64) -> f64 {
        let u = (x + BLEP_DELAY as f64) * BLEP_POINTS as f64;
        if u <= 0.0 {
            return v[0];
        }
        let last = v.len() - 1;
        let i = u as usize;
        if i >= last {
            return v[last];
        }
        let f = u - i as f64;
        v[i] + (v[i + 1] - v[i]) * f
    }

    /// A rounded corner's correction at `x` for a slope that grows by one a sample evenly
    /// over `w` samples from `x` = 0: the ramp's correction averaged over the width.
    pub(crate) fn fillet(&self, x: f64, w: f64) -> f64 {
        let sum = |x: f64| {
            if x <= -(BLEP_DELAY as f64) {
                0.0
            } else if x >= BLEP_DELAY as f64 {
                self.ramp_total
            } else {
                Self::at(&self.ramp_sum, x)
            }
        };
        (sum(x) - sum(x - w)) / w
    }
}

/// Samples a line holds: more than the kernel's reach either side and the widest fillet.
const RING: usize = 64;

/// A signal with its discontinuities band-limited by the kernel ([`blep_tables`]): steps,
/// impulses, corners and rounded corners at sub-sample times, each spread over the samples
/// [`BLEP_DELAY`] either side of it. Values come out [`BLEP_DELAY`] samples late, so that an
/// event's correction can still reach the samples before it.
#[derive(Debug, Clone)]
pub struct BlepLine {
    tables: &'static BlepTables,
    ring: [f64; RING],
    /// The coming sample's place in the ring.
    c: usize,
}

impl Default for BlepLine {
    fn default() -> Self {
        BlepLine {
            tables: blep_tables(),
            ring: [0.0; RING],
            c: 0,
        }
    }
}

impl BlepLine {
    /// Starts again from silence.
    pub fn clear(&mut self) {
        self.ring = [0.0; RING];
        self.c = 0;
    }

    /// Adds `f(table index, its fraction, j)` to each sample `j` from the coming one that
    /// the kernel reaches from an event at `frac` of the way from the previous sample to the
    /// coming one (0 < frac <= 1): `x` = `j` + `d` samples after it, `d` = 1 - `frac`.
    #[inline]
    fn spread(&mut self, frac: f64, f: impl Fn(usize, f64, isize, f64) -> f64) {
        let d = (1.0 - frac).clamp(0.0, 1.0);
        let u = d * BLEP_POINTS as f64;
        let k = (u as usize).min(BLEP_POINTS - 1);
        let fr = u - k as f64;
        let reach = BLEP_DELAY as isize;
        for j in -reach..reach {
            let i = (j + reach) as usize * BLEP_POINTS + k;
            let slot = (self.c as isize + j).rem_euclid(RING as isize) as usize;
            self.ring[slot] += f(i, fr, j, j as f64 + d);
        }
    }

    /// Records a step of `delta` at `frac` of the way from the previous sample to the one
    /// about to be pushed (0 < frac <= 1).
    pub fn step(&mut self, delta: f64, frac: f64) {
        let t = &self.tables.step;
        self.spread(frac, |i, f, j, _| {
            let v = t[i] + (t[i + 1] - t[i]) * f;
            delta * (v - if j >= 0 { 1.0 } else { 0.0 })
        });
    }

    /// Records an impulse of `area` (value x samples) at `frac` of the way from the previous
    /// sample to the coming one: the limit of two opposite steps closing together (its area
    /// is kept).
    pub fn impulse(&mut self, area: f64, frac: f64) {
        let t = &self.tables.imp;
        self.spread(frac, |i, f, _, _| area * (t[i] + (t[i + 1] - t[i]) * f));
    }

    /// Records a corner at `frac`: the slope grows by `slope` (value a sample) there.
    pub fn ramp(&mut self, slope: f64, frac: f64) {
        let t = &self.tables.ramp;
        self.spread(frac, |i, f, _, x| {
            slope * (t[i] + (t[i + 1] - t[i]) * f - x.max(0.0))
        });
    }

    /// Records a rounded corner: the slope grows by `slope` (value a sample) evenly over
    /// `width` samples from `frac` (none wider than [`MAX_FILLET`]).
    pub fn fillet(&mut self, slope: f64, frac: f64, width: f64) {
        if width > MAX_FILLET {
            return;
        }
        if width < 1e-3 {
            return self.ramp(slope, frac);
        }
        let d = (1.0 - frac).clamp(0.0, 1.0);
        let reach = BLEP_DELAY as isize;
        let hi = (reach as f64 + width - d).floor() as isize;
        for j in -reach..=hi {
            let x = j as f64 + d;
            let slot = (self.c as isize + j).rem_euclid(RING as isize) as usize;
            self.ring[slot] += slope * self.tables.fillet(x, width);
        }
    }

    /// Pushes the naive value of the new sample; returns the sample [`BLEP_DELAY`] before it,
    /// corrected.
    #[inline]
    pub fn push(&mut self, naive: f64) -> f64 {
        self.ring[self.c] += naive;
        let o = (self.c + RING - BLEP_DELAY) % RING;
        let out = self.ring[o];
        self.ring[o] = 0.0;
        self.c = (self.c + 1) % RING;
        out
    }
}

fn bessel_i0(x: f64) -> f64 {
    let mut sum = 1.0;
    let mut term = 1.0;
    let y = x * x / 4.0;
    for k in 1..60 {
        term *= y / (k as f64 * k as f64);
        sum += term;
        if term < sum * 1e-17 {
            break;
        }
    }
    sum
}

/// Kaiser-windowed halfband low-pass taps (odd length), for decimation by two.
pub fn halfband_taps(len: usize, beta: f64) -> Vec<f64> {
    let n = len | 1;
    let m = (n / 2) as f64;
    let i0b = bessel_i0(beta);
    (0..n)
        .map(|i| {
            let k = i as f64 - m;
            let sinc = if k == 0.0 {
                0.5
            } else {
                crate::ulp::sin(core::f64::consts::PI * k / 2.0) / (core::f64::consts::PI * k)
            };
            let r = k / m;
            sinc * bessel_i0(beta * libm::sqrt((1.0 - r * r).max(0.0))) / i0b
        })
        .collect()
}

#[derive(Debug)]
struct HalfbandTaps {
    taps: Box<[f64]>,
    /// Active non-centre taps of a sparse halfband in ascending index order.
    sparse_taps: Box<[f64]>,
    /// Interleaved `(taps[2*i], taps[2*i+1])` pairs for dense two-phase interpolation.
    interp_pairs: Box<[TapPair]>,
}

static HALFBAND_TAPS: Shared<(u8, usize, u64, u64), HalfbandTaps> = Shared::new();

/// A decimator by two: a halfband FIR evaluated every other input sample.
#[derive(Debug, Clone)]
pub struct Halfband {
    taps: Arc<HalfbandTaps>,
    line: Vec<f64>,
    pos: usize,
    phase: bool,
    /// Sparse ([`Halfband::sparse`]): the taps an even distance from the centre, which a
    /// halfband's are zero but for rounding (about 1e-17 of the rest), exactly zero and
    /// skipped.
    sparse: bool,
}

impl Halfband {
    fn build_taps(taps: Vec<f64>, sparse: bool) -> HalfbandTaps {
        let n = taps.len();
        let m = n / 2;
        let sparse_taps: Box<[f64]> = if sparse {
            ((1 - m % 2)..n).step_by(2).map(|i| taps[i]).collect()
        } else {
            Box::new([])
        };
        let interp_pairs: Box<[TapPair]> = if !sparse {
            (0..m)
                .map(|i| TapPair([taps[2 * i], taps[2 * i + 1]]))
                .collect()
        } else {
            Box::new([])
        };
        HalfbandTaps {
            taps: taps.into_boxed_slice(),
            sparse_taps,
            interp_pairs,
        }
    }

    fn from_shared(taps: Arc<HalfbandTaps>, sparse: bool) -> Halfband {
        let n = taps.taps.len();
        Halfband {
            taps,
            line: vec![0.0; 2 * n],
            pos: 0,
            phase: false,
            sparse,
        }
    }

    /// A windowed low-pass at `cutoff` cycles per input sample. HI's split VCA
    /// uses 0.1875 before decimating: the ordinary halfband admits too much energy
    /// above the audio band into the 2x nonlinear solve.
    pub fn lowpass(len: usize, beta: f64, cutoff: f64) -> Halfband {
        if cutoff == 0.25 {
            return Self::sparse(len, beta);
        }
        let n = len | 1;
        let shared = HALFBAND_TAPS.get((2, n, beta.to_bits(), cutoff.to_bits()), || {
            let m = (n / 2) as f64;
            let i0b = bessel_i0(beta);
            let taps: Vec<f64> = (0..n)
                .map(|i| {
                    let k = i as f64 - m;
                    let sinc = if k == 0.0 {
                        2.0 * cutoff
                    } else {
                        libm::sin(2.0 * core::f64::consts::PI * cutoff * k)
                            / (core::f64::consts::PI * k)
                    };
                    let r = k / m;
                    sinc * bessel_i0(beta * libm::sqrt((1.0 - r * r).max(0.0))) / i0b
                })
                .collect();
            Self::build_taps(taps, false)
        });
        Self::from_shared(shared, false)
    }

    pub fn new(len: usize, beta: f64) -> Halfband {
        let n = len | 1;
        let shared = HALFBAND_TAPS.get((0, n, beta.to_bits(), 0), || {
            Self::build_taps(halfband_taps(n, beta), false)
        });
        Self::from_shared(shared, false)
    }

    /// [`Halfband::new`] with the taps an even distance from the centre (their sin(pi k /
    /// 2) is zero but for rounding) exactly zero and skipped: a little under half the work
    /// (Potato).
    pub fn sparse(len: usize, beta: f64) -> Halfband {
        let n = len | 1;
        let shared = HALFBAND_TAPS.get((1, n, beta.to_bits(), 0), || {
            let mut taps = halfband_taps(n, beta);
            let m = taps.len() / 2;
            for (i, t) in taps.iter_mut().enumerate() {
                if i != m && (i as isize - m as isize) % 2 == 0 {
                    *t = 0.0;
                }
            }
            Self::build_taps(taps, true)
        });
        Self::from_shared(shared, true)
    }

    /// The window's sum with the taps: in a sparse halfband only the taps an odd distance
    /// from the centre and the centre's.
    #[inline]
    fn sum(&self, w: &[f64]) -> f64 {
        let taps = &*self.taps.taps;
        if self.sparse {
            let m = taps.len() / 2;
            let start = 1 - m % 2;
            let mut acc = 0.0;
            let mut tc = self.taps.sparse_taps.chunks_exact(4);
            let mut wi = start;
            for t in tc.by_ref() {
                let v = &w[wi..wi + 7];
                let p0 = t[0] * v[0];
                let p1 = t[1] * v[2];
                let p2 = t[2] * v[4];
                let p3 = t[3] * v[6];
                acc = (((acc + p0) + p1) + p2) + p3;
                wi += 8;
            }
            for &t in tc.remainder() {
                acc += t * w[wi];
                wi += 2;
            }
            acc + taps[m] * w[m]
        } else {
            taps.iter().zip(w).fold(0.0, |acc, (&t, &x)| acc + t * x)
        }
    }

    /// Group delay in input samples.
    pub fn delay(&self) -> usize {
        self.taps.taps.len() / 2
    }

    /// Pushes one input sample; returns an output sample every second call.
    #[inline]
    pub fn push(&mut self, x: f64) -> Option<f64> {
        self.push_if(x, true)
    }

    #[inline(always)]
    fn push_if(&mut self, x: f64, read: bool) -> Option<f64> {
        let n = self.taps.taps.len();
        // A doubled ring buffer: the window [pos, pos + n) is always contiguous.
        self.line[self.pos] = x;
        self.line[self.pos + n] = x;
        self.pos = if self.pos == 0 { n - 1 } else { self.pos - 1 };
        self.phase = !self.phase;
        if !self.phase || !read {
            return None;
        }
        let w = &self.line[self.pos + 1..self.pos + 1 + n];
        Some(self.sum(w))
    }

    /// Filters one sample at the input rate (every sample produces one): for
    /// interpolation, where the halfband runs at the higher rate.
    pub fn filter(&mut self, x: f64) -> f64 {
        let n = self.taps.taps.len();
        self.line[self.pos] = x;
        self.line[self.pos + n] = x;
        let w = &self.line[self.pos..self.pos + n];
        let acc = self.sum(w);
        self.pos = if self.pos == 0 { n - 1 } else { self.pos - 1 };
        acc
    }

    /// Both phases of an interpolation stage, using the ring for real
    /// input samples only. Its taps see the samples in the original order.
    /// A sparse halfband with an odd centre has just one odd tap.
    #[inline]
    fn interpolate(&mut self, x: f64) -> [f64; 2] {
        let taps = &*self.taps.taps;
        let m = taps.len() / 2;
        if self.sparse && m.is_multiple_of(2) {
            return [self.filter(x), self.filter_stuffed_zero()];
        }
        let n = taps.len().div_ceil(2);
        self.line[self.pos] = x;
        self.line[self.pos + n] = x;
        let w = &self.line[self.pos..self.pos + n];
        self.pos = if self.pos == 0 { n - 1 } else { self.pos - 1 };
        if self.sparse {
            let mut even = 0.;
            let mut tc = self.taps.sparse_taps.chunks_exact(4);
            let mut wc = w.chunks_exact(4);
            for (t, s) in tc.by_ref().zip(wc.by_ref()) {
                let p0 = t[0] * s[0];
                let p1 = t[1] * s[1];
                let p2 = t[2] * s[2];
                let p3 = t[3] * s[3];
                even = (((even + p0) + p1) + p2) + p3;
            }
            for (&t, &s) in tc.remainder().iter().zip(wc.remainder()) {
                even += t * s;
            }
            // Explicit filtering adds the centre last, even on the
            // zero-stuffed half. Preserve the sign of a zero result.
            return [even + 0.0, taps[m] * w[m / 2]];
        }
        let mut acc = [0.0f64; 2];
        for (pair, &s) in self.taps.interp_pairs.iter().zip(w) {
            acc[0] += pair.0[0] * s;
            acc[1] += pair.0[1] * s;
        }
        let even = acc[0] + taps[taps.len() - 1] * w[n - 1];
        [even, acc[1]]
    }

    /// [`Halfband::filter`] of a stuffed zero in a sparse halfband: its window then holds
    /// samples an odd distance from the newest only, which meet no tap but the centre's.
    fn filter_stuffed_zero(&mut self) -> f64 {
        let n = self.taps.taps.len();
        self.line[self.pos] = 0.0;
        self.line[self.pos + n] = 0.0;
        let m = n / 2;
        let acc = if m % 2 == 1 {
            self.taps.taps[m] * self.line[self.pos + m]
        } else {
            self.sum(&self.line[self.pos..self.pos + n])
        };
        self.pos = if self.pos == 0 { n - 1 } else { self.pos - 1 };
        acc
    }

    /// Write one sample into the ring buffer, advancing `pos` and returning the window start
    /// index (`pos + 1`) for the newest sample.
    #[inline(always)]
    fn write_sample(&mut self, x: f64) -> usize {
        let n = self.taps.taps.len();
        self.line[self.pos] = x;
        self.line[self.pos + n] = x;
        self.pos = if self.pos == 0 { n - 1 } else { self.pos - 1 };
        self.pos + 1
    }

    /// Fused dense FIR dot product for two channels sharing the same taps.
    #[inline(always)]
    fn sum_two_dense(taps: &[f64], w0: &[f64], w1: &[f64]) -> [f64; 2] {
        let mut a0 = 0.0;
        let mut a1 = 0.0;
        for ((&t, &x0), &x1) in taps.iter().zip(w0).zip(w1) {
            a0 += t * x0;
            a1 += t * x1;
        }
        [a0, a1]
    }

    /// Fused dense FIR dot product for three channels sharing the same taps.
    #[inline(always)]
    fn sum_three_dense(taps: &[f64], w0: &[f64], w1: &[f64], w2: &[f64]) -> [f64; 3] {
        let mut a0 = 0.0;
        let mut a1 = 0.0;
        let mut a2 = 0.0;
        for (((&t, &x0), &x1), &x2) in taps.iter().zip(w0).zip(w1).zip(w2) {
            a0 += t * x0;
            a1 += t * x1;
            a2 += t * x2;
        }
        [a0, a1, a2]
    }

    /// Fused sparse FIR dot product for two channels sharing the same taps.
    #[inline(always)]
    fn sum_two_sparse(&self, w0: &[f64], w1: &[f64]) -> [f64; 2] {
        let taps = &*self.taps.taps;
        let m = taps.len() / 2;
        let mut wi = 1 - m % 2;
        let mut a0 = 0.0;
        let mut a1 = 0.0;
        for &t in self.taps.sparse_taps.iter() {
            a0 += t * w0[wi];
            a1 += t * w1[wi];
            wi += 2;
        }
        let tc = taps[m];
        [a0 + tc * w0[m], a1 + tc * w1[m]]
    }

    /// Fused two-channel halfband interpolation sharing the same taps.
    #[inline]
    fn interpolate_pair(
        a: &mut Halfband,
        b: &mut Halfband,
        xa: f64,
        xb: f64,
    ) -> ([f64; 2], [f64; 2]) {
        if !Arc::ptr_eq(&a.taps, &b.taps) || a.sparse != b.sparse {
            return (a.interpolate(xa), b.interpolate(xb));
        }
        let taps = &*a.taps.taps;
        let m = taps.len() / 2;
        if a.sparse && m.is_multiple_of(2) {
            return (a.interpolate(xa), b.interpolate(xb));
        }
        let n = taps.len().div_ceil(2);
        let pa = a.pos;
        let pb = b.pos;
        a.line[pa] = xa;
        a.line[pa + n] = xa;
        b.line[pb] = xb;
        b.line[pb + n] = xb;
        let wa = &a.line[pa..pa + n];
        let wb = &b.line[pb..pb + n];
        a.pos = if pa == 0 { n - 1 } else { pa - 1 };
        b.pos = if pb == 0 { n - 1 } else { pb - 1 };
        if a.sparse {
            let mut ea = 0.0;
            let mut eb = 0.0;
            for ((&t, &sa), &sb) in a.taps.sparse_taps.iter().zip(wa).zip(wb) {
                ea += t * sa;
                eb += t * sb;
            }
            let tc = taps[m];
            let mid = m / 2;
            return ([ea + 0.0, tc * wa[mid]], [eb + 0.0, tc * wb[mid]]);
        }
        let mut acc_a = [0.0f64; 2];
        let mut acc_b = [0.0f64; 2];
        for ((pair, &sa), &sb) in a.taps.interp_pairs.iter().zip(wa).zip(wb) {
            acc_a[0] += pair.0[0] * sa;
            acc_a[1] += pair.0[1] * sa;
            acc_b[0] += pair.0[0] * sb;
            acc_b[1] += pair.0[1] * sb;
        }
        let last = taps[taps.len() - 1];
        (
            [acc_a[0] + last * wa[n - 1], acc_a[1]],
            [acc_b[0] + last * wb[n - 1], acc_b[1]],
        )
    }

    #[inline(always)]
    fn push_pair_stage(
        a: &mut Halfband,
        b: &mut Halfband,
        xa: f64,
        xb: f64,
    ) -> (Option<f64>, Option<f64>) {
        if !Arc::ptr_eq(&a.taps, &b.taps) || a.sparse != b.sparse || a.phase != b.phase {
            return (a.push(xa), b.push(xb));
        }
        let n = a.taps.taps.len();
        let wa_s = a.write_sample(xa);
        let wb_s = b.write_sample(xb);
        a.phase = !a.phase;
        b.phase = !b.phase;
        if !a.phase {
            return (None, None);
        }
        let wa = &a.line[wa_s..wa_s + n];
        let wb = &b.line[wb_s..wb_s + n];
        let [oa, ob] = if a.sparse {
            a.sum_two_sparse(wa, wb)
        } else {
            Self::sum_two_dense(&a.taps.taps, wa, wb)
        };
        (Some(oa), Some(ob))
    }

    pub fn reset(&mut self) {
        self.line.iter_mut().for_each(|v| *v = 0.0);
        self.pos = 0;
        self.phase = false;
    }
}

/// Taps in a decimator's halfbands before its last.
const FIRST_HALFBANDS: usize = 23;

/// Taps in a decimator's last halfband ([`Decimator::new`]): it passes to 0.417 of the output
/// rate and stops from 0.583 (20 and 28 kHz at 48 kHz) by about 100 dB.
pub const LAST_HALFBAND: usize = 79;

/// Taps in the oscillators' decimators' last halfband ([`Decimator::for_oscillators`]): it
/// passes to 0.4535 of the output rate and stops from 0.5465 (20 and 24.1 kHz at 44.1 kHz), so
/// that nothing folds into 20 Hz to 20 kHz at 44.1 kHz either (79 taps stop only from 25.7
/// kHz there; decisions.md R-BLEP, the owner's choice of 2026-10-16).
pub const OSCILLATOR_LAST_HALFBAND: usize = 139;

/// Decimation by 2^stages: a short halfband first, a long one last.
#[derive(Debug, Clone)]
pub struct Decimator {
    stages: Vec<Halfband>,
}

impl Decimator {
    /// `factor` is 1, 2, 4 or 8. The last stage passes 0..0.417 of its output Nyquist
    /// (20 kHz at 48 kHz) and stops from 0.583 (28 kHz) down by about 100 dB.
    pub fn new(factor: usize) -> Decimator {
        Self::with(factor, Halfband::new)
    }

    /// [`Decimator::new`] with sparse halfbands ([`Halfband::sparse`]; Potato).
    pub fn sparse(factor: usize) -> Decimator {
        Self::with(factor, Halfband::sparse)
    }

    /// [`Decimator::new`] for the oscillators' outputs: its last stage
    /// [`OSCILLATOR_LAST_HALFBAND`] taps long (decisions.md R-BLEP; at 4x, ULTRA's).
    pub fn for_oscillators(factor: usize) -> Decimator {
        Self::with_last(factor, OSCILLATOR_LAST_HALFBAND, Halfband::new)
    }

    fn with(factor: usize, make: fn(usize, f64) -> Halfband) -> Decimator {
        Self::with_last(factor, LAST_HALFBAND, make)
    }

    fn with_last(factor: usize, last: usize, make: fn(usize, f64) -> Halfband) -> Decimator {
        let stages = stages_len(factor);
        let stages = (0..stages)
            .map(|i| {
                if i + 1 == stages {
                    make(last, 10.06)
                } else {
                    make(FIRST_HALFBANDS, 10.06)
                }
            })
            .collect();
        Decimator { stages }
    }

    /// The group delay in output samples of a decimator by `factor` whose last stage is
    /// `last` taps long, as [`Decimator::delay`] gives it (nothing made).
    pub fn delay_of(factor: usize, last: usize) -> f64 {
        let n = stages_len(factor);
        (0..n)
            .map(|k| {
                let len = if k + 1 == n { last } else { FIRST_HALFBANDS };
                ((len | 1) / 2) as f64 / f64::from(1u32 << (n - k))
            })
            .sum()
    }

    #[inline]
    pub fn push(&mut self, x: f64) -> Option<f64> {
        match self.stages.as_mut_slice() {
            [] => Some(x),
            [s0] => s0.push(x),
            [s0, s1] => s1.push(s0.push(x)?),
            [s0, s1, s2] => s2.push(s1.push(s0.push(x)?)?),
            stages => {
                let mut v = x;
                for s in stages {
                    v = s.push(v)?;
                }
                Some(v)
            }
        }
    }

    /// Advance the full history. The last FIR sum feeds no state and
    /// can be left out when this sample has no listener.
    #[inline(always)]
    pub(crate) fn push_if(&mut self, x: f64, read: bool) -> Option<f64> {
        if read {
            return self.push(x);
        }
        match self.stages.as_mut_slice() {
            [] => None,
            [s0] => s0.push_if(x, false),
            [s0, s1] => s1.push_if(s0.push(x)?, false),
            [s0, s1, s2] => s2.push_if(s1.push(s0.push(x)?)?, false),
            stages => {
                let (last, earlier) = stages.split_last_mut()?;
                let mut v = x;
                for s in earlier {
                    v = s.push(v)?;
                }
                last.push_if(v, false)
            }
        }
    }

    /// Push four oversampled frames through three aligned 4x dense decimators (the three
    /// oscillator waveforms), fusing shared tap dot products across channels.
    #[inline]
    pub(crate) fn push_three_4x(
        decs: &mut [Decimator; 3],
        xs: [[f64; 3]; 4],
        read: [bool; 3],
    ) -> [f64; 3] {
        let [d0, d1, d2] = decs;
        if let ([s0a, s0b], [s1a, s1b], [s2a, s2b]) = (
            d0.stages.as_mut_slice(),
            d1.stages.as_mut_slice(),
            d2.stages.as_mut_slice(),
        ) && !s0a.sparse
            && !s1a.sparse
            && !s2a.sparse
            && !s0b.sparse
            && !s1b.sparse
            && !s2b.sparse
            && !s0a.phase
            && !s1a.phase
            && !s2a.phase
            && !s0b.phase
            && !s1b.phase
            && !s2b.phase
            && Arc::ptr_eq(&s0a.taps, &s1a.taps)
            && Arc::ptr_eq(&s0a.taps, &s2a.taps)
            && Arc::ptr_eq(&s0b.taps, &s1b.taps)
            && Arc::ptr_eq(&s0b.taps, &s2b.taps)
        {
            let n0 = s0a.taps.taps.len();
            let n1 = s0b.taps.taps.len();
            // Frame 0: stage 0 emits, stage 1 emits.
            let p0 = s0a.write_sample(xs[0][0]);
            let p1 = s1a.write_sample(xs[0][1]);
            let p2 = s2a.write_sample(xs[0][2]);
            let [y0, y1, y2] = Halfband::sum_three_dense(
                &s0a.taps.taps,
                &s0a.line[p0..p0 + n0],
                &s1a.line[p1..p1 + n0],
                &s2a.line[p2..p2 + n0],
            );
            let q0 = s0b.write_sample(y0);
            let q1 = s1b.write_sample(y1);
            let q2 = s2b.write_sample(y2);
            let out = match read {
                [true, false, false] => [s0b.sum(&s0b.line[q0..q0 + n1]), 0.0, 0.0],
                [false, true, false] => [0.0, s1b.sum(&s1b.line[q1..q1 + n1]), 0.0],
                [false, false, true] => [0.0, 0.0, s2b.sum(&s2b.line[q2..q2 + n1])],
                [true, true, false] => {
                    let [a, b] = Halfband::sum_two_dense(
                        &s0b.taps.taps,
                        &s0b.line[q0..q0 + n1],
                        &s1b.line[q1..q1 + n1],
                    );
                    [a, b, 0.0]
                }
                [true, false, true] => {
                    let [a, c] = Halfband::sum_two_dense(
                        &s0b.taps.taps,
                        &s0b.line[q0..q0 + n1],
                        &s2b.line[q2..q2 + n1],
                    );
                    [a, 0.0, c]
                }
                [false, true, true] => {
                    let [b, c] = Halfband::sum_two_dense(
                        &s0b.taps.taps,
                        &s1b.line[q1..q1 + n1],
                        &s2b.line[q2..q2 + n1],
                    );
                    [0.0, b, c]
                }
                [true, true, true] => Halfband::sum_three_dense(
                    &s0b.taps.taps,
                    &s0b.line[q0..q0 + n1],
                    &s1b.line[q1..q1 + n1],
                    &s2b.line[q2..q2 + n1],
                ),
                [false, false, false] => [0.0, 0.0, 0.0],
            };
            // Frame 1: stage 0 writes only.
            s0a.write_sample(xs[1][0]);
            s1a.write_sample(xs[1][1]);
            s2a.write_sample(xs[1][2]);
            // Frame 2: stage 0 emits, stage 1 writes only.
            let p0 = s0a.write_sample(xs[2][0]);
            let p1 = s1a.write_sample(xs[2][1]);
            let p2 = s2a.write_sample(xs[2][2]);
            let [y0, y1, y2] = Halfband::sum_three_dense(
                &s0a.taps.taps,
                &s0a.line[p0..p0 + n0],
                &s1a.line[p1..p1 + n0],
                &s2a.line[p2..p2 + n0],
            );
            s0b.write_sample(y0);
            s1b.write_sample(y1);
            s2b.write_sample(y2);
            // Frame 3: stage 0 writes only; all phases return to false.
            s0a.write_sample(xs[3][0]);
            s1a.write_sample(xs[3][1]);
            s2a.write_sample(xs[3][2]);
            return out;
        }
        let mut out = [0.0; 3];
        for frame in xs {
            if let Some(v) = d0.push_if(frame[0], read[0]) {
                out[0] = v;
            }
            if let Some(v) = d1.push_if(frame[1], read[1]) {
                out[1] = v;
            }
            if let Some(v) = d2.push_if(frame[2], read[2]) {
                out[2] = v;
            }
        }
        out
    }

    /// Push eight samples through an 8x decimator, returning the emitted output sample.
    #[inline]
    pub(crate) fn push_8(&mut self, xs: &[f64; 8]) -> f64 {
        if let [s0, s1, s2] = self.stages.as_mut_slice()
            && !s0.phase
            && !s1.phase
            && !s2.phase
        {
            let n0 = s0.taps.taps.len();
            let n1 = s1.taps.taps.len();
            let n2 = s2.taps.taps.len();
            // k = 0: s0 -> s1 -> s2 emits
            let p = s0.write_sample(xs[0]);
            let y0 = s0.sum(&s0.line[p..p + n0]);
            let q = s1.write_sample(y0);
            let z0 = s1.sum(&s1.line[q..q + n1]);
            let r = s2.write_sample(z0);
            let out = s2.sum(&s2.line[r..r + n2]);
            // k = 1
            s0.write_sample(xs[1]);
            // k = 2: s0 -> s1 writes
            let p = s0.write_sample(xs[2]);
            let y1 = s0.sum(&s0.line[p..p + n0]);
            s1.write_sample(y1);
            // k = 3
            s0.write_sample(xs[3]);
            // k = 4: s0 -> s1 -> s2 writes
            let p = s0.write_sample(xs[4]);
            let y2 = s0.sum(&s0.line[p..p + n0]);
            let q = s1.write_sample(y2);
            let z1 = s1.sum(&s1.line[q..q + n1]);
            s2.write_sample(z1);
            // k = 5
            s0.write_sample(xs[5]);
            // k = 6: s0 -> s1 writes
            let p = s0.write_sample(xs[6]);
            let y3 = s0.sum(&s0.line[p..p + n0]);
            s1.write_sample(y3);
            // k = 7
            s0.write_sample(xs[7]);
            return out;
        }
        let mut out = 0.0;
        for &x in xs {
            if let Some(o) = self.push(x) {
                out = o;
            }
        }
        out
    }

    /// Push one sample into each of two matched decimators side by side.
    #[inline]
    pub(crate) fn push_pair(
        a: &mut Decimator,
        b: &mut Decimator,
        xa: f64,
        xb: f64,
    ) -> (Option<f64>, Option<f64>) {
        match (a.stages.as_mut_slice(), b.stages.as_mut_slice()) {
            ([], []) => (Some(xa), Some(xb)),
            ([a0], [b0]) => Halfband::push_pair_stage(a0, b0, xa, xb),
            ([a0, a1], [b0, b1]) => match Halfband::push_pair_stage(a0, b0, xa, xb) {
                (Some(ya), Some(yb)) => Halfband::push_pair_stage(a1, b1, ya, yb),
                (Some(ya), None) => (a1.push(ya), None),
                (None, Some(yb)) => (None, b1.push(yb)),
                (None, None) => (None, None),
            },
            ([a0, a1, a2], [b0, b1, b2]) => match Halfband::push_pair_stage(a0, b0, xa, xb) {
                (Some(ya), Some(yb)) => match Halfband::push_pair_stage(a1, b1, ya, yb) {
                    (Some(za), Some(zb)) => Halfband::push_pair_stage(a2, b2, za, zb),
                    (Some(za), None) => (a2.push(za), None),
                    (None, Some(zb)) => (None, b2.push(zb)),
                    (None, None) => (None, None),
                },
                (Some(ya), None) => (a1.push(ya).and_then(|z| a2.push(z)), None),
                (None, Some(yb)) => (None, b1.push(yb).and_then(|z| b2.push(z))),
                (None, None) => (None, None),
            },
            _ => (a.push(xa), b.push(xb)),
        }
    }

    /// Group delay in output samples: each stage's delay at its own input rate, which is
    /// 2^(stages left, itself included) times the output rate.
    pub fn delay(&self) -> f64 {
        let n = self.stages.len();
        self.stages
            .iter()
            .enumerate()
            .map(|(k, s)| s.delay() as f64 / f64::from(1u32 << (n - k)))
            .sum()
    }

    pub fn reset(&mut self) {
        self.stages.iter_mut().for_each(Halfband::reset);
    }
}

/// Interpolation by 2^stages: zero-stuffing and the same halfband filters as [`Decimator`]
/// in the reverse order (long first), with the gain of two each stage needs.
#[derive(Debug, Clone)]
pub struct Interpolator {
    stages: Vec<Halfband>,
    factor: usize,
}

impl Interpolator {
    /// `factor` is 1, 2, 4 or 8.
    pub fn new(factor: usize) -> Interpolator {
        Self::with(factor, Halfband::new)
    }

    /// [`Interpolator::new`] with sparse halfbands ([`Halfband::sparse`]; Potato): each
    /// stuffed zero's output takes one tap.
    pub fn sparse(factor: usize) -> Interpolator {
        Self::with(factor, Halfband::sparse)
    }

    fn with(factor: usize, make: fn(usize, f64) -> Halfband) -> Interpolator {
        let stages = stages_len(factor);
        let stages = (0..stages)
            .map(|i| {
                if i == 0 {
                    make(79, 10.06)
                } else {
                    make(23, 10.06)
                }
            })
            .collect();
        Interpolator {
            stages,
            factor: 1 << (stages_len(factor)),
        }
    }

    pub fn factor(&self) -> usize {
        self.factor
    }

    /// One input sample to `factor` output samples.
    #[inline]
    pub fn push(&mut self, x: f64, out: &mut [f64]) {
        match self.stages.as_mut_slice() {
            [] => {
                out[0] = x;
            }
            [first] => {
                let [a, b] = first.interpolate(2.0 * x);
                out[0] = a;
                out[1] = b;
            }
            [first, last] => {
                let [a, b] = first.interpolate(2.0 * x);
                let [s, t] = last.interpolate(2.0 * a);
                let [u, v] = last.interpolate(2.0 * b);
                out[..4].copy_from_slice(&[s, t, u, v]);
            }
            [s0, s1, s2] => {
                let [a, b] = s0.interpolate(2.0 * x);
                let [c, d] = s1.interpolate(2.0 * a);
                let [e, f] = s1.interpolate(2.0 * b);
                let [y0, y1] = s2.interpolate(2.0 * c);
                let [y2, y3] = s2.interpolate(2.0 * d);
                let [y4, y5] = s2.interpolate(2.0 * e);
                let [y6, y7] = s2.interpolate(2.0 * f);
                out[..8].copy_from_slice(&[y0, y1, y2, y3, y4, y5, y6, y7]);
            }
            stages => {
                let mut buf = [0.0f64; 8];
                let mut n = 1usize;
                buf[0] = x;
                for s in stages {
                    let mut next = [0.0f64; 8];
                    for i in 0..n {
                        [next[2 * i], next[2 * i + 1]] = s.interpolate(2.0 * buf[i]);
                    }
                    n *= 2;
                    buf = next;
                }
                out[..n].copy_from_slice(&buf[..n]);
            }
        }
    }

    /// Push one input sample into each of two matched interpolators side by side.
    #[inline]
    pub(crate) fn push_pair(
        a: &mut Interpolator,
        b: &mut Interpolator,
        xa: f64,
        xb: f64,
        out_a: &mut [f64],
        out_b: &mut [f64],
    ) {
        match (a.stages.as_mut_slice(), b.stages.as_mut_slice()) {
            ([], []) => {
                out_a[0] = xa;
                out_b[0] = xb;
            }
            ([a0], [b0]) => {
                let ([a00, a01], [b00, b01]) =
                    Halfband::interpolate_pair(a0, b0, 2.0 * xa, 2.0 * xb);
                out_a[0] = a00;
                out_a[1] = a01;
                out_b[0] = b00;
                out_b[1] = b01;
            }
            ([a0, a1], [b0, b1]) => {
                let ([aa, ab], [ba, bb]) = Halfband::interpolate_pair(a0, b0, 2.0 * xa, 2.0 * xb);
                let ([a_s, a_t], [b_s, b_t]) =
                    Halfband::interpolate_pair(a1, b1, 2.0 * aa, 2.0 * ba);
                let ([a_u, a_v], [b_u, b_v]) =
                    Halfband::interpolate_pair(a1, b1, 2.0 * ab, 2.0 * bb);
                out_a[..4].copy_from_slice(&[a_s, a_t, a_u, a_v]);
                out_b[..4].copy_from_slice(&[b_s, b_t, b_u, b_v]);
            }
            _ => {
                a.push(xa, out_a);
                b.push(xb, out_b);
            }
        }
    }

    /// Group delay in input samples.
    pub fn delay(&self) -> f64 {
        self.stages
            .iter()
            .enumerate()
            .map(|(k, s)| s.delay() as f64 / f64::from(1u32 << (k + 1)))
            .sum()
    }

    /// The group delay in input samples of an interpolator by `factor`, as
    /// [`Interpolator::delay`] gives it (nothing made).
    pub fn delay_of(factor: usize) -> f64 {
        (0..stages_len(factor))
            .map(|k| {
                let len = if k == 0 {
                    LAST_HALFBAND
                } else {
                    FIRST_HALFBANDS
                };
                ((len | 1) / 2) as f64 / f64::from(1u32 << (k + 1))
            })
            .sum()
    }

    pub fn reset(&mut self) {
        self.stages.iter_mut().for_each(Halfband::reset);
    }
}

/// The halfband stages for an oversampling factor; any other factor than 1, 2, 4 or 8 is a
/// caller's error, not something to round.
fn stages_len(factor: usize) -> u32 {
    match factor {
        1 => 0,
        2 => 1,
        4 => 2,
        8 => 3,
        _ => panic!("oversampling factor {factor}: 1, 2, 4 or 8"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dense_halfband_accumulates_negative_zeros_to_positive_zero() {
        for len in [3, 5, 23, 47, 79, 139] {
            let mut filter = Halfband::new(len, 10.06);
            let taps = &filter.taps.taps;
            // Make every product -0.0, including those with negative taps.
            let window: Vec<_> = taps.iter().map(|&t| 0.0_f64.copysign(-t)).collect();
            let pair = Halfband::sum_two_dense(taps, &window, &window);

            // The filter window holds the newest sample first.
            let mut out = 0.0;
            for &x in window.iter().rev() {
                out = filter.filter(x);
            }
            assert_eq!(out.to_bits(), 0.0_f64.to_bits(), "len={len}");
            assert_eq!(pair.map(f64::to_bits), [out.to_bits(); 2], "len={len}");
        }
    }

    #[test]
    fn interpolation_matches_explicit_zero_stuffing_to_the_bit() {
        for factor in [1, 2, 4, 8] {
            for sparse in [false, true] {
                let mut up = if sparse {
                    Interpolator::sparse(factor)
                } else {
                    Interpolator::new(factor)
                };
                let mut reference = up.stages.clone();
                for i in 0..768 {
                    if i == 317 {
                        up.reset();
                        reference.iter_mut().for_each(Halfband::reset);
                    }
                    let x = match i {
                        0 => 1.0,
                        120 => -0.0,
                        180 => f64::from_bits(1),
                        264 => f64::NAN,
                        492 => f64::INFINITY,
                        563 => f64::NEG_INFINITY,
                        _ => f64::from((i * 137) % 257 - 128) / 128.0,
                    };
                    let mut actual = [0.0; 8];
                    up.push(x, &mut actual);
                    let mut expected = [0.; 8];
                    expected[0] = x;
                    let mut n = 1;
                    for stage in &mut reference {
                        let input = expected;
                        for k in 0..n {
                            expected[k * 2] = stage.filter(2. * input[k]);
                            expected[k * 2 + 1] = if sparse {
                                stage.filter_stuffed_zero()
                            } else {
                                stage.filter(0.)
                            };
                        }
                        n *= 2;
                    }
                    assert_eq!(
                        actual.map(f64::to_bits),
                        expected.map(f64::to_bits),
                        "{factor}x sparse={sparse} at {i}"
                    );
                }
            }
        }
    }

    #[test]
    fn the_kernels_corrections_end_where_they_reach() {
        let t = blep_tables();
        let k = BLEP_DELAY as f64;
        // The step rises from 0 to 1, the ramp's slope from 0 to 1, the impulse's area is 1.
        assert!(BlepTables::at(&t.step, -k).abs() < 1e-12);
        assert!((BlepTables::at(&t.step, k) - 1.0).abs() < 1e-9);
        assert!(BlepTables::at(&t.ramp, -k).abs() < 1e-12);
        assert!((BlepTables::at(&t.ramp, k) - k).abs() < 1e-6);
        let area: f64 = (0..t.imp.len() - 1)
            .map(|i| 0.5 * (t.imp[i] + t.imp[i + 1]) / BLEP_POINTS as f64)
            .sum();
        assert!((area - 1.0).abs() < 1e-6, "{area}");
        // A rounded corner's correction ends too.
        assert!(t.fillet(k + 3.0, 2.0).abs() < 1e-9);
        assert!(t.fillet(-k, 2.0).abs() < 1e-12);
    }

    #[test]
    fn a_decimators_delay_is_known_before_it_is_made() {
        for factor in [1, 2, 4, 8] {
            let d = Decimator::new(factor).delay();
            assert_eq!(Decimator::delay_of(factor, LAST_HALFBAND), d);
            let d = Decimator::for_oscillators(factor).delay();
            assert_eq!(Decimator::delay_of(factor, OSCILLATOR_LAST_HALFBAND), d);
        }
        for factor in [1, 2, 4, 8] {
            assert_eq!(
                Interpolator::delay_of(factor),
                Interpolator::new(factor).delay()
            );
        }
        // At ULTRA's 4x the longer last stage is 15 samples later.
        assert_eq!(
            Decimator::delay_of(4, OSCILLATOR_LAST_HALFBAND)
                - Decimator::delay_of(4, LAST_HALFBAND),
            15.0
        );
    }

    #[test]
    fn a_corrected_step_settles_on_the_step() {
        // A step of 1 between samples, wherever it falls: the corrected line comes out
        // [`BLEP_DELAY`] late, at 0 before the kernel's reach and 1 after it, and its samples
        // sum to the continuous step's area, centred on the step's time (the naive samples'
        // and 1/2 - `frac` more).
        for frac in [0.01, 0.25, 0.5, 0.99, 1.0] {
            let mut l = BlepLine::default();
            let mut out = Vec::new();
            for n in 0..80 {
                if n == 40 {
                    l.step(1.0, frac);
                }
                out.push(l.push(if n >= 40 { 1.0 } else { 0.0 }));
            }
            assert!(out[..40 - 1].iter().all(|v| v.abs() < 1e-12), "{frac}");
            assert!(
                out[40 + 2 * BLEP_DELAY..]
                    .iter()
                    .all(|v| (v - 1.0).abs() < 1e-9)
            );
            let naive = (80 - BLEP_DELAY - 40) as f64;
            let sum: f64 = out.iter().sum();
            assert!(
                (sum - naive - (0.5 - frac)).abs() < 1e-5,
                "{frac}: {sum} {naive}"
            );
        }
    }

    #[test]
    fn fused_decimators_and_pair_resamplers_match_scalar_bits() {
        // 3-channel 4x oscillator decimator across every read mask.
        for mask in 0u8..8 {
            let read = [mask & 1 != 0, mask & 2 != 0, mask & 4 != 0];
            let mut fused = [
                Decimator::for_oscillators(4),
                Decimator::for_oscillators(4),
                Decimator::for_oscillators(4),
            ];
            let mut scalar = fused.clone();
            for step in 0..96 {
                let xs: [[f64; 3]; 4] = std::array::from_fn(|k| {
                    std::array::from_fn(|c| match (step, c, k) {
                        (10, _, _) => -0.0,
                        (11, _, _) => 0.0,
                        (12, _, _) => f64::from_bits(1),
                        _ => libm::sin((step * 4 + k) as f64 * (0.17 + 0.05 * c as f64)),
                    })
                });
                let got = Decimator::push_three_4x(&mut fused, xs, read);
                let mut want = [0.0f64; 3];
                for frame in xs {
                    for c in 0..3 {
                        if let Some(v) = scalar[c].push_if(frame[c], read[c]) {
                            want[c] = v;
                        }
                    }
                }
                assert_eq!(
                    got.map(f64::to_bits),
                    want.map(f64::to_bits),
                    "mask={mask} step={step}"
                );
            }
        }

        // 8x block decimator (sparse and dense).
        for sparse in [false, true] {
            let mut fused = if sparse {
                Decimator::sparse(8)
            } else {
                Decimator::new(8)
            };
            let mut scalar = fused.clone();
            for step in 0..96 {
                let xs: [f64; 8] = std::array::from_fn(|k| match (step, k) {
                    (5, _) => -0.0,
                    (6, _) => f64::from_bits(1),
                    _ => libm::cos((step * 8 + k) as f64 * 0.11),
                });
                let got = fused.push_8(&xs);
                let mut want = 0.0;
                for x in xs {
                    if let Some(o) = scalar.push(x) {
                        want = o;
                    }
                }
                assert_eq!(
                    got.to_bits(),
                    want.to_bits(),
                    "push_8 sparse={sparse} step={step}"
                );
            }
        }

        // Paired interpolators and decimators (factors 1, 2, 4, sparse and dense).
        for factor in [1, 2, 4] {
            for sparse in [false, true] {
                let mut ua = if sparse {
                    Interpolator::sparse(factor)
                } else {
                    Interpolator::new(factor)
                };
                let mut ub = ua.clone();
                let mut sa = ua.clone();
                let mut sb = ub.clone();
                let mut da = if sparse {
                    Decimator::sparse(factor)
                } else {
                    Decimator::new(factor)
                };
                let mut db = da.clone();
                let mut dsa = da.clone();
                let mut dsb = db.clone();
                for step in 0..128 {
                    let xa = if step == 17 {
                        -0.0
                    } else {
                        libm::sin(step as f64 * 0.23)
                    };
                    let xb = if step == 29 {
                        -0.0
                    } else {
                        libm::cos(step as f64 * 0.31)
                    };
                    let (mut oa, mut ob) = ([0.0; 8], [0.0; 8]);
                    let (mut ea, mut eb) = ([0.0; 8], [0.0; 8]);
                    Interpolator::push_pair(&mut ua, &mut ub, xa, xb, &mut oa, &mut ob);
                    sa.push(xa, &mut ea);
                    sb.push(xb, &mut eb);
                    assert_eq!(oa.map(f64::to_bits), ea.map(f64::to_bits));
                    assert_eq!(ob.map(f64::to_bits), eb.map(f64::to_bits));
                    for k in 0..factor {
                        let got = Decimator::push_pair(&mut da, &mut db, oa[k], ob[k]);
                        let want = (dsa.push(ea[k]), dsb.push(eb[k]));
                        assert_eq!(got.0.map(f64::to_bits), want.0.map(f64::to_bits));
                        assert_eq!(got.1.map(f64::to_bits), want.1.map(f64::to_bits));
                    }
                }
            }
        }
    }
}
