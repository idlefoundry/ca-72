//! Generated boundary cases for saved sounds and the offline engine.

use ca72_plugin::engine::{Controls, Engine, Event, POLY_VOICES};
use ca72_plugin::library::{Library, PACK_TAG, Sound, write_pack};
use ca72_plugin::offline::Snapshot;

#[test]
fn preset_and_snapshot_round_trips_keep_clamped_values() {
    let dir = tempfile::tempdir().expect("preset directory");
    let library = Library::at(dir.path());
    let cases = [-1e9, -6.0, -5.0, -4.875, 0.0, 4.875, 5.0, 6.0, 1e9];
    for (index, input) in cases.into_iter().enumerate() {
        let sound = Sound {
            name: format!("Property café {index}"),
            description: format!("Round trip {index}\nsecond line"),
            tags: vec!["property".into(), PACK_TAG.into()],
            values: vec![("cutoff".into(), input)],
            drive_curve: None,
            drive_curve_lo: None,
            macro_names: vec![format!("A {index}"), String::new(), "C".into()],
            effects: None,
        };
        write_pack(dir.path(), std::slice::from_ref(&sound)).expect("write preset");
        let saved = library.find(&sound.name).expect("read preset").sound;
        assert_eq!(saved, sound, "preset case {index}");

        let before = Snapshot::sound(&saved).expect("preset parameters");
        let bytes = serde_json::to_vec(&before).expect("snapshot bytes");
        let after: Snapshot = serde_json::from_slice(&bytes).expect("snapshot parses");
        let params = after.restore_params().expect("snapshot restores");
        let actual = f64::from(params.cutoff.value());
        let expected = input.clamp(-5.0, 5.0);
        assert!(
            (actual - expected).abs() <= 1e-5,
            "cutoff input {input}, expected {expected}, got {actual}"
        );
        let recaptured = Snapshot::capture(&params);
        assert_eq!(
            before.parameters, recaptured.parameters,
            "knobs, case {index}"
        );
        assert_eq!(
            before.fields, recaptured.fields,
            "persistent fields, case {index}"
        );
        assert_eq!(before.seed, recaptured.seed, "seed, case {index}");
    }
}

fn engine(controls: &Controls, rate: f64) -> Engine {
    let mut engine = Engine::new();
    engine.set(controls);
    engine.prepare(rate, 72);
    engine
}

fn render(engine: &mut Engine, input: &[f32]) -> (Vec<f32>, Vec<f32>) {
    let (mut left, mut right) = (vec![0.0; input.len()], vec![0.0; input.len()]);
    engine.render(input, &mut left, &mut right);
    engine.end_block(input.len());
    (left, right)
}

#[test]
fn bounded_input_stays_finite_across_rates_and_quality() {
    let input = [
        0.0,
        -0.0,
        f32::MIN_POSITIVE,
        -f32::MIN_POSITIVE,
        1.0,
        -1.0,
        0.125,
        -0.875,
    ];
    for (rate, potato, ultra) in [
        (22_050.0, true, false),
        (48_000.0, false, false),
        (96_000.0, false, true),
    ] {
        let mut controls = Controls {
            potato,
            ultra,
            ..Controls::default()
        };
        controls.panel.ext_on = true;
        let mut engine = engine(&controls, rate);
        for (index, frames) in [1, 31, 32, 33, 127, 128, 129, 513].into_iter().enumerate() {
            let key = [0, 60, 127][index % 3];
            engine.event(Event::Note { key, on: true });
            let signal: Vec<_> = (0..frames)
                .map(|i| input[(i + index) % input.len()])
                .collect();
            let (left, right) = render(&mut engine, &signal);
            for (sample, (l, r)) in left.into_iter().zip(right).enumerate() {
                assert!(
                    l.is_finite() && r.is_finite(),
                    "{rate} Hz, LO {potato}, ULTRA {ultra}, note {key}, block {frames}, sample {sample}, input {}: {l}, {r}",
                    signal[sample]
                );
            }
            engine.event(Event::Note { key, on: false });
        }
    }
}

#[test]
fn idle_rate_changes_leave_no_previous_signal_state() {
    let mut controls = Controls {
        potato: true,
        ..Controls::default()
    };
    controls.panel.ext_on = true;
    for (before, after) in [
        (44_100.0, 48_000.0),
        (48_000.0, 96_000.0),
        (96_000.0, 22_050.0),
    ] {
        let mut changed = engine(&controls, before);
        changed.event(Event::Note { key: 57, on: true });
        let stimulus = std::array::from_fn::<_, 4097, _>(|i| if i % 2 == 0 { 0.9 } else { -0.6 });
        let before_audio = render(&mut changed, &stimulus);
        assert!(
            before_audio.0.iter().any(|sample| sample.abs() > 1e-4),
            "{before} Hz: rate-change warmup was silent"
        );
        changed.event(Event::Note { key: 57, on: false });
        changed.prepare(after, 72);
        let mut fresh = engine(&controls, after);
        for frames in [1, 31, 129, 257] {
            let silence = vec![0.0; frames];
            let actual = render(&mut changed, &silence);
            let expected = render(&mut fresh, &silence);
            for (sample, ((a, b), (x, y))) in actual
                .0
                .iter()
                .zip(&actual.1)
                .zip(expected.0.iter().zip(&expected.1))
                .enumerate()
            {
                assert_eq!(
                    (a.to_bits(), b.to_bits()),
                    (x.to_bits(), y.to_bits()),
                    "{before} -> {after} Hz, block {frames}, sample {sample}: expected ({x}, {y}), got ({a}, {b})"
                );
            }
        }
    }
}

#[test]
fn instrument_power_off_mutes_after_its_fade() {
    for (rate, key) in [(22_050.0, 36), (48_000.0, 57), (96_000.0, 84)] {
        let mut controls = Controls {
            potato: true,
            ..Controls::default()
        };
        let mut engine = engine(&controls, rate);
        engine.event(Event::Note { key, on: true });
        let input = vec![0.5; (0.1 * rate) as usize];
        let before = render(&mut engine, &input);
        assert!(
            before.0.iter().any(|sample| sample.abs() > 1e-4),
            "{rate} Hz, key {key}: silent warmup"
        );
        controls.power = false;
        engine.set(&controls);
        let after = render(&mut engine, &input);
        let settled = (0.02 * rate) as usize;
        for (sample, (left, right)) in after.0.into_iter().zip(after.1).enumerate().skip(settled) {
            assert_eq!(
                (left, right),
                (0.0, 0.0),
                "{rate} Hz, key {key}, sample {sample}"
            );
        }
    }
}

#[test]
fn poly_voice_slots_stay_bounded_across_double_toggles_and_repeated_notes() {
    for voices in [POLY_VOICES.0, POLY_VOICES.1, POLY_VOICES.2] {
        let mut controls = Controls {
            poly: true,
            voices,
            potato: true,
            ..Controls::default()
        };
        let mut engine = engine(&controls, 48_000.0);
        let repeated = 57;
        engine.event(Event::Note {
            key: repeated,
            on: true,
        });
        let slot = engine.sounding_mask();
        assert_eq!(slot.count_ones(), 1, "first note, limit {voices}");
        for doubled in [0.35, 0.0, 1.0, 0.0] {
            controls.double = doubled;
            engine.set(&controls);
            engine.event(Event::Note {
                key: repeated,
                on: false,
            });
            engine.event(Event::Note {
                key: repeated,
                on: true,
            });
            assert_eq!(
                engine.sounding_mask(),
                slot,
                "releasing and replaying note {repeated}, limit {voices}, double {doubled}"
            );
            render(&mut engine, &[0.0; 33]);
        }
        engine.event(Event::AllNotesOff);
        for (step, double) in [0.35, 0.0, 0.35, 1.0, 0.0, 1.0].into_iter().enumerate() {
            controls.double = double;
            engine.set(&controls);
            for note in 0..=POLY_VOICES.2 + 1 {
                let key = 48 + ((note * 7 + step) % (voices + 2)) as u8;
                engine.event(Event::Note { key, on: true });
                let mask = engine.sounding_mask();
                let count = engine.sounding();
                assert_eq!(
                    count,
                    mask.count_ones() as usize,
                    "voices {voices}, step {step}, key {key}"
                );
                assert!(
                    count <= voices,
                    "voices {voices}, step {step}, key {key}: got {count}"
                );
            }
            render(&mut engine, &[0.0; 33]);
            engine.event(Event::AllNotesOff);
        }
    }
}
