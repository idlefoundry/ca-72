// SPDX-License-Identifier: Apache-2.0
//! Board 3 circuit 15 driven through Q7 cutoff and recovery. The reference
//! includes both input arms, R60, R38/C14, the wheel and the switched loads.
use ca72::modulation::{LineLoads, Modulation};
use ca72_lab::bench::Solver;
use ca72_lab::board3::{ModMixBench, modmix_netlist};
use ca72_spice::{Ngspice, for_test, resample};
use std::f64::consts::TAU;

#[derive(Clone, Copy)]
struct Drive {
    osc: (f64, f64),
    noise: (f64, f64),
    mix: f64,
    wheel: f64,
    loads: LineLoads,
}

impl Drive {
    fn reference(&self, spice: &Ngspice, end: f64, step: f64) -> ca72_spice::Plot {
        let b = ModMixBench {
            mix: self.mix,
            wheel: self.wheel,
            ..Default::default()
        };
        let (a, f) = self.osc;
        let (b_amp, g) = self.noise;
        let mut src = format!("vo osc3 0 sin(0 {a} {f})\nvn noise 0 sin(0 {b_amp} {g})\n");
        // Stamp the loads separately. Do not reuse the model's divider.
        if self.loads.osc_mod {
            src.push_str("vb bus 0 -5\nra mod bus 51.1k\nrb mod bus 51.1k\nrc mod bus 51.1k\nr163 mod p10 33k\n");
        }
        if self.loads.filter_mod {
            src.push_str(&format!(
                "vf filter 0 {}\nr52 mod filter 33k\n",
                self.loads.filter_node
            ));
        }
        let net = modmix_netlist(
            &b,
            &src,
            Solver {
                reltol: 1e-6,
                ..Solver::default()
            },
        ) + ".save v(mod)\n";
        let dir = tempfile::tempdir().expect("fresh work directory");
        spice
            .run(
                &net,
                &[&format!("tran {step:e} {end:e} 0 {step:e}")],
                dir.path(),
            )
            .expect("modulation transient")
            .remove(0)
    }
}

fn esr(x: &[f64], y: &[f64]) -> f64 {
    assert_eq!(x.len(), y.len());
    let signal: f64 = x.iter().map(|v| v * v).sum();
    let error: f64 = x.iter().zip(y).map(|(u, v)| (u - v).powi(2)).sum();
    assert!(signal.is_finite() && signal > 1e-6 && error.is_finite());
    10.0 * (error / signal).log10()
}

#[test]
fn loaded_modulation_follows_the_circuit() {
    let Some(spice) = for_test("loaded_modulation_follows_the_circuit") else {
        return;
    };
    let osc = LineLoads {
        osc_mod: true,
        filter_mod: false,
        filter_node: 0.0,
    };
    let filter = LineLoads {
        osc_mod: false,
        filter_mod: true,
        filter_node: -2.4,
    };
    let both = LineLoads {
        osc_mod: true,
        ..filter
    };
    let single = Drive {
        osc: (4.3, 10.0),
        noise: (0.0, 1.0),
        mix: 0.0,
        wheel: 685.0,
        loads: osc,
    };
    let cases = [
        single,
        Drive {
            osc: (3.0, 55.0),
            wheel: 95.1,
            loads: filter,
            ..single
        },
        Drive {
            osc: (4.3, 220.0),
            wheel: 349.0,
            loads: both,
            ..single
        },
        Drive {
            osc: (3.8, 440.0),
            ..single
        },
        Drive {
            osc: (3.5, 110.0),
            noise: (1.6, 317.0),
            mix: 0.4,
            wheel: 685.0,
            loads: both,
        },
        // Held out: off-grid positions, different loading, two independent
        // inputs, the noise arm alone, and a smaller signal below cutoff.
        Drive {
            osc: (2.83, 17.0),
            mix: 0.183,
            wheel: 217.0,
            loads: LineLoads {
                filter_node: 1.35,
                ..both
            },
            ..single
        },
        Drive {
            osc: (4.16, 127.0),
            noise: (0.68, 431.0),
            mix: 0.313,
            wheel: 509.0,
            loads: filter,
        },
        Drive {
            osc: (3.8, 311.0),
            noise: (2.47, 97.0),
            mix: 0.627,
            wheel: 1200.0,
            loads: osc,
        },
        Drive {
            osc: (4.25, 713.0),
            wheel: 421.0,
            loads: LineLoads {
                filter_node: 0.74,
                ..both
            },
            ..single
        },
        Drive {
            osc: (0.0, 233.0),
            noise: (3.93, 233.0),
            mix: 1.0,
            wheel: 46.3,
            loads: filter,
        },
        Drive {
            osc: (0.86, 193.0),
            wheel: 261.0,
            loads: both,
            ..single
        },
    ];
    let mut failures = Vec::new();
    for (k, case) in cases.into_iter().enumerate() {
        let end = 0.001 + (2.0 / case.osc.1).max(0.02);
        let step = 1e-6;
        let plot = case.reference(&spice, end, step);
        let times = plot.vec("time");
        for rate in [44_100.0, 48_000.0, 96_000.0, 192_000.0] {
            let n = (end * rate) as usize;
            assert!(
                times.len() > 1
                    && times[0] == 0.0
                    && times[times.len() - 1] >= (n - 1) as f64 / rate
            );
            let x = resample(times, plot.vec("v(mod)"), 0.0, rate, n);
            let mut model = Modulation::new().expect("mix");
            let mut wrong = model.clone();
            let mut control = Vec::new();
            let _fast = ca72::ulp::FastScope::new(true);
            let m = model.mix(case.mix);
            let mut old = Vec::new();
            let mut new = Vec::new();
            ca72::unconverged::take();
            for i in 0..n {
                let sine = |(a, f): (f64, f64)| a * (TAU * f * i as f64 / rate).sin();
                let o = sine(case.osc);
                let z = sine(case.noise);
                let amp = m.offset + m.gain_noise * z + m.gain_osc3 * o;
                old.push(Modulation::line(amp, m.r_out, case.wheel, &case.loads));
                control.push(wrong.tick(rate, case.mix, z, o, 0.9 * case.wheel, &case.loads));
                new.push(model.tick(rate, case.mix, z, o, case.wheel, &case.loads));
            }
            let caps = ca72::unconverged::take();
            assert!(caps.is_empty(), "{caps:?}");
            let skip = (rate * 0.001).ceil() as usize;
            let score = |y: &[f64]| esr(&x[skip..], &y[skip..]);
            let (before, after, wrong_wheel) = (score(&old), score(&new), score(&control));
            eprintln!(
                "case {k} {rate:.0} Hz {before:.5} -> {after:.5} dB improvement {:.5} control {wrong_wheel:.5}",
                before - after
            );
            if !before.is_finite()
                || !after.is_finite()
                || after > -55.0
                || before - after < 20.0
                || !wrong_wheel.is_finite()
                || wrong_wheel < -40.0
            {
                failures.push((k, rate, before, after));
            }
        }
    }
    assert!(failures.is_empty(), "{failures:?}");
}

#[test]
fn invalid_sources_and_controls_cannot_poison_the_next_note() {
    let mut model = Modulation::new().expect("mix");
    let mut loads = LineLoads {
        osc_mod: true,
        filter_mod: true,
        filter_node: 0.0,
    };
    let edge = [
        f64::NAN,
        f64::INFINITY,
        f64::NEG_INFINITY,
        f64::MAX,
        -f64::MAX,
        f64::from_bits(1),
        -f64::from_bits(1),
        0.0,
        0.5,
        1.0,
    ];
    ca72::unconverged::take();
    for rate in [44_100.0, 48_000.0, 96_000.0, 192_000.0] {
        for (i, &v) in edge.iter().enumerate() {
            loads.filter_node = v;
            for (j, &w) in edge.iter().enumerate() {
                let z = edge[(i + j) % edge.len()];
                let y = model.tick(rate, v, z, -z, w, &loads);
                assert!(y.is_finite() && !y.is_subnormal() && y.abs() <= 10.0);
            }
        }
        loads.filter_node = 0.0;
        let mut fresh = Modulation::new().expect("fresh bias");
        let target = fresh.tick(rate, 0.1, 0.5, -2.0, 685.0, &loads);
        let mut y = 0.0;
        for _ in 0..1024 {
            y = model.tick(rate, 0.1, 0.5, -2.0, 685.0, &loads);
        }
        assert!((y - target).abs() < 1e-6);
    }
    assert!(ca72::unconverged::take().is_empty());
}
