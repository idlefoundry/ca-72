//! Monophonic keyboard CV, using the plug-in's Potato quality at 48 kHz.

use ca72::voice::{Quality, Voice};

const SAMPLES_PER_MS: usize = 48;
const SR: f64 = (1_000 * SAMPLES_PER_MS) as f64;
const TWO_CENTS: f64 = 0.0017; // About 1 V/octave on the keyboard bus.

fn advance(voice: &mut Voice, ms: usize) -> f64 {
    for _ in 0..ms * SAMPLES_PER_MS {
        voice.tick();
    }
    voice.probe().0
}

#[test]
fn glide_follows_the_lowest_held_key_and_slows_with_the_dial() {
    let mut voice = Voice::prototype(SR);
    voice.panel.quality = Quality::Potato;
    for interval in [5, 12] {
        for overlap in [false, true] {
            let mut midpoint = [[0; 3]; 2];
            for (direction, (from, to)) in [(45, 45 + interval), (45 + interval, 45)]
                .into_iter()
                .enumerate()
            {
                // Measure the two single-key endpoints with GLIDE bypassed.
                let mut reference = voice.clone();
                reference.note(to, true);
                let target = advance(&mut reference, 50);
                for (setting, (on, dial)) in [(false, 1.0), (true, 0.3), (true, 0.5)]
                    .into_iter()
                    .enumerate()
                {
                    let case = format!("{from}->{to} overlap={overlap} on={on} dial={dial}");
                    let mut v = voice.clone();
                    v.note(from, true);
                    let start = advance(&mut v, 50);
                    v.panel.glide_on = on;
                    v.panel.glide = dial;

                    if !overlap {
                        v.note(from, false);
                        let held = advance(&mut v, 50);
                        assert!(
                            (held - start).abs() < TWO_CENTS,
                            "{case}: {start} -> {held} across gap"
                        );
                    }
                    v.note(to, true);
                    if overlap && from < to {
                        let held = advance(&mut v, 50);
                        assert!(
                            (held - start).abs() < TWO_CENTS,
                            "{case}: higher key moved CV from {start} to {held}"
                        );
                        v.note(from, false);
                    }

                    let progress = |volts: f64| (volts - start) / (target - start);
                    let mut previous = progress(v.probe().0);
                    let mut first_half = None;
                    for ms in 1..=500 {
                        let volts = advance(&mut v, 1);
                        let fraction = progress(volts);
                        // Allow for the small pitch offset from the two closed contacts.
                        assert!(
                            fraction >= previous - 0.005,
                            "{case}: CV reversed at {ms} ms ({previous:.4} -> {fraction:.4})"
                        );
                        previous = fraction;
                        if fraction >= 0.5 {
                            first_half.get_or_insert(ms);
                        }
                    }
                    let half =
                        first_half.unwrap_or_else(|| panic!("{case}: never crossed the midpoint"));
                    let end = v.probe().0;
                    eprintln!("{case}: halfway at {half} ms, settled {end:.5} V vs {target:.5} V");
                    assert!(
                        (end - target).abs() < TWO_CENTS,
                        "{case}: endpoint {end} vs {target}"
                    );
                    assert_eq!(v.keyboard().failed, 0, "{case}");
                    midpoint[direction][setting] = half;
                }
            }
            for [off, fast, slow] in midpoint {
                assert!(
                    off <= 4 && off < fast && fast < slow,
                    "interval={interval} overlap={overlap}: {off}, {fast}, {slow} ms"
                );
            }
            assert!(
                midpoint[0][2] < midpoint[1][2],
                "interval={interval} overlap={overlap}: expected quicker upward GLIDE at 5, got {midpoint:?}"
            );
        }
    }
}

#[test]
fn detached_note_resumes_from_the_held_mid_glide_voltage() {
    let mut v = Voice::prototype(SR);
    v.panel.quality = Quality::Potato;
    let mut reference = v.clone();
    reference.note(57, true);
    let high = advance(&mut reference, 50);

    v.note(45, true);
    let low = advance(&mut v, 50);
    v.panel.glide_on = true;
    v.panel.glide = 0.5;
    v.note(45, false);
    advance(&mut v, 50);
    v.note(57, true);
    let mid = advance(&mut v, 20);
    let progress = (mid - low) / (high - low);
    assert!(
        (0.2..0.8).contains(&progress),
        "mid-glide: {mid:.5} V at {progress:.3} of the move"
    );
    v.note(57, false);
    // The hold switch takes time to open, so compare against the voltage once it has opened.
    let held = advance(&mut v, 5);
    let after_gap = advance(&mut v, 45);
    assert!((held - mid).abs() < 0.04, "release: {mid} -> {held} V");
    assert!(
        (after_gap - held).abs() < TWO_CENTS,
        "gap: {held} -> {after_gap} V"
    );
    v.note(45, true);
    let resumed = advance(&mut v, 1);
    assert!(
        resumed < after_gap && resumed > after_gap - 0.04,
        "next press: {after_gap} -> {resumed} V"
    );
    let end = advance(&mut v, 499);
    assert!(
        (end - low).abs() < TWO_CENTS,
        "returned to {end} V, expected {low} V"
    );
    assert_eq!(v.keyboard().failed, 0);
}
