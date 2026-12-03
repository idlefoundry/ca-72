//! Deterministic sweeps of historical audio regressions through public DSP APIs.

use ca72::contour::{ContourCircuit, Contours, Controls, Panel as ContourPanel};
use ca72::filter_cal::{CALIBRATED, G_BUS_OFF};
use ca72::light::{Ladder, Light};
use ca72::tuning::Range;
use ca72::vcf::{FilterMode, Vcf};
use ca72::voice::{ContourKnobs, ModDirection, Panel, Quality, Shape, Voice, Waveform};
use std::f64::consts::TAU;

#[test]
fn reapplying_drive_at_block_boundaries_preserves_lo_resonance() {
    for rate in [44_100.0, 48_000.0, 96_000.0] {
        for drive in [1.0, 2.0] {
            let mut panel = Panel {
                cutoff: 0.3,
                emphasis: 0.7,
                contour_amount: 0.0,
                keyboard_control_1: false,
                loudness_contour: ContourKnobs {
                    attack: 0.0,
                    decay: 0.5,
                    sustain: 1.0,
                },
                ..Panel::default()
            };
            panel.osc[0].volume = 0.3;
            let mut continued = Light::new(rate);
            continued.set_panel(&panel);
            continued.set_seed(73);
            continued.set_drive(drive);
            continued.note(72, true);
            let level = (0..4096)
                .map(|_| continued.tick(0.0).abs())
                .fold(0.0, f64::max);
            assert!(level > 0.001, "{rate} Hz at drive {drive} yielded silence");
            let mut blocked = continued.clone();
            for size in [1, 3, 7, 16, 31, 63, 127, 257] {
                blocked.set_drive(drive);
                for sample in 0..size {
                    let expected = continued.tick(0.0);
                    let actual = blocked.tick(0.0);
                    assert_eq!(
                        actual.to_bits(),
                        expected.to_bits(),
                        "{rate} Hz, drive {drive}, block {size}, sample {sample}: {actual} vs {expected}"
                    );
                }
            }
        }
    }
}

#[test]
fn retargeting_an_unfinished_filter_fade_preserves_the_audible_mix() {
    for rate in [44_100.0, 48_000.0, 96_000.0] {
        let tone = |i: usize| 0.5 / 33e3 * (TAU * 220.0 * i as f64 / rate).sin();
        let mut low = Vcf::new(rate, 4);
        low.circuit = CALIBRATED.circuit();
        low.set_quality(Quality::HighFidelity);
        let mut high = low.clone();
        high.set_shape(FilterMode::High, 4);
        for i in 0..4096 {
            low.tick(tone(i), G_BUS_OFF, 40e-6);
            high.tick(tone(i), G_BUS_OFF, 40e-6);
        }
        let mut largest_gap = 0.0f64;
        for offset in [0, 23, 47, 89] {
            for delay in [1, 5, 17] {
                let mut fading = low.clone();
                let mut target = high.clone();
                for i in 4096..4096 + offset {
                    fading.tick(tone(i), G_BUS_OFF, 40e-6);
                    target.tick(tone(i), G_BUS_OFF, 40e-6);
                }
                fading.set_shape(FilterMode::High, 4);
                let start = 4096 + offset;
                for i in start..start + delay {
                    fading.tick(tone(i), G_BUS_OFF, 40e-6);
                    target.tick(tone(i), G_BUS_OFF, 40e-6);
                }
                let input = tone(start + delay);
                let mut continued = fading.clone();
                fading.set_shape(FilterMode::Notch, 2);
                let first_step = |filter: &mut Vcf| {
                    // Read the filter output before the host-rate decimator's delay.
                    let mut steps = [0.0; 8];
                    filter.tick_oversampled(input, G_BUS_OFF, 40e-6, &mut steps);
                    steps[0]
                };
                let a = first_step(&mut continued);
                let b = first_step(&mut fading);
                let high = first_step(&mut target);
                // The first retargeted sample may move at the fade's rate.
                let gap = (high - a).abs();
                largest_gap = largest_gap.max(gap);
                assert!(
                    (b - a).abs() < (0.03 * gap).max(0.0006),
                    "{rate} Hz, phase {offset}, delay {delay}: {a:.6} -> {b:.6} V, old target {high:.6} V"
                );
            }
        }
        assert!(
            largest_gap > 0.02,
            "{rate} Hz: filter shapes are indistinguishable"
        );
    }
}

#[test]
fn high_sustain_releases_converge_without_contour_root_caps() {
    // The circuit voice runs the contours at half the host rate.
    for rate in [22_050.0, 24_000.0, 48_000.0] {
        for quality in [Quality::HighFidelity, Quality::NoCompromises] {
            for sustain in [0.85, 1.0] {
                let controls = Controls {
                    attack: 0.0,
                    decay: 20_000.0,
                    sustain: 0.0,
                };
                let panel = ContourPanel {
                    filter: controls,
                    loudness: Controls {
                        sustain,
                        ..controls
                    },
                    decay_on: false,
                    s_trig: false,
                };
                let mut contours = Contours::new(ContourCircuit::default(), rate);
                contours.settle(&panel);
                contours.set_quality(quality);
                for _ in 0..(0.05 * rate) as usize {
                    contours.tick(true, &panel);
                }
                ca72::unconverged::take();
                for _ in 0..(0.05 * rate) as usize {
                    let out = contours.tick(false, &panel);
                    assert!(out.vtrig.is_finite() && out.loudness.is_finite());
                }
                let counts = ca72::unconverged::take();
                assert!(
                    counts.iter().all(|(solver, _)| *solver != "contour root"),
                    "{rate} Hz, {quality:?}, sustain {sustain}: {counts:?}"
                );
            }
        }
    }
}

#[test]
fn hi_to_ultra_does_not_drop_the_running_vca_signal() {
    for rate in [44_100.0, 48_000.0, 96_000.0] {
        let mut panel = Panel {
            quality: Quality::Potato,
            cutoff: 0.8,
            ..Panel::default()
        };
        panel.osc[0].waveform = Waveform::Triangle;
        panel.loudness_contour.sustain = 1.0;
        let mut voice = Voice::new(rate, panel);
        voice.set_seed(72);
        voice.note(48, true);
        for _ in 0..(0.06 * rate) as usize {
            voice.tick();
        }
        let mut worst = 0.0f64;
        let mut level = 0.0f64;
        for _ in 0..512 {
            let mut switched = voice.clone();
            switched.panel.quality = Quality::HighFidelity;
            let expected = voice.tick();
            let actual = switched.tick();
            assert!(actual.is_finite());
            level = level.max(expected.abs());
            worst = worst.max((actual - expected).abs());
        }
        assert!(level > 0.001, "{rate} Hz: signal level {level}");
        assert!(
            worst < 0.03 * level,
            "{rate} Hz: switch error {worst:.6}, peak {level:.6}"
        );
    }
}

#[test]
fn full_triangle_modulation_reaches_both_ends_of_the_shape_travel() {
    for rate in [44_100.0, 48_000.0, 96_000.0] {
        let mut panel = Panel {
            osc3_control: false,
            mod_mix: 0.0,
            mod_wheel: 1.0,
            ..Panel::default()
        };
        panel.osc[2].waveform = Waveform::Triangle;
        panel.osc[2].range = Range::Lo;
        panel.osc[2].on = false;
        panel.shape[0] = Shape {
            continuous: true,
            modulated: true,
            at: 0.0,
            direction: ModDirection::Onward,
        };
        let mut light = Light::new(rate);
        light.set_panel(&panel);
        light.note(57, true);
        let (mut lower, mut upper) = (1.0f64, 0.0f64);
        for _ in 0..rate as usize {
            light.tick(0.0);
            let share = light.probe_shape_mod();
            lower = lower.min(share);
            upper = upper.max(share);
        }
        assert!(
            lower < 0.01 && upper > 0.99,
            "{rate} Hz, full wheel swept {lower:.5}..{upper:.5} of the shape travel"
        );
    }
}

#[test]
fn strongly_driven_ladder_accounts_for_its_own_feedback() {
    for gain in [0.4, 0.6, 0.8, 0.95] {
        for feedback in [2.0, 4.0, 7.5] {
            let mut ladder = Ladder::new();
            for sample in 0..480 {
                let input = 4.0 * (sample as f32 * 0.23).sin();
                let output = ladder.tick(input, gain, feedback, 0.0, (1.0, 1.0, 0.0));
                let pair = ladder.taps()[0];
                let expected = (input - feedback * output).tanh();
                // The light pair approximates tanh to within 0.025 of full swing.
                assert!(
                    (pair - expected).abs() < 0.026,
                    "gain {gain}, feedback {feedback}, sample {sample}: pair {pair:.5}, expected {expected:.5}"
                );
            }
        }
    }
}
