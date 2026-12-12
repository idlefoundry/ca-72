//! Moving both contours to minimum DECAY while switching the release path.
use ca72::contour::{self, Contours};
use ca72::voice::{ContourKnobs, FILTER_DECAY, LOUDNESS_DECAY, Quality, time_pot};
use ca72_plugin::engine::{Controls, Engine, Event};

// One change per HI contour tick. Switch from maximum to minimum DECAY
// while SUSTAIN alternates between its two ends.
fn knobs(i: usize) -> ContourKnobs {
    ContourKnobs {
        attack: 0.0,
        decay: f64::from(i.is_multiple_of(3)),
        sustain: f64::from(i % 6 < 3),
    }
}

#[test]
fn fast_decay_under_automation() {
    for rate in [48_000.0, 44_100.0, 88_200.0, 96_000.0, 192_000.0] {
        for (potato, ultra) in [(false, false), (false, true), (true, false)] {
            let mut e = Engine::new();
            e.prepare(rate, 1);
            let mut c = Controls {
                potato,
                ultra,
                ..Controls::default()
            };
            let mut left = [0.0; 8];
            let mut right = left;
            for i in 0usize..240 {
                let knobs = knobs(i);
                c.panel.filter_contour = knobs;
                c.panel.loudness_contour = knobs;
                c.panel.decay = i.is_multiple_of(2);
                e.set(&c);
                if i.is_multiple_of(60) {
                    e.event(Event::Note {
                        key: 60,
                        on: i.is_multiple_of(120),
                    });
                }
                e.render(&[], &mut left, &mut right);
                e.end_block(8);
                assert!(left.iter().chain(&right).all(|x| x.is_finite()));
                assert!(
                    !e.render_faulted(),
                    "{rate} Hz, LO={potato}, ULTRA={ultra}, block {i}"
                );
            }
        }
    }
}

// At 48 kHz the HI circuit ticks at 6 kHz. On tick 67 (sample 536) the
// loudness capacitor would reach 11 V with the dump path kept open.
// Bounding the follower alone leaves that charge for the next tick.
#[test]
fn the_dump_step_recovers_the_charge_and_the_output() {
    let mut c = Contours::new(Default::default(), 6_000.0);
    c.set_quality(Quality::Potato);
    let _fast = ca72::ulp::FastScope::new(true);
    for i in 0..=67 {
        let k = knobs(i);
        let section = |law: &[(f64, f64)]| contour::Controls {
            attack: 0.0,
            decay: time_pot(k.decay, law),
            sustain: k.sustain,
        };
        let panel = contour::Panel {
            filter: section(&FILTER_DECAY),
            loudness: section(&LOUDNESS_DECAY),
            decay_on: false,
            s_trig: false,
        };
        let out = c.tick(i < 60, &panel);
        if i == 67 {
            let v = c.capacitors()[1];
            assert!(
                0.0 < out.loudness && out.loudness < v && v < c.circuit.p93,
                "loudness {} V, capacitor {v} V",
                out.loudness
            );
        }
    }
}
