//! Drive the voice as a host would, with the same controls and sample-indexed CV
//! through the serial and threaded render paths.

use ca72::threaded::{CHUNK, Threaded};
use ca72::tuning::Range;
use ca72::vcf::FilterMode;
use ca72::voice::{ContourKnobs, Jacks, Panel, Priority, Quality, SHAPE_PLACES, Swept, Voice};

const RATES: [f64; 4] = [44_100.0, 48_000.0, 96_000.0, 192_000.0];
const QUALITIES: [Quality; 3] = [
    Quality::NoCompromises,
    Quality::HighFidelity,
    Quality::Potato,
];
const BLOCKS: [usize; 8] = [0, 1, 17, CHUNK - 1, CHUNK + 1, 4097, 0, 3];

fn boundary_panel(quality: Quality, high: bool) -> Panel {
    let edge = f64::from(high);
    let contour = ContourKnobs {
        attack: 0.0,
        decay: edge,
        sustain: edge,
    };
    let mut panel = Panel {
        quality,
        cutoff: edge,
        emphasis: edge,
        contour_amount: edge,
        filter_contour: contour,
        loudness_contour: contour,
        glide: edge,
        glide_on: high,
        glide_long: high,
        ext_on: true,
        ext_volume: edge,
        mod_wheel: edge,
        osc_mod: high,
        filter_mod: high,
        pitch_wheel: 2.0 * edge - 1.0,
        tune: 1.0 - 2.0 * edge,
        filter_mode: if high {
            FilterMode::Band
        } else {
            FilterMode::Lo
        },
        filter_poles: if high { 1 } else { 4 },
        priority: if high { Priority::Last } else { Priority::High },
        ..Panel::default()
    };
    for (osc, shape) in panel.osc.iter_mut().zip(&mut panel.shape) {
        osc.on = true;
        osc.volume = 1.0;
        osc.range = if high { Range::R2 } else { Range::Lo };
        osc.freq = edge;
        shape.continuous = true;
        shape.at = edge * SHAPE_PLACES;
        shape.modulated = high;
    }
    panel
}

#[test]
fn threaded_blocks_match_per_sample_render_at_control_boundaries() {
    for rate in RATES {
        let mut prototype = Voice::prototype(rate);
        prototype.set_seed(29);
        for quality in QUALITIES {
            let mut serial = prototype.boxed_clone();
            let mut threaded = Threaded::new(prototype.clone(), || {}).expect("workers started");
            let mut peak = 0.0_f64;
            let mut at = 0;
            for (note, high) in [(0, false), (127, true), (60, false)] {
                serial.panel = boundary_panel(quality, high);
                threaded.panel = serial.panel;
                serial.note(note, true);
                threaded.note(note, true);
                for len in BLOCKS {
                    let jacks = |i| {
                        let t = (at + i) as f64 / rate;
                        let lfo = (std::f64::consts::TAU * 31.0 * t).sin();
                        let step = if (at + i) % 226 < 113 { -1.0 } else { 1.0 };
                        Jacks {
                            ext: step,
                            osc: Some(0.75 * step),
                            filter: Some(4.0 * step),
                            loudness: high.then_some(4.0 + 4.0 * lfo),
                            swept: Swept {
                                cutoff: 0.2 * lfo,
                                tune: 0.25 * lfo,
                                freq: [0.12 * lfo, -0.12 * lfo],
                            },
                            ..Jacks::default()
                        }
                    };
                    let mut emitted = 0;
                    threaded.process(len, jacks, |i, got| {
                        assert_eq!(i, emitted);
                        emitted += 1;
                        let want = serial.tick_jacks(&jacks(i));
                        assert_eq!(
                            want.to_bits(),
                            got.to_bits(),
                            "{rate} Hz {quality:?} frame {}",
                            at + i
                        );
                        assert!(
                            got.is_finite() && !got.is_subnormal() && got.abs() < 15.0,
                            "{rate} Hz {quality:?} frame {}: {got} V",
                            at + i
                        );
                        peak = peak.max(got.abs());
                    });
                    assert_eq!(emitted, len);
                    at += len;
                }
                serial.note(note, false);
                threaded.note(note, false);
            }
            assert_eq!(threaded.failed, 0, "{rate} Hz {quality:?}");
            assert!(peak > 0.01, "{rate} Hz {quality:?}: silent test signal");
            eprintln!("{rate} Hz {quality:?}: {at} bit-identical frames, {peak:.3} V peak");
        }
    }
}

#[test]
fn released_voice_has_bounded_dc_at_each_rate() {
    for rate in RATES {
        let mut prototype = Voice::prototype(rate);
        prototype.set_seed(31);
        for quality in QUALITIES {
            let mut voice = prototype.boxed_clone();
            voice.panel.quality = quality;
            voice.panel.loudness_contour.decay = 0.0;
            voice.note(57, true);
            for _ in 0..(0.06 * rate) as usize {
                voice.tick();
            }
            voice.note(57, false);
            // Leave the output coupling and the contour time to settle before measuring.
            for _ in 0..(0.4 * rate) as usize {
                voice.tick();
            }
            let frames = (0.05 * rate) as usize;
            let mut sum = 0.0;
            let mut peak = 0.0_f64;
            for _ in 0..frames {
                let y = voice.tick();
                assert!(
                    y.is_finite() && !y.is_subnormal(),
                    "{rate} Hz {quality:?}: {y}"
                );
                peak = peak.max(y.abs());
                sum += y;
            }
            let dc = sum / frames as f64;
            eprintln!("{rate} Hz {quality:?}: idle mean {dc:+.3e} V, {peak:.3e} V peak");
            assert!(
                dc.abs() < 1e-3 && peak < 5e-3,
                "{rate} Hz {quality:?}: idle mean {dc} V, {peak} V peak"
            );
        }
    }
}
