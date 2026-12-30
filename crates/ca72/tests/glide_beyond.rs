//! GLIDE takes as long beyond the instrument's 44 keys as on them (decisions.md, "The full
//! MIDI range"): an octave on the keys, an octave across the string's end and one beyond it.

use ca72::voice::{Panel, Quality, Voice};

const RATE: f64 = 48_000.0;

/// How long the slide from `from` to `to` takes to come within 0.3 semitone and stay, s.
fn slide(quality: Quality, glide: f64, from: i32, to: i32) -> f64 {
    let mut v = Voice::new(
        RATE,
        Panel {
            quality,
            ..Panel::default()
        },
    );
    let settle = |v: &mut Voice, key: i32| {
        v.note(key, true);
        for _ in 0..(0.1 * RATE) as usize {
            v.tick();
        }
        let at = v.probe().0;
        v.note(key, false);
        for _ in 0..480 {
            v.tick();
        }
        at
    };
    // Where the two notes stand, GLIDE off.
    let (end, start) = (settle(&mut v, to), settle(&mut v, from));
    let near = (end - start).abs() / f64::from((to - from).abs()) * 0.3;
    v.panel = Panel {
        quality,
        glide,
        glide_on: true,
        ..Panel::default()
    };
    v.note(to, true);
    let mut late = 0;
    let n = (1.2 * RATE) as usize;
    for i in 0..n {
        v.tick();
        if (v.probe().0 - end).abs() > near {
            late = i;
        }
    }
    assert!(late < n - 1, "{from} to {to}: the slide did not finish");
    late as f64 / RATE
}

#[test]
fn glide_takes_as_long_beyond_the_keys_as_on_them() {
    for quality in [Quality::HighFidelity] {
        for glide in [0.22, 0.5] {
            for falling in [false, true] {
                let time = |low: i32| {
                    let (a, b) = if falling {
                        (low + 12, low)
                    } else {
                        (low, low + 12)
                    };
                    slide(quality, glide, a, b)
                };
                let on = time(60);
                for low in [24, 35, 78, 90] {
                    let t = time(low);
                    eprintln!(
                        "{quality:?} GLIDE {glide}, falling {falling}, from {low}: {:.1} ms (on the keys {:.1})",
                        t * 1e3,
                        on * 1e3
                    );
                    assert!(
                        (t - on).abs() < 0.4 * on,
                        "{quality:?} GLIDE {glide}, falling {falling}, octave from {low}: {:.1} ms, on the keys {:.1} ms",
                        t * 1e3,
                        on * 1e3
                    );
                }
            }
        }
    }
}
