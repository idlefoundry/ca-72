//! Issue #66. Steady-state measurements at the mixer, ladder and main output.
//! Run with `--nocapture` to see the calibration comparisons and feedback sweep.

use std::f64::consts::TAU;

use ca72::voice::{ContourKnobs, INPUT_VOLTS, Panel, Quality, Voice, Waveform, feedback_law};
use ca72_analysis::{fft, pitch};

const RATE: u32 = 48_000;
const SR: f64 = RATE as f64;

fn panel() -> Panel {
    Panel {
        quality: Quality::HighFidelity,
        cutoff: 1.0,
        contour_amount: 0.0,
        keyboard_control_1: false,
        keyboard_control_2: false,
        loudness_contour: ContourKnobs {
            attack: 0.0,
            decay: 0.0,
            sustain: 1.0,
        },
        ..Panel::default()
    }
}

struct Take {
    mix: Vec<f64>,
    filter: Vec<f64>,
    main: Vec<f64>,
    oscillator: Option<OscillatorPitch>,
}

struct OscillatorPitch {
    mean_hz: f64,
    span_cents: f64,
}

fn take(panel: Panel, note: i32, send: f64, input: impl Fn(f64) -> f64) -> Take {
    let mut voice = Voice::new(SR, panel);
    voice.feedback = send;
    voice.note(note, true);

    for _ in 0..RATE / 2 {
        voice.tick();
    }
    let capacity = RATE as usize / 2;
    let mut mix = Vec::with_capacity(capacity);
    let mut filter = Vec::with_capacity(capacity);
    let mut main = Vec::with_capacity(capacity);
    let mut resets = Vec::new();
    let mut last_reset_count = 0;
    // Allow one second for decaying loop transients, and measure the last half second.
    for i in 0..RATE + RATE / 2 {
        let out = voice.tick_in(input(f64::from(i) / SR));
        if i >= RATE {
            let (_, current, ladder_out) = voice.probe();
            mix.push(current);
            filter.push(ladder_out);
            main.push(out);
            let (time, count) = voice.probe_resets(0);
            if count != last_reset_count {
                resets.push(time);
                last_reset_count = count;
            }
        } else {
            last_reset_count = voice.probe_resets(0).1;
        }
    }
    assert!(
        mix.iter()
            .chain(&filter)
            .chain(&main)
            .all(|v| v.is_finite())
    );
    let oscillator = (resets.len() > 1).then(|| {
        let (shortest, longest) = resets
            .windows(2)
            .map(|r| r[1] - r[0])
            .fold((f64::INFINITY, 0.0f64), |(shortest, longest), period| {
                (shortest.min(period), longest.max(period))
            });
        OscillatorPitch {
            mean_hz: SR * (resets.len() - 1) as f64 / (resets[resets.len() - 1] - resets[0]),
            span_cents: cents(longest, shortest),
        }
    });
    Take {
        mix,
        filter,
        main,
        oscillator,
    }
}

fn db(ratio: f64) -> f64 {
    20.0 * ratio.log10()
}

fn rms(samples: &[f64]) -> f64 {
    let mean = samples.iter().sum::<f64>() / samples.len() as f64;
    (samples.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / samples.len() as f64).sqrt()
}

fn harmonics(samples: &[f64], hz: f64) -> [f64; 5] {
    let window = fft::hann(samples.len());
    let norm = 2.0 / window.iter().sum::<f64>();
    std::array::from_fn(|n| {
        let step = (n + 1) as f64 * TAU * hz / SR;
        let (sine, cosine) =
            samples
                .iter()
                .zip(&window)
                .enumerate()
                .fold((0.0, 0.0), |(s, c), (i, (x, w))| {
                    let (sin, cos) = (i as f64 * step).sin_cos();
                    (s + x * w * sin, c + x * w * cos)
                });
        norm * sine.hypot(cosine)
    })
}

fn relative(h: [f64; 5]) -> [f64; 4] {
    std::array::from_fn(|i| db(h[i + 1] / h[0]))
}

#[test]
fn oscillator_body_at_the_mixer() {
    let mut p = panel();
    p.osc[0].volume = 1.0;
    let saw = take(p, 45, 0.0, |_| 0.0);
    let hz = saw.oscillator.expect("saw resets").mean_hz;
    let h = relative(harmonics(&saw.mix, hz));
    eprintln!("MIX A2 saw {hz:.3} Hz, H2–H5 {h:.2?} dBc");
    for (i, measured) in h.into_iter().enumerate() {
        // A saw's amplitude decreases as 1/n; allow for the circuit's reset shape.
        let ideal = db(1.0 / (i + 2) as f64);
        assert!((measured - ideal).abs() < 1.0, "saw H{}: {measured}", i + 2);
    }

    p.osc[0].waveform = Waveform::Triangle;
    let tri = take(p, 45, 0.0, |_| 0.0);
    let h = relative(harmonics(
        &tri.mix,
        tri.oscillator.expect("triangle resets").mean_hz,
    ));
    eprintln!("MIX A2 triangle H2–H5 {h:.2?} dBc");
    assert!(
        h[0] < -25.0 && h[2] < -25.0,
        "triangle even harmonics {h:?}"
    );
    assert!((h[1] - db(1.0 / 9.0)).abs() < 2.0, "triangle H3 {h:?}");

    // Hardware MIX values from #21, session C, takes 9–12, relative to VOLUME 10.
    // The hardware uses CV steps. The model uses MIDI A2 for the same mixer-law check.
    p.osc[0].waveform = Waveform::Sawtooth;
    let mut previous = 0.0;
    for (volume, reference) in [(0.8, -2.10), (0.6, -5.19), (0.4, -9.42), (0.2, -16.51)] {
        p.osc[0].volume = volume;
        let rendered = take(p, 45, 0.0, |_| 0.0);
        let measured = db(rms(&rendered.mix) / rms(&saw.mix));
        eprintln!("MIX A2 saw VOLUME {volume:.1}: {measured:.2} dB vs hardware {reference:.2} dB");
        assert!(measured < previous && measured.is_finite());
        // A 1 dB allowance leaves room for the different hardware and model excitation.
        assert!(
            (measured - reference).abs() < 1.0,
            "mixer VOLUME {volume:.1}: {measured:.2} dB vs hardware {reference:.2} dB"
        );
        previous = measured;
    }
}

#[test]
fn external_sine_separates_ladder_and_output_drive() {
    let mut p = panel();
    p.osc[0].on = false;
    p.ext_on = true;
    // Session A's pre-#21 drive match for the hardware's VOLUME 5.
    p.ext_volume = 0.375;
    let hz = 130.81;
    let mut low = [0.0; 3];
    for (i, level) in [0.01, 0.1].into_iter().enumerate() {
        // Session O used the ES-3's measured 10.39 V full scale.
        let render = take(p, 48, 0.0, |t| {
            level * 10.39 / INPUT_VOLTS * (TAU * hz * t).sin()
        });
        let mut fundamentals = [0.0; 3];
        for (j, (stage, samples)) in [
            ("MIX", &render.mix),
            ("LADDER", &render.filter),
            ("MAIN", &render.main),
        ]
        .into_iter()
        .enumerate()
        {
            let h = harmonics(samples, hz);
            let shape = relative(h);
            fundamentals[j] = h[0];
            eprintln!(
                "C3 EXT {level:.2} {stage}: H1 {:.6e}, H2–H5 {shape:.2?} dBc",
                h[0]
            );
        }
        if i == 0 {
            low = fundamentals;
        } else {
            let gain: [f64; 3] = std::array::from_fn(|k| db(fundamentals[k] / low[k]));
            eprintln!("C3 EXT fundamental growth, MIX/LADDER/MAIN {gain:.2?} dB for +20 dB in");
            assert!((gain[0] - 20.0).abs() < 0.5, "{gain:?}");
            assert!(gain[2] < gain[1], "expected compression in VCA: {gain:?}");
        }
    }

    // Low-level sine into EXT: isolate the effect of increasing EMPHASIS on
    // bass passband gain. Session E measured this against EMPHASIS 0.
    let mut flat = 0.0;
    let mut previous = f64::INFINITY;
    for (emphasis, reference) in [(0.0, 0.0), (0.25, -2.25), (0.5, -9.53), (0.75, -12.50)] {
        p.cutoff = 0.8;
        p.emphasis = emphasis;
        let render = take(p, 45, 0.0, |t| 0.01 * (TAU * 110.0 * t).sin());
        let gain = harmonics(&render.filter, 110.0)[0] / harmonics(&render.mix, 110.0)[0];
        if emphasis == 0.0 {
            flat = gain;
        }
        let measured = db(gain / flat);
        eprintln!(
            "110 Hz ladder EMPHASIS {emphasis:.2}: {measured:.2} dB vs hardware {reference:.2} dB"
        );
        assert!(measured < previous && measured.is_finite(), "{measured}");
        previous = measured;
    }
}

fn cents(hz: f64, reference: f64) -> f64 {
    1200.0 * (hz / reference).log2()
}

// AC power below 150 Hz and the strongest bin. The bin helps distinguish
// a loop tone from a subharmonic reported by the pitch estimator.
fn bass_spectrum(samples: &[f64]) -> (f64, f64) {
    let n = samples.len().next_power_of_two();
    let mean = samples.iter().sum::<f64>() / samples.len() as f64;
    let mut frame: Vec<f64> = samples.iter().map(|x| x - mean).collect();
    frame.resize(n, 0.0);
    let mut window = fft::hann(samples.len());
    window.resize(n, 0.0);
    let power = fft::power(&frame, &window);
    let hz_per_bin = SR / n as f64;
    let ac = &power[1..];
    let end = (150.0 / hz_per_bin).ceil() as usize;
    let low = power[1..end].iter().sum::<f64>();
    let (strongest, _) = ac
        .iter()
        .enumerate()
        .max_by(|(_, a), (_, b)| a.total_cmp(b))
        .expect("spectrum has AC bins");
    (
        low / ac.iter().sum::<f64>(),
        (strongest + 1) as f64 * hz_per_bin,
    )
}

#[test]
fn feedback_bass_pitch_at_the_oscillator_and_main() {
    for quality in [
        Quality::NoCompromises,
        Quality::HighFidelity,
        Quality::Potato,
    ] {
        for note in [33, 45] {
            let p = Panel {
                quality,
                cutoff: 0.8,
                ext_on: true,
                ext_volume: 0.6,
                ..panel()
            };
            let target = 440.0 * 2.0f64.powf(f64::from(note - 69) / 12.0);
            let mut dry_rms = 0.0;
            let mut dry_fund = 0.0;
            let mut dry_osc = 0.0;
            for knob in [0.0, 0.4, 0.6, 0.8, 1.0] {
                let send = feedback_law(knob);
                let render = take(p, note, send, |_| 0.0);
                let oscillator = render.oscillator.expect("bass oscillator resets");
                let osc = oscillator.mean_hz;
                let pitch = pitch::pitch(&render.main, RATE);
                let mut span = (f64::INFINITY, f64::NEG_INFINITY);
                let mut voiced = 0;
                for hz in pitch.track.iter().filter_map(|(_, hz, _)| *hz) {
                    span.0 = span.0.min(hz);
                    span.1 = span.1.max(hz);
                    voiced += 1;
                }
                let out_rms = rms(&render.main);
                let note_line = harmonics(&render.main, osc)[0];
                let (low_share, peak) = bass_spectrum(&render.main);
                if knob == 0.0 {
                    dry_rms = out_rms;
                    dry_fund = note_line;
                    dry_osc = osc;
                    let hz = pitch.median_hz.expect("dry output is pitched");
                    assert!(cents(hz, osc).abs() < 5.0, "{quality:?} MIDI {note}: {hz}");
                }
                let osc_move = cents(osc, dry_osc);
                let raw_fund = db(note_line / dry_fund);
                let level = db(out_rms / dry_rms);
                eprintln!(
                    "{quality:?} MIDI {note} knob {:.0} send {send:.3} osc {:.2} ct from MIDI, \
                     delta {osc_move:+.3} ct, span {:.3} ct; MAIN YIN {:?} Hz [{:.2}, {:.2}], {voiced}/{} voiced; \
                     peak {peak:.1} Hz, <150 Hz {:.1}%, RMS {level:+.2} dB, \
                     note line {raw_fund:+.2} dB ({:+.2} dB RMS-matched)",
                    knob * 10.0,
                    cents(osc, target),
                    oscillator.span_cents,
                    pitch.median_hz.map(|hz| (hz * 100.0).round() / 100.0),
                    span.0,
                    span.1,
                    pitch.track.len(),
                    100.0 * low_share,
                    raw_fund - level,
                );
                assert!(
                    cents(osc, target).abs() < 10.0
                        && osc_move.abs() < 0.1
                        && oscillator.span_cents < 0.1,
                    "{quality:?} MIDI {note}, knob {knob}: oscillator {osc} Hz, \
                     delta {osc_move} cents, span {} cents",
                    oscillator.span_cents
                );
            }
        }
    }
}

#[test]
fn feedback_can_sustain_a_tone_without_an_oscillator() {
    let mut p = Panel {
        cutoff: 0.8,
        ext_on: true,
        ext_volume: 0.6,
        ..panel()
    };
    p.osc[0].on = false;
    // Give the loop the same brief input in both takes, then remove the stimulus.
    let pulse = |t| if t == 0.0 { 0.1 } else { 0.0 };
    let dry = take(p, 45, 0.0, pulse);
    let wet = take(p, 45, feedback_law(0.6), pulse);
    let (low, peak) = bass_spectrum(&wet.main);
    let dry_rms = rms(&dry.main);
    let wet_rms = rms(&wet.main);
    eprintln!(
        "HighFidelity FEEDBACK 6, oscillators off: RMS {dry_rms:.3e} -> {wet_rms:.3e}, \
         peak {peak:.1} Hz, <150 Hz {:.1}%",
        100.0 * low
    );
    assert!(dry.oscillator.is_none() && wet.oscillator.is_none());
    assert!(dry_rms < 0.001 && wet_rms > 0.01);
}
