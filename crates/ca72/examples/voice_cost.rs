// SPDX-License-Identifier: Apache-2.0
//! Release throughput of the DSP alone. One thread, no device or worker pool.
//! Run with `cargo run -p ca72 --release --example voice_cost`. Add
//! `-- --paced` to sleep between callbacks on an ordinary thread.
//!
//! Columns are Hz, tier, voices, frames per call (8192 is continuous),
//! ns per mixed frame, times real time, longest call in ms, calls costing
//! more than their period, and RMS. Timing excludes sleep and voice setup.
//! Cutoff changes once a callback. Six circuit voices use three filter pairs.

use ca72::light::Light;
use ca72::voice::{Jacks, Panel, Quality, Voice, Waveform};
use std::hint::black_box;
use std::time::{Duration, Instant};

const KEYS: [i32; 6] = [40, 47, 52, 56, 59, 64];

fn circuit(v: &mut [Voice], out: &mut [f64]) {
    if let [solo] = v {
        for y in out {
            *y = solo.tick();
        }
    } else {
        out.fill(0.0);
        let j = Jacks::default();
        for pair in v.chunks_exact_mut(2) {
            let [a, b] = pair else { unreachable!() };
            for y in &mut *out {
                let ha = a.before_filter(&j);
                let hb = b.before_filter(&j);
                let (fa, fb) = Voice::filter_pair(a, &ha, b, &hb);
                *y += a.after_filter(&ha, fa) + b.after_filter(&hb, fb);
            }
        }
    }
}

fn measure(
    rate: f64,
    name: &str,
    voices: usize,
    block: usize,
    mut render: impl FnMut(&mut [f64], f64),
) {
    const N: usize = 8192;
    let paced = block < N && std::env::args().any(|arg| arg == "--paced");
    let period = Duration::from_secs_f64(block as f64 / rate);
    let mut audio = [0.0; N];
    ca72::unconverged::take();
    render(&mut audio[..2048], 0.54);
    ca72::prof::take();
    let mut elapsed = Duration::ZERO;
    let mut worst = Duration::ZERO;
    let mut late = 0;
    let mut due = Instant::now();
    for (k, out) in audio.chunks_mut(block).enumerate() {
        if paced {
            if let Some(wait) = due.checked_duration_since(Instant::now()) {
                std::thread::sleep(wait);
            }
            due += period;
        }
        let cutoff = 0.54 + 0.15 * (k as f64 * block as f64 * 0.0007).sin();
        let start = Instant::now();
        render(black_box(out), black_box(cutoff));
        let duration = start.elapsed();
        elapsed += duration;
        worst = worst.max(duration);
        late += usize::from(duration > period);
    }
    let rms = (audio.iter().map(|x| x * x).sum::<f64>() / N as f64).sqrt();
    assert!(
        rms.is_normal() && rms > 1e-7 && audio.iter().all(|x| x.is_finite() && !x.is_subnormal())
    );
    let caps = ca72::unconverged::take();
    assert!(caps.is_empty(), "{caps:?}");
    let ns = elapsed.as_secs_f64() * 1e9 / N as f64;
    println!(
        "{rate} {name} {voices} {block} {ns:.2} {:.4} {:.4} {late} {rms:.9}",
        1e9 / rate / ns,
        worst.as_secs_f64() * 1e3
    );
    if voices == 1 && block == N {
        for (name, ns) in ca72::prof::NAMES.iter().zip(ca72::prof::take()) {
            if ns > 0 {
                eprintln!("{name} {:.1}", ns as f64 / N as f64);
            }
        }
    }
}

fn main() {
    for rate in [44100.0, 48000.0] {
        for (name, q) in [
            ("LO", None),
            ("HI", Some(Quality::Potato)),
            ("ULTRA", Some(Quality::HighFidelity)),
        ] {
            let mut p = Panel {
                quality: q.unwrap_or(Quality::Potato),
                emphasis: 0.68,
                ..Panel::default()
            };
            p.osc[1].on = true;
            p.osc[1].waveform = Waveform::Square;
            p.osc[2].on = true;
            p.osc[2].waveform = Waveform::Triangle;
            for voices in [1, 6] {
                for block in [8192, 64, 128, 256, 512] {
                    p.cutoff = 0.54;
                    if q.is_some() {
                        let mut v: Vec<_> = KEYS[..voices]
                            .iter()
                            .map(|&key| {
                                let mut a = Voice::prototype(rate);
                                a.panel = p;
                                a.set_seed(key as u64);
                                a.note(key, true);
                                a
                            })
                            .collect();
                        measure(rate, name, voices, block, |out, cutoff| {
                            for a in &mut v {
                                a.panel.cutoff = cutoff;
                            }
                            circuit(&mut v, out);
                        });
                    } else {
                        let mut v: Vec<_> = KEYS[..voices]
                            .iter()
                            .map(|&key| {
                                let mut a = Light::new(rate);
                                a.set_panel(&p);
                                a.set_seed(key as u64);
                                a.note(key, true);
                                a
                            })
                            .collect();
                        measure(rate, name, voices, block, |out, cutoff| {
                            p.cutoff = cutoff;
                            out.fill(0.0);
                            for a in &mut v {
                                a.set_panel(&p);
                                for y in &mut *out {
                                    *y += a.tick(0.0);
                                }
                            }
                        });
                    }
                }
            }
        }
    }
}
