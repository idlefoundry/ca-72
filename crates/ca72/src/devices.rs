//! Device parameters, the same values as `circuits/models/mm-devices.lib` (a lab test
//! checks they agree), and the few device equations the real-time models use.

use std::ops::{Add, Div, Mul, Sub};

/// Two aligned f64 lanes for safe, bit-exact paired arithmetic.
#[derive(Clone, Copy, Debug)]
#[repr(C, align(16))]
struct F2([f64; 2]);

impl F2 {
    #[inline(always)]
    const fn splat(x: f64) -> Self {
        F2([x, x])
    }

    #[inline(always)]
    fn sqrt_nonneg(self) -> Self {
        F2([exact_sqrt(self.0[0]), exact_sqrt(self.0[1])])
    }
}

impl Add for F2 {
    type Output = Self;
    #[inline(always)]
    fn add(self, rhs: Self) -> Self {
        F2([self.0[0] + rhs.0[0], self.0[1] + rhs.0[1]])
    }
}

impl Sub for F2 {
    type Output = Self;
    #[inline(always)]
    fn sub(self, rhs: Self) -> Self {
        F2([self.0[0] - rhs.0[0], self.0[1] - rhs.0[1]])
    }
}

impl Mul for F2 {
    type Output = Self;
    #[inline(always)]
    fn mul(self, rhs: Self) -> Self {
        F2([self.0[0] * rhs.0[0], self.0[1] * rhs.0[1]])
    }
}

impl Div for F2 {
    type Output = Self;
    #[inline(always)]
    fn div(self, rhs: Self) -> Self {
        F2([self.0[0] / rhs.0[0], self.0[1] / rhs.0[1]])
    }
}

/// Hardware IEEE-754 square root on non-negative inputs (correctly rounded, bit-identical
/// to `libm::sqrt` across platforms), falling back to `libm::sqrt` for negatives/NaNs.
#[inline(always)]
pub(crate) fn exact_sqrt(x: f64) -> f64 {
    if x >= 0.0 { x.sqrt() } else { libm::sqrt(x) }
}

/// Boltzmann's constant over the electron charge, V/K.
pub const K_OVER_Q: f64 = 8.617_333_262e-5;

/// Thermal voltage at a temperature in Celsius.
pub fn vt(celsius: f64) -> f64 {
    K_OVER_Q * (celsius + 273.15)
}

/// The Gummel-Poon parameters the real-time models use (DC, forward active region).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Bjt {
    /// Saturation current at 25 C, A.
    pub is: f64,
    /// Ideal forward beta.
    pub bf: f64,
    /// Base-emitter leakage saturation current, A, and its emission coefficient.
    pub ise: f64,
    pub ne: f64,
    /// Forward Early voltage, V.
    pub vaf: f64,
    /// Forward high-injection knee current, A (infinite if the model has none).
    pub ikf: f64,
    /// Ideal reverse beta (saturation).
    pub br: f64,
    /// Base, emitter and collector resistance, ohm.
    pub rb: f64,
    pub re: f64,
    pub rc: f64,
    /// Junction capacitances at zero bias (F), built-in potentials (V) and grading
    /// exponents, base-emitter then base-collector; forward transit time (s). Used for the
    /// small parasitic capacitances some models add at their operating point; not
    /// temperature-scaled (docs/circuit/assumptions.md A4).
    pub cje: f64,
    pub vje: f64,
    pub mje: f64,
    pub cjc: f64,
    pub vjc: f64,
    pub mjc: f64,
    pub tf: f64,
    /// Temperature laws: saturation current exponent, beta exponent, energy gap (eV); the
    /// parameters above are at `tnom` C.
    pub xti: f64,
    pub xtb: f64,
    pub eg: f64,
    pub tnom: f64,
}

/// One transistor of a CA3046 array (`CA3046_NPN`, data-sheet derived; components.md).
pub const CA3046: Bjt = Bjt {
    is: 9.3e-16,
    bf: 110.0,
    ise: 9.1e-13,
    ne: 2.0,
    vaf: 64.0,
    ikf: f64::INFINITY,
    br: 1.0,
    rb: 100.0,
    re: 2.0,
    rc: 20.0,
    cje: 1.0e-12,
    vje: 0.75,
    mje: 0.33,
    cjc: 1.0e-12,
    vjc: 0.75,
    mjc: 0.33,
    tf: 0.28e-9,
    xti: 3.0,
    xtb: 1.5,
    eg: 1.11,
    tnom: 25.0,
};

/// A differential pair behind its series drop: the solution of z = a - b tanh(z / two_vt)
/// (a: the pair's open-circuit input, b: the drop per unit of its tanh), as tanh(z / two_vt)
/// and its derivative in a.
pub fn degenerated(a: f64, b: f64, two_vt: f64) -> (f64, f64) {
    let mut z = f64::NAN;
    degenerated_from(a, b, two_vt, &mut z)
}

/// [`degenerated`] from a warm start `z` (the same pair's last solution; NaN for none),
/// which it updates: the same solution to its tolerance in fewer steps (performance).
pub fn degenerated_from(a: f64, b: f64, two_vt: f64, z: &mut f64) -> (f64, f64) {
    let mut x = if z.is_finite() {
        *z
    } else {
        a / (1.0 + b / two_vt)
    };
    let mut t = 0.0;
    let mut last = 0.0;
    for _ in 0..8 {
        t = crate::ulp::tanh(x / two_vt);
        last = (x + b * t - a) / (1.0 + b * (1.0 - t * t) / two_vt);
        x -= last;
        if last.abs() <= 1e-15 * (1.0 + a.abs()) {
            break;
        }
    }
    if last.abs() > 1e-15 * (1.0 + a.abs()) {
        crate::unconverged::note(crate::unconverged::Solver::DegeneratedPair);
    }
    *z = x;
    // tanh at the final x from the last one: the step was at most 1e-15 (1 + |a|), so the
    // first-order update is exact to far below an ulp (one tanh fewer a call).
    let t = if last.abs() <= 1e-12 * (1.0 + a.abs()) {
        t - (1.0 - t * t) * last / two_vt
    } else {
        crate::ulp::tanh(x / two_vt)
    };
    let s = (1.0 - t * t) / two_vt;
    (t, s / (1.0 + b * s))
}

/// A pair's warm start for [`degenerated_warm`]: its last solution, and an anchor, a point
/// whose tanh was taken exactly (libm) near which tanh follows from the anchor's by the
/// addition formula (performance).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PairWarm {
    z: f64,
    at: f64,
    t: f64,
}

impl PairWarm {
    /// No solution yet.
    pub const COLD: PairWarm = PairWarm {
        z: f64::NAN,
        at: f64::NAN,
        t: f64::NAN,
    };

    #[inline(always)]
    fn anchored(anchor: f64, d: f64) -> f64 {
        let d2 = d * d;
        let td = d * (1.0 - d2 * (1.0 / 3.0 - d2 * (2.0 / 15.0 - d2 * (17.0 / 315.0))));
        (anchor + td) / (1.0 + anchor * td)
    }

    #[inline(always)]
    fn anchored_pair(anchor: F2, d: F2) -> F2 {
        let one = F2::splat(1.0);
        let d2 = d * d;
        let td = d
            * (one
                - d2 * (F2::splat(1.0 / 3.0)
                    - d2 * (F2::splat(2.0 / 15.0) - d2 * F2::splat(17.0 / 315.0))));
        (anchor + td) / (one + anchor * td)
    }

    /// tanh(u): within 0.01 of the anchor from the anchor's exact value,
    /// tanh(a + d) = (tanh a + tanh d) / (1 + tanh a tanh d) with tanh d to its d^7 term
    /// (what that leaves is under 3e-18 of tanh d), within an ulp or two of libm's; farther,
    /// libm's (inside a High Fidelity or Potato tick the fast one, within 2e-14 of it:
    /// decisions.md R13), which becomes the anchor. Every value comes from an exact anchor,
    /// so the rounding does not accumulate.
    #[inline(always)]
    fn tanh_with(&mut self, u: f64, fast: bool) -> f64 {
        let d = u - self.at;
        if d.abs() < 0.01 {
            Self::anchored(self.t, d)
        } else {
            let t = if fast && !cfg!(feature = "count") {
                crate::fast::tanh(u)
            } else {
                crate::ulp::tanh_in_tick(u)
            };
            self.at = u;
            self.t = t;
            t
        }
    }
}

/// [`degenerated_from`] with its tanh from the pair's anchor ([`PairWarm`]): the same
/// solution to within an ulp or two of its tanh, most of libm's tanh calls saved.
pub fn degenerated_warm(a: f64, b: f64, two_vt: f64, w: &mut PairWarm) -> (f64, f64) {
    degenerated_warm_to(a, b, two_vt, w, 1e-15)
}

/// [`degenerated_warm`] to a relative tolerance `tol` of its Newton step (Potato's
/// looser).
pub fn degenerated_warm_to(a: f64, b: f64, two_vt: f64, w: &mut PairWarm, tol: f64) -> (f64, f64) {
    let fast = crate::ulp::fast_enabled();
    let mut x = if w.z.is_finite() {
        w.z
    } else {
        a / (1.0 + b / two_vt)
    };
    let scale = 1.0 + a.abs();
    let limit = tol * scale;
    let mut t = 0.0;
    let mut last = 0.0;
    for _ in 0..8 {
        t = w.tanh_with(x / two_vt, fast);
        last = (x + b * t - a) / (1.0 + b * (1.0 - t * t) / two_vt);
        x -= last;
        if last.abs() <= limit {
            break;
        }
    }
    if last.abs() > limit {
        crate::unconverged::note(crate::unconverged::Solver::DegeneratedPair);
    }
    w.z = x;
    let t = if last.abs() <= 1e-12 * scale {
        t - (1.0 - t * t) * last / two_vt
    } else {
        w.tanh_with(x / two_vt, fast)
    };
    let s = (1.0 - t * t) / two_vt;
    (t, s / (1.0 + b * s))
}

/// Advance the ladder's four independent transistor-pair Newton solves together.
/// A lane that converges retains its final values while the others finish.
pub(crate) fn degenerated_ladder(
    a: [f64; 4],
    b: [f64; 4],
    two_vt: [f64; 4],
    w: &mut [PairWarm; 5],
) -> ([f64; 4], [f64; 4]) {
    let mut x: [f64; 4] = std::array::from_fn(|i| {
        if w[i + 1].z.is_finite() {
            w[i + 1].z
        } else {
            a[i] / (1.0 + b[i] / two_vt[i])
        }
    });
    let scale: [f64; 4] = a.map(|v| 1.0 + v.abs());
    let tolerance: [f64; 4] = scale.map(|s| 1e-15 * s);
    let (mut t, mut last, mut active) = ([0.0; 4], [0.0; 4], [true; 4]);
    let mut anchors: [f64; 4] = std::array::from_fn(|i| w[i + 1].at);
    let mut values: [f64; 4] = std::array::from_fn(|i| w[i + 1].t);
    let a0 = F2([a[0], a[1]]);
    let a1 = F2([a[2], a[3]]);
    let b0 = F2([b[0], b[1]]);
    let b1 = F2([b[2], b[3]]);
    let tv0 = F2([two_vt[0], two_vt[1]]);
    let tv1 = F2([two_vt[2], two_vt[3]]);
    let one = F2::splat(1.0);
    let mut remaining = 4u8;
    for _ in 0..8 {
        if remaining == 4 {
            let x0 = F2([x[0], x[1]]);
            let x1 = F2([x[2], x[3]]);
            let u0 = x0 / tv0;
            let u1 = x1 / tv1;
            let d0 = u0 - F2([anchors[0], anchors[1]]);
            let d1 = u1 - F2([anchors[2], anchors[3]]);
            let near0 = d0.0[0].abs() < 0.01;
            let near1 = d0.0[1].abs() < 0.01;
            let near2 = d1.0[0].abs() < 0.01;
            let near3 = d1.0[1].abs() < 0.01;
            let (next0, next1) = if near0 && near1 && near2 && near3 {
                (
                    PairWarm::anchored_pair(F2([values[0], values[1]]), d0),
                    PairWarm::anchored_pair(F2([values[2], values[3]]), d1),
                )
            } else if !(near0 || near1 || near2 || near3) && !cfg!(feature = "count") {
                let u = [u0.0[0], u0.0[1], u1.0[0], u1.0[1]];
                let fresh = crate::fast::tanh_lanes(u);
                anchors = u;
                values = fresh;
                (F2([fresh[0], fresh[1]]), F2([fresh[2], fresh[3]]))
            } else {
                let u = [u0.0[0], u0.0[1], u1.0[0], u1.0[1]];
                let d = [d0.0[0], d0.0[1], d1.0[0], d1.0[1]];
                let near = [near0, near1, near2, near3];
                let next: [f64; 4] = std::array::from_fn(|i| {
                    if near[i] {
                        PairWarm::anchored(values[i], d[i])
                    } else {
                        let v = if !cfg!(feature = "count") {
                            crate::fast::tanh(u[i])
                        } else {
                            crate::ulp::tanh_in_tick(u[i])
                        };
                        anchors[i] = u[i];
                        values[i] = v;
                        v
                    }
                });
                (F2([next[0], next[1]]), F2([next[2], next[3]]))
            };
            let dx0 = (x0 + b0 * next0 - a0) / (one + b0 * (one - next0 * next0) / tv0);
            let dx1 = (x1 + b1 * next1 - a1) / (one + b1 * (one - next1 * next1) / tv1);
            let nx0 = x0 - dx0;
            let nx1 = x1 - dx1;
            t = [next0.0[0], next0.0[1], next1.0[0], next1.0[1]];
            last = [dx0.0[0], dx0.0[1], dx1.0[0], dx1.0[1]];
            x = [nx0.0[0], nx0.0[1], nx1.0[0], nx1.0[1]];
            for i in 0..4 {
                if last[i].abs() <= tolerance[i] {
                    active[i] = false;
                    remaining -= 1;
                }
            }
            if remaining == 0 {
                break;
            }
        } else {
            for i in 0..4 {
                if !active[i] {
                    continue;
                }
                let ui = x[i] / two_vt[i];
                let di = ui - anchors[i];
                let next = if di.abs() < 0.01 {
                    PairWarm::anchored(values[i], di)
                } else {
                    let v = if !cfg!(feature = "count") {
                        crate::fast::tanh(ui)
                    } else {
                        crate::ulp::tanh_in_tick(ui)
                    };
                    anchors[i] = ui;
                    values[i] = v;
                    v
                };
                let dx =
                    (x[i] + b[i] * next - a[i]) / (1.0 + b[i] * (1.0 - next * next) / two_vt[i]);
                t[i] = next;
                last[i] = dx;
                x[i] -= dx;
                if dx.abs() <= tolerance[i] {
                    active[i] = false;
                    remaining -= 1;
                }
            }
            if remaining == 0 {
                break;
            }
        }
    }
    for i in 0..4 {
        if last[i].abs() > tolerance[i] {
            crate::unconverged::note(crate::unconverged::Solver::DegeneratedPair);
        }
        w[i + 1].at = anchors[i];
        w[i + 1].t = values[i];
        w[i + 1].z = x[i];
    }
    if last[0].abs() <= 1e-12 * scale[0]
        && last[1].abs() <= 1e-12 * scale[1]
        && last[2].abs() <= 1e-12 * scale[2]
        && last[3].abs() <= 1e-12 * scale[3]
    {
        let t0 = F2([t[0], t[1]]);
        let t1 = F2([t[2], t[3]]);
        let l0 = F2([last[0], last[1]]);
        let l1 = F2([last[2], last[3]]);
        let t0 = t0 - (one - t0 * t0) * l0 / tv0;
        let t1 = t1 - (one - t1 * t1) * l1 / tv1;
        let s0 = (one - t0 * t0) / tv0;
        let s1 = (one - t1 * t1) / tv1;
        let sl0 = s0 / (one + b0 * s0);
        let sl1 = s1 / (one + b1 * s1);
        return (
            [t0.0[0], t0.0[1], t1.0[0], t1.0[1]],
            [sl0.0[0], sl0.0[1], sl1.0[0], sl1.0[1]],
        );
    }
    let mut slope = [0.0; 4];
    for i in 0..4 {
        t[i] = if last[i].abs() <= 1e-12 * scale[i] {
            t[i] - (1.0 - t[i] * t[i]) * last[i] / two_vt[i]
        } else {
            w[i + 1].tanh_with(x[i] / two_vt[i], true)
        };
        let s = (1.0 - t[i] * t[i]) / two_vt[i];
        slope[i] = s / (1.0 + b[i] * s);
    }
    (t, slope)
}

/// Advance two independent transistor-pair Newton solves side by side in paired `F2` lanes,
/// preserving exact scalar operation order and warm starts for each voice.
pub(crate) fn degenerated_warm_pair(
    a: [f64; 2],
    b: [f64; 2],
    two_vt: [f64; 2],
    w0: &mut PairWarm,
    w1: &mut PairWarm,
) -> ([f64; 2], [f64; 2]) {
    let fast = crate::ulp::fast_enabled();
    if !fast {
        let (t0, s0) = degenerated_warm(a[0], b[0], two_vt[0], w0);
        let (t1, s1) = degenerated_warm(a[1], b[1], two_vt[1], w1);
        return ([t0, t1], [s0, s1]);
    }
    let av = F2(a);
    let bv = F2(b);
    let tv = F2(two_vt);
    let one = F2::splat(1.0);
    let mut x = [
        if w0.z.is_finite() {
            w0.z
        } else {
            a[0] / (1.0 + b[0] / two_vt[0])
        },
        if w1.z.is_finite() {
            w1.z
        } else {
            a[1] / (1.0 + b[1] / two_vt[1])
        },
    ];
    let scale = [1.0 + a[0].abs(), 1.0 + a[1].abs()];
    let limit = [1e-15 * scale[0], 1e-15 * scale[1]];
    let mut t = [0.0; 2];
    let mut last = [0.0; 2];
    let mut active = [true; 2];
    let mut anchors = [w0.at, w1.at];
    let mut values = [w0.t, w1.t];
    for _ in 0..8 {
        if active[0] && active[1] {
            let xv = F2(x);
            let uv = xv / tv;
            let dv = uv - F2(anchors);
            let n0 = dv.0[0].abs() < 0.01;
            let n1 = dv.0[1].abs() < 0.01;
            let next = if n0 && n1 {
                PairWarm::anchored_pair(F2(values), dv)
            } else if !n0 && !n1 && !cfg!(feature = "count") {
                let fresh = crate::fast::tanh_lanes(uv.0);
                anchors = uv.0;
                values = fresh;
                F2(fresh)
            } else {
                let v0 = if n0 {
                    PairWarm::anchored(values[0], dv.0[0])
                } else {
                    let v = if !cfg!(feature = "count") {
                        crate::fast::tanh(uv.0[0])
                    } else {
                        crate::ulp::tanh_in_tick(uv.0[0])
                    };
                    anchors[0] = uv.0[0];
                    values[0] = v;
                    v
                };
                let v1 = if n1 {
                    PairWarm::anchored(values[1], dv.0[1])
                } else {
                    let v = if !cfg!(feature = "count") {
                        crate::fast::tanh(uv.0[1])
                    } else {
                        crate::ulp::tanh_in_tick(uv.0[1])
                    };
                    anchors[1] = uv.0[1];
                    values[1] = v;
                    v
                };
                F2([v0, v1])
            };
            let dx = (xv + bv * next - av) / (one + bv * (one - next * next) / tv);
            let nx = xv - dx;
            t = next.0;
            last = dx.0;
            x = nx.0;
            if last[0].abs() <= limit[0] {
                active[0] = false;
            }
            if last[1].abs() <= limit[1] {
                active[1] = false;
            }
            if !active[0] && !active[1] {
                break;
            }
        } else {
            let i = usize::from(active[1]);
            let ui = x[i] / two_vt[i];
            let di = ui - anchors[i];
            let next = if di.abs() < 0.01 {
                PairWarm::anchored(values[i], di)
            } else {
                let v = if !cfg!(feature = "count") {
                    crate::fast::tanh(ui)
                } else {
                    crate::ulp::tanh_in_tick(ui)
                };
                anchors[i] = ui;
                values[i] = v;
                v
            };
            let dx = (x[i] + b[i] * next - a[i]) / (1.0 + b[i] * (1.0 - next * next) / two_vt[i]);
            t[i] = next;
            last[i] = dx;
            x[i] -= dx;
            if dx.abs() <= limit[i] {
                break;
            }
        }
    }
    if last[0].abs() > limit[0] {
        crate::unconverged::note(crate::unconverged::Solver::DegeneratedPair);
    }
    if last[1].abs() > limit[1] {
        crate::unconverged::note(crate::unconverged::Solver::DegeneratedPair);
    }
    w0.at = anchors[0];
    w0.t = values[0];
    w0.z = x[0];
    w1.at = anchors[1];
    w1.t = values[1];
    w1.z = x[1];
    if last[0].abs() <= 1e-12 * scale[0] && last[1].abs() <= 1e-12 * scale[1] {
        let tv_t = F2(t);
        let lv = F2(last);
        let t_out = tv_t - (one - tv_t * tv_t) * lv / tv;
        let s = (one - t_out * t_out) / tv;
        let sl = s / (one + bv * s);
        return (t_out.0, sl.0);
    }
    let t0 = if last[0].abs() <= 1e-12 * scale[0] {
        t[0] - (1.0 - t[0] * t[0]) * last[0] / two_vt[0]
    } else {
        w0.tanh_with(x[0] / two_vt[0], true)
    };
    let t1 = if last[1].abs() <= 1e-12 * scale[1] {
        t[1] - (1.0 - t[1] * t[1]) * last[1] / two_vt[1]
    } else {
        w1.tanh_with(x[1] / two_vt[1], true)
    };
    let t_out = F2([t0, t1]);
    let s = (one - t_out * t_out) / tv;
    let sl = s / (one + bv * s);
    (t_out.0, sl.0)
}

#[cfg(test)]
mod ladder_tests {
    use super::{PairWarm, degenerated_ladder, degenerated_warm};

    #[test]
    fn the_ladder_lanes_match_scalar_solutions_and_warm_starts() {
        let _fast = crate::ulp::FastScope::new(true);
        let mut paired = [PairWarm::COLD; 5];
        let mut scalar = [PairWarm::COLD; 4];
        for i in 0..512 {
            let phase = f64::from(i) * 0.037;
            let a = [
                0.0,
                0.011 * libm::sin(phase),
                if i % 13 < 4 { -0.175 } else { 0.085 },
                0.036 * libm::cos(phase * 2.6),
            ];
            let b = [0.0, 0.005, 0.017, 0.04];
            let two_vt = [0.052, 0.052, 0.053, if i < 180 { 0.051 } else { 0.057 }];
            let (values, slopes) = degenerated_ladder(a, b, two_vt, &mut paired);
            for lane in 0..4 {
                let (value, slope) =
                    degenerated_warm(a[lane], b[lane], two_vt[lane], &mut scalar[lane]);
                assert_eq!(values[lane].to_bits(), value.to_bits(), "value {i}:{lane}");
                assert_eq!(slopes[lane].to_bits(), slope.to_bits(), "slope {i}:{lane}");
                assert_eq!(paired[lane + 1], scalar[lane], "warm start {i}:{lane}");
            }
        }
    }

    #[test]
    fn exact_sqrt_matches_libm_bits() {
        let edges = [
            0.0,
            -0.0,
            f64::from_bits(1),
            f64::MIN_POSITIVE,
            1e-30,
            0.5,
            1.0,
            2.0,
            1e30,
            f64::MAX,
            f64::INFINITY,
            -1.0,
            f64::NEG_INFINITY,
            f64::NAN,
        ];
        for x in edges {
            let a = super::exact_sqrt(x);
            let b = libm::sqrt(x);
            if a.is_nan() && b.is_nan() {
                continue;
            }
            assert_eq!(a.to_bits(), b.to_bits(), "x={x:e}");
        }
        for i in 1..10_000u64 {
            let x = (i as f64) * 0.123456789;
            assert_eq!(super::exact_sqrt(x).to_bits(), libm::sqrt(x).to_bits());
        }
    }

    #[test]
    fn degenerated_warm_pair_matches_scalar_bits() {
        for fast in [false, true] {
            let _fast = crate::ulp::FastScope::new(fast);
            let mut p0 = PairWarm::COLD;
            let mut p1 = PairWarm::COLD;
            let mut s0 = PairWarm::COLD;
            let mut s1 = PairWarm::COLD;
            for i in 0..512 {
                let phase = f64::from(i) * 0.041;
                let a = [
                    if i % 19 == 0 {
                        -0.0
                    } else {
                        0.09 * libm::sin(phase)
                    },
                    if i % 11 < 3 {
                        -0.21
                    } else {
                        0.04 * libm::cos(phase * 1.9)
                    },
                ];
                let b = [0.008, 0.032];
                let tv = [0.051, if i < 200 { 0.052 } else { 0.058 }];
                let (pv, ps) = super::degenerated_warm_pair(a, b, tv, &mut p0, &mut p1);
                let (sv0, ss0) = degenerated_warm(a[0], b[0], tv[0], &mut s0);
                let (sv1, ss1) = degenerated_warm(a[1], b[1], tv[1], &mut s1);
                assert_eq!(pv[0].to_bits(), sv0.to_bits(), "fast={fast} v0 {i}");
                assert_eq!(pv[1].to_bits(), sv1.to_bits(), "fast={fast} v1 {i}");
                assert_eq!(ps[0].to_bits(), ss0.to_bits(), "fast={fast} s0 {i}");
                assert_eq!(ps[1].to_bits(), ss1.to_bits(), "fast={fast} s1 {i}");
                assert_eq!(p0, s0, "fast={fast} w0 {i}");
                assert_eq!(p1, s1, "fast={fast} w1 {i}");
            }
        }
    }
}

/// The diode parameters the real-time models use (DC).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Diode {
    pub is: f64,
    pub n: f64,
    pub rs: f64,
    /// Temperature laws: energy gap (eV) and saturation current exponent; `is` is at 25 C.
    pub eg: f64,
    pub xti: f64,
}

impl Diode {
    /// The junction's current law at a temperature: (I, dI/dV) at the junction voltage.
    pub fn law(&self, celsius: f64) -> impl Fn(f64) -> (f64, f64) + '_ {
        let d = self.at(celsius);
        move |v: f64| d.current(v)
    }

    /// The law's constants at a temperature ([`Diode::law`]'s, to keep).
    pub fn at(&self, celsius: f64) -> DiodeAt {
        let t = celsius + 273.15;
        let tn = 298.15;
        let nvt = self.n * K_OVER_Q * t;
        let is = self.is
            * crate::ulp::pow(t / tn, self.xti / self.n)
            * crate::ulp::exp((t / tn - 1.0) * self.eg / nvt);
        DiodeAt { is, nvt }
    }
}

/// A diode's law at a temperature ([`Diode::at`]).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DiodeAt {
    is: f64,
    nvt: f64,
}

impl DiodeAt {
    /// (I, dI/dV) at the junction voltage.
    #[inline(always)]
    pub fn current(&self, v: f64) -> (f64, f64) {
        let e = crate::ulp::exp((v / self.nvt).min(80.0));
        (self.is * (e - 1.0), self.is * e / self.nvt)
    }
}

/// A junction in series with a resistance `r` across a total voltage `v`: the junction's
/// voltage and the current, for an increasing current law `law` (current and slope at a
/// junction voltage). Safeguarded Newton on the junction voltage.
pub fn series_junction(v: f64, r: f64, law: impl Fn(f64) -> (f64, f64)) -> (f64, f64) {
    series_junction_from(v, r, law, if v > 0.0 { v.min(0.7) } else { v })
}

/// [`series_junction`] from a guess of the junction's voltage (the last sample's, say).
/// Newton's method safeguarded by bisection (it bisects whenever Newton would leave the
/// bracket or is not halving the residual: the exponential law makes plain Newton creep
/// from a guess far on the forward side). A residual of exactly zero is the root, and a
/// Newton point on the bracket's end is inside it: the root sits within rounding of an end
/// whenever the junction carries next to nothing, and rejecting the point there sent the
/// solve bisecting away from the root it had found (performance: tens of iterations
/// to one or two, the root now exact where it was within 1e-13 V).
pub fn series_junction_from(
    v: f64,
    r: f64,
    law: impl Fn(f64) -> (f64, f64),
    guess: f64,
) -> (f64, f64) {
    let (vj, i, _) = series_junction_from_d(v, r, law, guess);
    (vj, i)
}

/// [`series_junction_from`] returning `(vj, i, di)` from the final junction evaluation
/// so callers needing the junction conductance avoid re-evaluating `law(vj)`.
#[inline]
pub(crate) fn series_junction_from_d(
    v: f64,
    r: f64,
    law: impl Fn(f64) -> (f64, f64),
    guess: f64,
) -> (f64, f64, f64) {
    if r <= 0.0 {
        let (i, di) = law(v);
        return (v, i, di);
    }
    // The root of g(vj) = vj + r I(vj) - v lies between min(v, 0) and max(v, 0).
    let (mut lo, mut hi) = if v >= 0.0 { (0.0, v) } else { (v, 0.0) };
    let mut vj = guess.clamp(lo, hi);
    let mut dx_old = hi - lo;
    for _ in 0..200 {
        let (i, di) = law(vj);
        let gv = vj + r * i - v;
        if gv == 0.0 {
            return (vj, i, di);
        }
        let dg = 1.0 + r * di;
        if gv > 0.0 {
            hi = vj;
        } else {
            lo = vj;
        }
        let newton = vj - gv / dg;
        let dx = if newton < lo || newton > hi || (2.0 * gv).abs() > (dx_old * dg).abs() {
            let mid = 0.5 * (lo + hi);
            let d = vj - mid;
            vj = mid;
            d
        } else {
            let d = vj - newton;
            vj = newton;
            d
        };
        dx_old = dx;
        if dx.abs() < 1e-13 || hi - lo < 1e-13 {
            let (i, di) = law(vj);
            return (vj, i, di);
        }
    }
    crate::unconverged::note(crate::unconverged::Solver::SeriesJunction);
    let (i, di) = law(vj);
    (vj, i, di)
}

/// A junction's depletion capacitance at a forward voltage `v` (SPICE's law, linear above
/// FC VJ with FC = 0.5).
pub fn junction_capacitance(cj: f64, vj: f64, m: f64, v: f64) -> f64 {
    JunctionCapacitance::new(cj, vj, m).at(v)
}

/// [`junction_capacitance`] for one junction, its constant factor taken once
/// (performance: the same values).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct JunctionCapacitance {
    cj: f64,
    vj: f64,
    m: f64,
    /// (1 - FC)^-(1 + M), the linear part's factor.
    lin: f64,
}

impl JunctionCapacitance {
    const FC: f64 = 0.5;

    pub fn new(cj: f64, vj: f64, m: f64) -> JunctionCapacitance {
        JunctionCapacitance {
            cj,
            vj,
            m,
            lin: crate::ulp::pow(1.0 - Self::FC, -(1.0 + m)),
        }
    }

    pub fn at(&self, v: f64) -> f64 {
        let (cj, vj, m) = (self.cj, self.vj, self.m);
        if v < Self::FC * vj {
            cj * crate::ulp::pow(1.0 - v / vj, -m)
        } else {
            cj * self.lin * (1.0 - Self::FC * (1.0 + m) + m * v / vj)
        }
    }
}

/// A transistor's temperature-scaled parameters, as ngspice's BJT model computes them
/// (bjttemp.c: IS scales by exp((T/Tnom - 1) EG/Vt) (T/Tnom)^XTI, BF by (T/Tnom)^XTB,
/// ISE by the IS factor to the power 1/NE, divided by BF's factor).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct BjtAt {
    pub vt: f64,
    pub is: f64,
    pub bf: f64,
    pub ise: f64,
    pub ne: f64,
    /// Not temperature-scaled (ngspice does not scale it).
    pub ikf: f64,
    /// Scaled like BF.
    pub br: f64,
}

impl Bjt {
    /// The parameters at a temperature in C.
    pub fn at(&self, celsius: f64) -> BjtAt {
        let t = celsius + 273.15;
        let tn = self.tnom + 273.15;
        let vt = K_OVER_Q * t;
        // At the model's nominal temperature its log ratios are zero and all the
        // exponential factors are one. Keep the general law for invalid model fields.
        if !cfg!(any(feature = "twins", feature = "count"))
            && celsius == self.tnom
            && t.is_normal()
            && self.eg.is_finite()
            && self.xti.is_finite()
            && self.xtb.is_finite()
            && self.ne != 0.0
            && !self.ne.is_nan()
        {
            return BjtAt {
                vt,
                is: self.is,
                bf: self.bf,
                ise: self.ise,
                ne: self.ne,
                ikf: self.ikf,
                br: self.br,
            };
        }
        let ratlog = crate::ulp::log(t / tn);
        let factlog = (t / tn - 1.0) * self.eg / vt + self.xti * ratlog;
        let bfactor = crate::ulp::exp(ratlog * self.xtb);
        BjtAt {
            vt,
            is: self.is * crate::ulp::exp(factlog),
            bf: self.bf * bfactor,
            ise: self.ise * crate::ulp::exp(factlog / self.ne) / bfactor,
            ne: self.ne,
            ikf: self.ikf,
            br: self.br * bfactor,
        }
    }
}

impl BjtAt {
    /// The base-emitter junction's current law in the forward active region (the base
    /// current at a base-emitter voltage, Vbc far negative): for [`series_junction`].
    pub fn base_law(&self) -> impl Fn(f64) -> (f64, f64) + '_ {
        let is_bf = self.is / self.bf;
        let ne_vt = self.ne * self.vt;
        move |v: f64| {
            let [e, e2] = crate::ulp::exp_lanes([(v / self.vt).min(80.0), (v / ne_vt).min(80.0)]);
            (
                is_bf * (e - 1.0) + self.ise * (e2 - 1.0),
                is_bf * e / self.vt + self.ise * e2 / ne_vt,
            )
        }
    }

    /// The forward transport current I_f = IS e^(Vbe/Vt) for a collector current and the
    /// base-charge factor qb (Gummel-Poon, VAR infinite): Ic = I_f / qb with
    /// qb = q1 (1 + sqrt(1 + 4 q2)) / 2, q1 = 1 / (1 - Vbc/VAF), q2 = I_f / IKF. With
    /// I_f = Ic qb that is (2 qb / q1 - 1)^2 = 1 + 4 Ic qb / IKF, whose root is
    /// qb = q1 (1 + q1 Ic / IKF): solved in closed form (performance: six fixed-point
    /// passes gave the same to rounding at the ladder's currents, within 1e-12 at 1 mA).
    #[inline(always)]
    fn transport_q1(&self, ic: f64, q1: f64) -> (f64, f64) {
        let ic = ic.max(1e-30);
        let qb = q1 * (1.0 + q1 * ic / self.ikf);
        (ic * qb, qb)
    }

    fn transport(&self, ic: f64, vbc: f64, vaf: f64) -> (f64, f64) {
        self.transport_q1(ic, 1.0 / (1.0 - vbc / vaf))
    }

    /// Base current for a collector current in the forward active region, with the
    /// base-collector voltage for the Early effect:
    /// Ib = I_f / BF + ISE e^(Vbe/(NE Vt)).
    pub fn base_current(&self, ic: f64, vbc: f64, vaf: f64) -> f64 {
        self.base_current_q1(ic, 1.0 / (1.0 - vbc / vaf))
    }

    #[inline(always)]
    pub(crate) fn base_current_q1(&self, ic: f64, q1: f64) -> f64 {
        let (i_f, _) = self.transport_q1(ic, q1);
        i_f / self.bf + self.leakage(i_f)
    }

    /// Base current, its slope against Ic, and the high-injection gm factor from one
    /// transport, leakage, and square-root evaluation at a precomputed Early factor `q1`.
    #[inline(always)]
    pub(crate) fn bias_metrics_q1(&self, ic: f64, q1: f64) -> (f64, f64, f64) {
        let (i_f, qb) = self.transport_q1(ic, q1);
        let ib_ise = self.leakage(i_f);
        let ib0 = i_f / self.bf + ib_ise;
        let dqb = q1 / (self.ikf * exact_sqrt(1.0 + 4.0 * i_f / self.ikf));
        let t_slope = qb / (1.0 - ic.max(1e-30) * dqb);
        let slope = (1.0 / self.bf + ib_ise / (self.ne * i_f)) * t_slope;
        let gm = 1.0 - i_f * dqb / qb;
        (ib0, slope, gm)
    }

    #[inline]
    fn leakage(&self, i_f: f64) -> f64 {
        let x = i_f / self.is;
        if self.ne == 1.5
            && self.vt.is_normal()
            && x > 0.0
            && x.is_normal()
            && crate::ulp::fast_enabled()
        {
            return self.ise * crate::fast::two_thirds(x);
        }
        let vbe = self.vt * crate::ulp::log(x);
        self.ise * crate::ulp::exp(vbe / (self.ne * self.vt))
    }

    /// The base current's slope against the collector current (one over the small-signal
    /// beta) at a collector current, from the same laws.
    pub fn base_slope(&self, ic: f64, vbc: f64, vaf: f64) -> f64 {
        let (i_f, qb) = self.transport(ic, vbc, vaf);
        let ib_ise = self.leakage(i_f);
        (1.0 / self.bf + ib_ise / (self.ne * i_f)) * self.transport_slope(ic, i_f, qb, vbc, vaf)
    }

    /// dI_f / dIc.
    fn transport_slope(&self, ic: f64, i_f: f64, qb: f64, vbc: f64, vaf: f64) -> f64 {
        let q1 = 1.0 / (1.0 - vbc / vaf);
        let dqb = q1 / (self.ikf * exact_sqrt(1.0 + 4.0 * i_f / self.ikf));
        qb / (1.0 - ic.max(1e-30) * dqb)
    }

    /// The internal base-emitter voltage for a collector current in the forward active
    /// region.
    pub fn junction_voltage(&self, ic: f64, vbc: f64, vaf: f64) -> f64 {
        let (i_f, _) = self.transport(ic, vbc, vaf);
        self.vt * crate::ulp::log1p(i_f / self.is)
    }

    /// The transconductance's factor against the ideal Ic / Vt at a collector current:
    /// high injection lowers it by 1 - I_f qb' / qb.
    pub fn gm_factor(&self, ic: f64, vbc: f64, vaf: f64) -> f64 {
        let (i_f, qb) = self.transport(ic, vbc, vaf);
        let q1 = 1.0 / (1.0 - vbc / vaf);
        let dqb = q1 / (self.ikf * exact_sqrt(1.0 + 4.0 * i_f / self.ikf));
        1.0 - i_f * dqb / qb
    }

    /// Collector and base currents at the internal junction voltages (NPN polarity: for
    /// a PNP pass emitter-base and collector-base voltages), in every region: Gummel-Poon
    /// with NF = NR = 1, ISC = 0, VAR and IKR infinite, as ngspice's BJT model computes
    /// them (bjtload.c).
    pub fn currents(&self, vbe: f64, vbc: f64, vaf: f64) -> (f64, f64) {
        let xf = vbe / self.vt;
        let xr = vbc / self.vt;
        let xe = vbe / (self.ne * self.vt);
        let (em1f, em1r, em1e) = if !cfg!(feature = "count") && crate::ulp::fast_enabled() {
            if xr <= -38.0 && xf > -38.0 && xf.abs() >= 0.5 && xe > -38.0 && xe.abs() >= 0.5 {
                let [ef, ee] = crate::fast::exp_lanes([xf, xe]);
                (ef - 1.0, -1.0, ee - 1.0)
            } else if xf > -38.0
                && xf.abs() >= 0.5
                && xr > -38.0
                && xr.abs() >= 0.5
                && xe > -38.0
                && xe.abs() >= 0.5
            {
                let [ef, er, ee] = crate::fast::exp_lanes([xf, xr, xe]);
                (ef - 1.0, er - 1.0, ee - 1.0)
            } else {
                (
                    crate::fast::expm1(xf),
                    crate::fast::expm1(xr),
                    crate::fast::expm1(xe),
                )
            }
        } else {
            (
                crate::ulp::expm1(xf),
                crate::ulp::expm1(xr),
                crate::ulp::expm1(xe),
            )
        };
        let i_f = self.is * em1f;
        let i_r = self.is * em1r;
        let q1 = 1.0 / (1.0 - vbc / vaf);
        let q2 = i_f / self.ikf;
        let qb = 0.5 * q1 * (1.0 + exact_sqrt((1.0 + 4.0 * q2).max(0.0)));
        let ib = i_f / self.bf + self.ise * em1e + i_r / self.br;
        let ic = (i_f - i_r) / qb - i_r / self.br;
        (ic, ib)
    }

    /// [`BjtAt::currents`] with their slopes against the two junction voltages (for
    /// Newton's method on a circuit); the exponentials are capped at e^80.
    pub fn currents_d(&self, vbe: f64, vbc: f64, vaf: f64) -> Currents {
        // `exp(x)` and `expm1(x)` from one exponential where they agree to an ulp (away
        // from 0, where `exp(x) - 1` loses nothing), both evaluated only near 0
        // (performance).
        let exp_expm1 = |x: f64, e: f64| {
            if x.abs() < 0.5 {
                (e, crate::ulp::expm1(x))
            } else {
                (e, e - 1.0)
            }
        };
        let xfr = F2([vbe, vbc]) / F2::splat(self.vt);
        let (xf, xr) = (xfr.0[0].min(80.0), xfr.0[1].min(80.0));
        let ne_vt = self.ne * self.vt;
        let xe = (vbe / ne_vt).min(80.0);
        let [ef, er, ee] = crate::ulp::exp_lanes([xf, xr, xe]);
        let (ef, em1f) = exp_expm1(xf, ef);
        let (er, em1r) = exp_expm1(xr, er);
        let (ee, em1e) = exp_expm1(xe, ee);
        let i_fr = F2::splat(self.is) * F2([em1f, em1r]);
        let di_fr = F2::splat(self.is) * F2([ef, er]) / F2::splat(self.vt);
        let (i_f, i_r) = (i_fr.0[0], i_fr.0[1]);
        let (di_f, di_r) = (di_fr.0[0], di_fr.0[1]);
        let q1 = 1.0 / (1.0 - vbc / vaf);
        let dq1 = q1 * q1 / vaf;
        let sq = exact_sqrt((1.0 + 4.0 * i_f / self.ikf).max(0.0));
        let qb = 0.5 * q1 * (1.0 + sq);
        let dqb_f = if sq > 0.0 {
            q1 * di_f / (self.ikf * sq)
        } else {
            0.0
        };
        let dqb_r = 0.5 * (1.0 + sq) * dq1;
        let bf_q = F2([i_f, di_f]) / F2::splat(self.bf);
        let br_q = F2([i_r, di_r]) / F2::splat(self.br);
        let ib = bf_q.0[0] + self.ise * em1e + br_q.0[0];
        let dib = [bf_q.0[1] + self.ise * ee / ne_vt, br_q.0[1]];
        let net = i_f - i_r;
        let di_qb = F2([di_f, di_r]) / F2::splat(qb);
        let net_dqb = F2::splat(net) * F2([dqb_f, dqb_r]) / F2::splat(qb * qb);
        let ic = net / qb - br_q.0[0];
        let dic = [
            di_qb.0[0] - net_dqb.0[0],
            -di_qb.0[1] - net_dqb.0[1] - br_q.0[1],
        ];
        Currents {
            ic,
            ib,
            dic,
            dib,
            ef,
        }
    }
}

/// A transistor's collector and base currents and their slopes against the base-emitter
/// and base-collector voltages ([`BjtAt::currents_d`]).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Currents {
    pub ic: f64,
    pub ib: f64,
    pub dic: [f64; 2],
    pub dib: [f64; 2],
    /// The forward exponential, `exp(vbe / vt)` (held at e^80).
    pub ef: f64,
}

/// Terminal voltages as a function of a transistor's currents, for [`solve_junctions`]:
/// given the collector and base currents (in their normal directions: into an NPN's
/// terminals, out of a PNP's), the base, emitter and collector node voltages.
pub trait Terminals {
    fn at(&self, ic: f64, ib: f64) -> (f64, f64, f64);
}

impl<F: Fn(f64, f64) -> (f64, f64, f64)> Terminals for F {
    fn at(&self, ic: f64, ib: f64) -> (f64, f64, f64) {
        self(ic, ib)
    }
}

/// A transistor's operating point where its terminals depend on its currents: Newton's
/// method on its two internal junction voltages (base-emitter, base-collector; for a PNP
/// emitter-base and collector-base), with SPICE-like step limits, from `x`. `pnp` flips
/// the polarities. Returns the junction voltages and (ic, ib).
pub fn solve_junctions(
    m: &BjtAt,
    q: &Bjt,
    pnp: bool,
    x: [f64; 2],
    terminals: impl Terminals,
) -> ([f64; 2], f64, f64) {
    solve_junctions_limited(m, q, pnp, x, terminals, 60)
}

/// A tail transistor and the balanced pair whose emitters it feeds (the VCA's Q18, Q21 and
/// Q1 and their pairs), for [`solve_tail_pair`].
#[derive(Debug, Clone, Copy)]
pub struct TailPair<'a> {
    pub tail: (&'a BjtAt, &'a Bjt),
    pub pair: (&'a BjtAt, &'a Bjt),
    /// PNPs (the output pair and Q1): the polarities flipped.
    pub pnp: bool,
    /// The tail's base node: `vb0` behind `rb` (its base current through it), and its
    /// emitter node: `ve0` and `re` (its emitter current through it), in the tail's own
    /// polarity (an NPN's base falls with its base current, its emitter rises with its
    /// emitter current).
    pub vb0: f64,
    pub rb: f64,
    pub ve0: f64,
    pub re: f64,
    /// The pair's bases' mean voltage, and its base-collector voltage (the Early effect).
    pub mid: f64,
    pub pair_vbc: f64,
    /// Resistance in each pair emitter besides RE (the output pair's R8), and from the
    /// tail's collector to the pair's emitters (R35, R33; none for Q1).
    pub r_emitter: f64,
    pub r_collector: f64,
}

/// Solves a tail transistor and the balanced pair it feeds together: the tail's two
/// junction voltages and the pair's base-emitter junction (each side's, the pair balanced)
/// by Newton's method from `x`, Kirchhoff's current law at the pair's emitters closing the
/// system, with the Jacobian from the devices' slopes. Every current is a forward function
/// of a junction voltage (Gummel-Poon in every region), so a tail that overdrives its pair,
/// cutting it off, settles as well as one that feeds it: solved apart, the pair's drop at
/// the tail's current turns steep there and the iterates circled. The step is shortened as
/// a whole to SPICE-like limits (2 Vt forward, 0.2 V back) and halved while it does not
/// lower the residual. Returns the junction voltages, the tail's (ic, ib) and the pair's
/// emitter node voltage.
pub fn solve_tail_pair(
    tp: &TailPair<'_>,
    mut x: [f64; 3],
    iterations: usize,
) -> ([f64; 3], f64, f64, f64) {
    let (mt, qt) = tp.tail;
    let (mp, qp) = tp.pair;
    let p = if tp.pnp { -1.0 } else { 1.0 };
    // The current law's residual in volts (a milliamp is a volt).
    const RS: f64 = 1e3;
    // Series resistances: the base's, the emitter's and from the collector to the pair.
    let rb = tp.rb + qt.rb;
    let re = tp.re + qt.re;
    let rc = tp.r_collector + qt.rc;
    let rep = qp.re + tp.r_emitter;
    // Pair base-collector voltage is constant across iterations of this solve.
    let xr_p = (tp.pair_vbc / mp.vt).min(80.0);
    let er_p = crate::ulp::exp(xr_p);
    let em1r_p = if xr_p.abs() < 0.5 {
        crate::ulp::expm1(xr_p)
    } else {
        er_p - 1.0
    };
    let i_r_p = mp.is * em1r_p;
    let q1_p = 1.0 / (1.0 - tp.pair_vbc / qp.vaf);
    let ir_br_p = i_r_p / mp.br;
    let ne_vt_t = mt.ne * mt.vt;
    let ne_vt_p = mp.ne * mp.vt;
    let p_vb_ve = p * (tp.vb0 - tp.ve0);
    // The residuals, their Jacobian, the tail's currents and the pair's emitter node.
    let eval = |x: [f64; 3]| {
        let exp_expm1 = |arg: f64, e: f64| {
            if arg.abs() < 0.5 {
                (e, crate::ulp::expm1(arg))
            } else {
                (e, e - 1.0)
            }
        };
        let xfr_t = F2([x[0], x[1]]) / F2::splat(mt.vt);
        let xf_t = xfr_t.0[0].min(80.0);
        let xr_t = xfr_t.0[1].min(80.0);
        let xe_t = (x[0] / ne_vt_t).min(80.0);
        let xf_p = (x[2] / mp.vt).min(80.0);
        let xe_p = (x[2] / ne_vt_p).min(80.0);
        let [ef_t, er_t, ee_t, ef_p, ee_p] = crate::ulp::exp_lanes([xf_t, xr_t, xe_t, xf_p, xe_p]);
        // Tail and pair transistor currents and derivatives.
        let (ef_t, em1f_t) = exp_expm1(xf_t, ef_t);
        let (er_t, em1r_t) = exp_expm1(xr_t, er_t);
        let (ee_t, em1e_t) = exp_expm1(xe_t, ee_t);
        let (ef_p, em1f_p) = exp_expm1(xf_p, ef_p);
        let (ee_p, em1e_p) = exp_expm1(xe_p, ee_p);
        let i_f_t = mt.is * em1f_t;
        let i_r_t = mt.is * em1r_t;
        let i_f_p = mp.is * em1f_p;
        let di_fr_t = F2::splat(mt.is) * F2([ef_t, er_t]) / F2::splat(mt.vt);
        let (di_f_t, di_r_t) = (di_fr_t.0[0], di_fr_t.0[1]);
        let di_f_p = mp.is * ef_p / mp.vt;
        let q1_t = 1.0 / (1.0 - x[1] / qt.vaf);
        let dq1_t = q1_t * q1_t / qt.vaf;
        let sq = F2([
            (1.0 + 4.0 * i_f_t / mt.ikf).max(0.0),
            (1.0 + 4.0 * i_f_p / mp.ikf).max(0.0),
        ])
        .sqrt_nonneg();
        let (sq_t, sq_p) = (sq.0[0], sq.0[1]);
        let qb_tp = F2::splat(0.5) * F2([q1_t, q1_p]) * (F2::splat(1.0) + sq);
        let (qb_t, qb_p) = (qb_tp.0[0], qb_tp.0[1]);
        let dqb_f_t = if sq_t > 0.0 {
            q1_t * di_f_t / (mt.ikf * sq_t)
        } else {
            0.0
        };
        let dqb_r_t = 0.5 * (1.0 + sq_t) * dq1_t;
        let bf_t = F2([i_f_t, di_f_t]) / F2::splat(mt.bf);
        let br_t = F2([i_r_t, di_r_t]) / F2::splat(mt.br);
        let t_ib = bf_t.0[0] + mt.ise * em1e_t + br_t.0[0];
        let t_dib = [bf_t.0[1] + mt.ise * ee_t / ne_vt_t, br_t.0[1]];
        let net_t = i_f_t - i_r_t;
        let di_qb_t = F2([di_f_t, di_r_t]) / F2::splat(qb_t);
        let net_dqb_t = F2::splat(net_t) * F2([dqb_f_t, dqb_r_t]) / F2::splat(qb_t * qb_t);
        let t_ic = net_t / qb_t - br_t.0[0];
        let t_dic = [
            di_qb_t.0[0] - net_dqb_t.0[0],
            -di_qb_t.0[1] - net_dqb_t.0[1] - br_t.0[1],
        ];
        let dqb_f_p = if sq_p > 0.0 {
            q1_p * di_f_p / (mp.ikf * sq_p)
        } else {
            0.0
        };
        let bf_p = F2([i_f_p, di_f_p]) / F2::splat(mp.bf);
        let q_ib = bf_p.0[0] + mp.ise * em1e_p + ir_br_p;
        let q_dib0 = bf_p.0[1] + mp.ise * ee_p / ne_vt_p;
        let net_p = i_f_p - i_r_p;
        let q_ic = net_p / qb_p - ir_br_p;
        let q_dic0 = di_f_p / qb_p - net_p * dqb_f_p / (qb_p * qb_p);

        let ieh = q_ic + q_ib;
        let dieh = q_dic0 + q_dib0;
        let e = tp.mid - p * (x[2] + qp.rb * q_ib + rep * ieh);
        let r = [
            p_vb_ve - rb * t_ib - re * (t_ic + t_ib) - x[0],
            p * (tp.vb0 - e) - rb * t_ib + rc * t_ic - x[1],
            (2.0 * ieh - t_ic) * RS,
        ];
        // Each residual's slopes against the tail's two junctions, then the pair's.
        let col = |k: usize| {
            [
                -rb * t_dib[k] - re * (t_dic[k] + t_dib[k]),
                -rb * t_dib[k] + rc * t_dic[k],
                -t_dic[k] * RS,
            ]
        };
        let (c0, c1) = (col(0), col(1));
        let j = [
            [c0[0] - 1.0, c1[0], 0.0],
            [c0[1], c1[1] - 1.0, 1.0 + qp.rb * q_dib0 + rep * dieh],
            [c0[2], c1[2], 2.0 * dieh * RS],
        ];
        (r, j, t_ic, t_ib, e)
    };
    let norm = |r: &[f64; 3]| r[0].abs().max(r[1].abs()).max(r[2].abs());
    let vts = [mt.vt, mt.vt, mp.vt];
    let mut cur = eval(x);
    for _ in 0..iterations {
        let Some(dx) = solve_tail_step(cur.1, cur.0) else {
            break;
        };
        let want = [-dx[0], -dx[1], -dx[2]];
        let mut f: f64 = 1.0;
        for (w, vt) in want.iter().zip(vts) {
            if *w > 2.0 * vt {
                f = f.min(2.0 * vt / w);
            } else if *w < -0.2 {
                f = f.min(-0.2 / w);
            }
        }
        // Halved while the residual does not fall (at most eight times).
        let n0 = norm(&cur.0);
        let mut step = [want[0] * f, want[1] * f, want[2] * f];
        let mut next = eval([x[0] + step[0], x[1] + step[1], x[2] + step[2]]);
        for _ in 0..8 {
            if norm(&next.0) <= n0 || n0 < 1e-9 {
                break;
            }
            step = [0.5 * step[0], 0.5 * step[1], 0.5 * step[2]];
            next = eval([x[0] + step[0], x[1] + step[1], x[2] + step[2]]);
        }
        x = [x[0] + step[0], x[1] + step[1], x[2] + step[2]];
        cur = next;
        if step.iter().all(|s| s.abs() < 1e-12) {
            return (x, cur.2, cur.3, cur.4);
        }
    }
    crate::unconverged::note(crate::unconverged::Solver::Junctions);
    (x, cur.2, cur.3, cur.4)
}

/// The tail Jacobian's first row has no pair-junction term. Reuse its
/// three minors and one reciprocal, retaining pivoting near cancellation.
#[inline]
fn solve_tail_step(matrix: [[f64; 3]; 3], r: [f64; 3]) -> Option<[f64; 3]> {
    if crate::ulp::fast_enabled() {
        let [[a, b, _], [d, e, f], [g, h, i]] = matrix;
        let m0 = e * i - f * h;
        let m1 = d * i - f * g;
        let m2 = d * h - e * g;
        let p0 = a * m0;
        let p1 = b * m1;
        let det = p0 - p1;
        if det.is_normal() && det.abs() > 1e-8 * p0.abs().max(p1.abs()) {
            let ri = r[1] * i - f * r[2];
            let inv = 1.0 / det;
            let x = [
                (r[0] * m0 - b * ri) * inv,
                (a * ri - r[0] * m1) * inv,
                (a * (e * r[2] - r[1] * h) - b * (d * r[2] - r[1] * g) + r[0] * m2) * inv,
            ];
            if x.iter().all(|v| v.is_finite()) {
                return Some(x);
            }
        }
    }
    solve3(matrix, r)
}

/// `a x = b` for a 3 by 3 system (Gaussian elimination with partial pivoting); None if it
/// is singular.
fn solve3(mut a: [[f64; 3]; 3], mut b: [f64; 3]) -> Option<[f64; 3]> {
    for col in 0..3 {
        let piv = (col..3)
            .max_by(|&i, &k| a[i][col].abs().total_cmp(&a[k][col].abs()))
            .unwrap_or(col);
        if a[piv][col] == 0.0 || !a[piv][col].is_finite() {
            return None;
        }
        a.swap(col, piv);
        b.swap(col, piv);
        let pivot = a[col];
        for r in col + 1..3 {
            let f = a[r][col] / pivot[col];
            for (x, y) in a[r].iter_mut().zip(pivot).skip(col) {
                *x -= f * y;
            }
            b[r] -= f * b[col];
        }
    }
    let mut x = [0.0; 3];
    for col in (0..3).rev() {
        let s = b[col] - (col + 1..3).map(|c| a[col][c] * x[c]).sum::<f64>();
        x[col] = s / a[col][col];
    }
    x.iter().all(|v| v.is_finite()).then_some(x)
}

/// The VCA's NPN tail with linear connections to its three terminals.
#[derive(Debug, Clone, Copy)]
pub(crate) struct LinearTail {
    pub base: f64,
    pub base_r: f64,
    pub emitter_i: f64,
    pub emitter_g: f64,
    pub collector: f64,
    pub collector_r: f64,
}

impl Terminals for LinearTail {
    fn at(&self, ic: f64, ib: f64) -> (f64, f64, f64) {
        (
            self.base - self.base_r * ib,
            (ic + ib + self.emitter_i) / self.emitter_g,
            self.collector - self.collector_r * ic,
        )
    }
}

impl LinearTail {
    /// Track a moving tail with the analytic derivative of its terminal equations.
    /// Keep the finite-difference solver for unsettled or out-of-range inputs.
    pub(crate) fn solve(
        self,
        m: &BjtAt,
        q: &Bjt,
        start: [f64; 2],
        iterations: usize,
    ) -> ([f64; 2], f64, f64) {
        if !crate::ulp::fast_enabled() {
            return solve_junctions_limited(m, q, false, start, self, iterations);
        }
        let rb = self.base_r + q.rb;
        let re = 1.0 / self.emitter_g + q.re;
        let rc = self.collector_r + q.rc;
        let forward = 2.0 * m.vt;
        let mut x = start;
        for _ in 0..iterations {
            if x.iter().any(|&v| !v.is_finite() || v >= 80.0 * m.vt) {
                break;
            }
            let currents = m.currents_d(x[0], x[1], q.vaf);
            let (ic, ib) = (currents.ic, currents.ib);
            let (vb, ve, vc) = self.at(ic, ib);
            let vbi = vb - q.rb * ib;
            let vei = ve + q.re * (ic + ib);
            let vci = vc - q.rc * ic;
            let residual = [vbi - vei - x[0], vbi - vci - x[1]];
            let first = |k: usize| -rb * currents.dib[k] - re * (currents.dic[k] + currents.dib[k]);
            let second = |k: usize| -rb * currents.dib[k] + rc * currents.dic[k];
            let (a, b, c, d) = (first(0) - 1.0, first(1), second(0), second(1) - 1.0);
            let det = a * d - b * c;
            if !det.is_finite() || det == 0.0 {
                break;
            }
            let want = [
                -(residual[0] * d - residual[1] * b) / det,
                -(a * residual[1] - c * residual[0]) / det,
            ];
            let mut factor = 1.0_f64;
            for step in want {
                if step > forward {
                    factor = factor.min(forward / step);
                } else if step < -0.2 {
                    factor = factor.min(-0.2 / step);
                }
            }
            let step = want.map(|d| d * factor);
            x[0] += step[0];
            x[1] += step[1];
            if step.iter().all(|d| d.abs() < 1e-12) {
                let (ic, ib) = m.currents(x[0], x[1], q.vaf);
                return (x, ic, ib);
            }
        }
        solve_junctions_limited(m, q, false, start, self, iterations)
    }
}

/// [`solve_junctions`] with at most `iterations` Newton steps: for tracking a slowly
/// moving operating point from the last one.
pub fn solve_junctions_limited(
    m: &BjtAt,
    q: &Bjt,
    pnp: bool,
    mut x: [f64; 2],
    terminals: impl Terminals,
    iterations: usize,
) -> ([f64; 2], f64, f64) {
    let p = if pnp { -1.0 } else { 1.0 };
    let res = |x: [f64; 2]| {
        let (ic, ib) = m.currents(x[0], x[1], q.vaf);
        let (vb, ve, vc) = terminals.at(ic, ib);
        let vbi = vb - p * q.rb * ib;
        let vei = ve + p * q.re * (ic + ib);
        let vci = vc - p * q.rc * ic;
        ([p * (vbi - vei) - x[0], p * (vbi - vci) - x[1]], ic, ib)
    };
    for _ in 0..iterations {
        let (r, _, _) = res(x);
        let h = 1e-7;
        let (r0, _, _) = res([x[0] + h, x[1]]);
        let (r1, _, _) = res([x[0], x[1] + h]);
        let j = [
            [(r0[0] - r[0]) / h, (r1[0] - r[0]) / h],
            [(r0[1] - r[1]) / h, (r1[1] - r[1]) / h],
        ];
        let det = j[0][0] * j[1][1] - j[0][1] * j[1][0];
        let dx = [
            (r[0] * j[1][1] - r[1] * j[0][1]) / det,
            (j[0][0] * r[1] - j[1][0] * r[0]) / det,
        ];
        // The Newton step, shortened as a whole until neither junction moves more than 2 Vt
        // forward or 0.2 V back (SPICE-like limits). Clamping each junction's move on its
        // own (as before) turned the step's direction and could leave the iterates
        // circling: a transistor saturating hard (the VCA's Q21 overdriven) never settled.
        let want = [-dx[0], -dx[1]];
        let mut f: f64 = 1.0;
        for w in want {
            if w > 2.0 * m.vt {
                f = f.min(2.0 * m.vt / w);
            } else if w < -0.2 {
                f = f.min(-0.2 / w);
            }
        }
        let step = [want[0] * f, want[1] * f];
        x = [x[0] + step[0], x[1] + step[1]];
        if step[0].abs() < 1e-12 && step[1].abs() < 1e-12 {
            let (_, ic, ib) = res(x);
            return (x, ic, ib);
        }
    }
    crate::unconverged::note(crate::unconverged::Solver::Junctions);
    let (_, ic, ib) = res(x);
    (x, ic, ib)
}
