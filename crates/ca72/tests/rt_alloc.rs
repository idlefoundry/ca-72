//! The voice allocates nothing once built (DESIGN 9.2): notes, a moving cutoff and a moving
//! noise volume (which rebuilds the noise model) through thousands of samples, then the
//! external input driven, GLIDE, the keyboard's control switches and every rear jack
//! plugged (which move the nodal solver's pivots, so it records its eliminations again),
//! counted by a global allocator. A failure names where the first allocation came from.

#![allow(unsafe_code, clippy::unwrap_used)]

use ca72::voice::{Jacks, Quality, Voice};
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

struct Counting;
static ARMED: AtomicBool = AtomicBool::new(false);
static COUNT: AtomicUsize = AtomicUsize::new(0);
static FIRST: std::sync::Mutex<Option<String>> = std::sync::Mutex::new(None);
/// The counters are global: one test at a time.
static SERIAL: std::sync::Mutex<()> = std::sync::Mutex::new(());
/// Whether only the threads marked `HERE` count (the one-thread test: meanwhile the test
/// harness's own thread may print the other test's result, which allocates; history.md,
/// "The worker locks").
static ONLY_HERE: AtomicBool = AtomicBool::new(false);
thread_local! {
    static HERE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) };
}

// SAFETY: forwards to the system allocator; only counts (and records a backtrace) while armed.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let counted = !ONLY_HERE.load(Ordering::SeqCst) || HERE.with(std::cell::Cell::get);
        if counted && ARMED.swap(false, Ordering::SeqCst) {
            COUNT.fetch_add(1, Ordering::SeqCst);
            let bt = std::backtrace::Backtrace::force_capture().to_string();
            if let Ok(mut f) = FIRST.lock() {
                f.get_or_insert(bt);
            }
            ARMED.store(true, Ordering::SeqCst);
        }
        // SAFETY: the caller's contract is passed through.
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        // SAFETY: as above.
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static A: Counting = Counting;

#[test]
fn a_cloned_voice_can_play_and_release_the_full_midi_range_without_allocating() {
    let _serial = SERIAL.lock();
    HERE.with(|h| h.set(true));
    for rate in [44_100.0, 48_000.0, 96_000.0, 192_000.0] {
        let mut v = Voice::prototype(rate).boxed_clone();
        COUNT.store(0, Ordering::SeqCst);
        ONLY_HERE.store(true, Ordering::SeqCst);
        ARMED.store(true, Ordering::SeqCst);
        let mut gates = [false; 2];
        for (retrigger, gate) in [false, true].into_iter().zip(&mut gates) {
            v.panel.retrigger = retrigger;
            for note in 0..=127 {
                v.note(note, true);
            }
            std::hint::black_box(v.tick());
            *gate = v.trigger_closed();
            for note in 0..=127 {
                v.note(note, false);
            }
            for _ in 0..(0.02 * rate) as usize {
                std::hint::black_box(v.tick());
            }
        }
        ARMED.store(false, Ordering::SeqCst);
        ONLY_HERE.store(false, Ordering::SeqCst);
        let n = COUNT.load(Ordering::SeqCst);
        let first = FIRST.lock().ok().and_then(|mut f| f.take());
        assert_eq!(gates, [true, true], "{rate} Hz");
        assert!(
            v.slow_state().is_some(),
            "{rate} Hz: released voice stays active"
        );
        assert_eq!(
            n, 0,
            "{rate} Hz: cloned voice allocated {n} times; the first:\n{first:?}"
        );
    }
}

#[test]
fn the_voice_does_not_allocate_while_it_plays() {
    let _serial = SERIAL.lock();
    COUNT.store(0, Ordering::SeqCst);
    // Built as the plug-in builds it: a copy of the rate's prototype.
    let mut v = Voice::prototype(48_000.0);
    let mut chord: Vec<_> = (0..6).map(|_| Voice::prototype(48_000.0)).collect();
    // Counted from the copy's first sample, as a host plays it (its first step records
    // the solvers' eliminations for a step afresh: that must not allocate either), on this
    // thread only.
    HERE.with(|h| h.set(true));
    ONLY_HERE.store(true, Ordering::SeqCst);
    ARMED.store(true, Ordering::SeqCst);
    for i in 0..48_000usize {
        if i % 4800 == 0 {
            v.note(45 + (i / 4800) as i32 % 12, true);
        }
        if i % 4800 == 3000 {
            v.note(45 + (i / 4800) as i32 % 12, false);
        }
        v.panel.cutoff = 0.5 + 0.3 * ((i as f64) * 1e-4).sin();
        v.panel.noise_volume = 0.5 + 0.3 * ((i as f64) * 3e-4).sin();
        v.tick();
    }
    // Everything moving at once: the external input driven hard, GLIDE, the keyboard's
    // control switches, the rear jacks.
    v.panel.ext_on = true;
    v.panel.ext_volume = 1.0;
    v.panel.glide_on = true;
    v.panel.glide = 0.4;
    let tau = 2.0 * std::f64::consts::PI;
    for i in 0..48_000usize {
        let t = i as f64 / 48_000.0;
        if i % 2400 == 0 {
            v.note(41 + (i / 2400 * 7) as i32 % 44, true);
        }
        if i % 2400 == 1800 {
            v.note(41 + (i / 2400 * 7) as i32 % 44, false);
        }
        if i % 4000 == 0 {
            v.panel.keyboard_control_1 = !v.panel.keyboard_control_1;
            v.panel.glide_on = !v.panel.glide_on;
        }
        v.tick_jacks(&Jacks {
            ext: 0.9 * (tau * 220.0 * t).sin(),
            osc: Some(0.25 * (tau * 110.0 * t).sin()),
            filter: Some(3.0 * (tau * 0.7 * t).sin()),
            loudness: Some(4.0 + 4.0 * (tau * 5.0 * t).sin()),
            s_trig: t.rem_euclid(0.35) < 0.005,
            // The plug-in's ENTROPY moving too.
            detune: [3.0 * (tau * 0.3 * t).sin(), -2.0, 1.5],
            cutoff: 0.03 * (tau * 0.2 * t).sin(),
            timed: [None; 3],
            // And the plug-in's LFOs' glides (decisions.md R-LFO-STRESS).
            swept: ca72::voice::Swept {
                cutoff: 0.02 * (tau * 9.0 * t).sin(),
                tune: 0.05 * (tau * 9.0 * t).sin(),
                freq: [0.01, -0.01],
            },
        });
    }
    // First-use fixed selector and continuously modulated pulse widths use only
    // constructor-prepared reductions in all circuit quality paths.
    for q in [
        Quality::NoCompromises,
        Quality::HighFidelity,
        Quality::Potato,
    ] {
        v.panel.quality = q;
        for i in 0..4800 {
            for n in 0..3 {
                v.panel.osc[n].waveform = match (i / 400 + n) % 3 {
                    0 => ca72::voice::Waveform::Square,
                    1 => ca72::voice::Waveform::WideRectangle,
                    _ => ca72::voice::Waveform::NarrowRectangle,
                };
                v.panel.shape[n].continuous = i % 1200 >= 600;
                v.panel.shape[n].at = 3.0 + 2.4 * (0.5 + 0.5 * (i as f64 * 0.001 + n as f64).sin());
                v.panel.shape[n].modulated = i % 2 == 0;
            }
            v.panel.mod_wheel = 0.8;
            v.tick();
        }
    }
    // HI's filter stays oversampled as EMPHASIS crosses the regeneration region.
    v.panel.quality = Quality::Potato;
    for i in 0..4800 {
        v.panel.emphasis = if i % 256 < 128 { 0.7 } else { 1.0 };
        v.tick();
    }
    // Six distinct notes, three active pairs. Count the first callback
    // too, including the move from one quality to the other.
    for (i, v) in chord.iter_mut().enumerate() {
        v.set_seed(7 + i as u64);
        v.note(43 + 5 * i as i32, true);
        v.panel.osc[1].on = true;
        v.panel.osc[2].on = true;
    }
    let j = Jacks::default();
    for q in [Quality::Potato, Quality::HighFidelity, Quality::Potato] {
        for v in &mut chord {
            v.panel.quality = q;
        }
        for pair in chord.chunks_exact_mut(2) {
            let [a, b] = pair else { unreachable!() };
            assert!(a.pairs() && b.pairs());
            for i in 0..1024 {
                a.panel.cutoff = f64::from(i) / 1024.;
                b.panel.emphasis = 1.;
                let ha = a.before_filter(&j);
                let hb = b.before_filter(&j);
                let (fa, fb) = Voice::filter_pair(a, &ha, b, &hb);
                std::hint::black_box((a.after_filter(&ha, fa), b.after_filter(&hb, fb)));
            }
        }
    }
    ARMED.store(false, Ordering::SeqCst);
    ONLY_HERE.store(false, Ordering::SeqCst);
    let n = COUNT.load(Ordering::SeqCst);
    let first = FIRST
        .lock()
        .ok()
        .and_then(|f| f.clone())
        .unwrap_or_default();
    assert_eq!(
        n, 0,
        "the voice allocated {n} times while playing; the first:\n{first}"
    );
}

/// The same on its threads (its workers' parts moved into them, its pieces processed a block
/// at a time).
#[test]
fn the_voice_on_threads_does_not_allocate_while_it_plays() {
    use ca72::threaded::Threaded;
    let _serial = SERIAL.lock();
    let mut v = Threaded::new(Voice::prototype(48_000.0), || {}).unwrap();
    // The workers' own start (the thread's name registered by std) before counting: played
    // live they are audio threads only from their first pass.
    std::thread::sleep(std::time::Duration::from_millis(200));
    v.panel.ext_on = true;
    v.panel.ext_volume = 1.0;
    v.panel.glide = 0.4;
    let tau = 2.0 * std::f64::consts::PI;
    COUNT.store(0, Ordering::SeqCst);
    ARMED.store(true, Ordering::SeqCst);
    let mut at = 0usize;
    let mut sink = 0.0;
    while at < 96_000 {
        if at % 2400 < 128 {
            v.note(41 + (at / 2400 * 7) as i32 % 44, true);
        }
        if at % 2400 >= 1800 && at % 2400 < 1928 {
            v.note(41 + (at / 2400 * 7) as i32 % 44, false);
        }
        if at % 4000 < 128 {
            v.panel.keyboard_control_1 = !v.panel.keyboard_control_1;
            v.panel.glide_on = !v.panel.glide_on;
        }
        v.process(
            128,
            |i| {
                let t = (at + i) as f64 / 48_000.0;
                Jacks {
                    ext: 0.9 * (tau * 220.0 * t).sin(),
                    osc: Some(0.25 * (tau * 110.0 * t).sin()),
                    filter: Some(3.0 * (tau * 0.7 * t).sin()),
                    loudness: Some(4.0 + 4.0 * (tau * 5.0 * t).sin()),
                    s_trig: t.rem_euclid(0.35) < 0.005,
                    detune: [3.0 * (tau * 0.3 * t).sin(), -2.0, 1.5],
                    cutoff: 0.03 * (tau * 0.2 * t).sin(),
                    timed: [None; 3],
                    swept: ca72::voice::Swept {
                        cutoff: 0.02 * (tau * 9.0 * t).sin(),
                        tune: 0.05 * (tau * 9.0 * t).sin(),
                        freq: [0.01, -0.01],
                    },
                }
            },
            |_, y| sink += y,
        );
        at += 128;
    }
    ARMED.store(false, Ordering::SeqCst);
    std::hint::black_box(sink);
    let n = COUNT.load(Ordering::SeqCst);
    let first = FIRST
        .lock()
        .ok()
        .and_then(|f| f.clone())
        .unwrap_or_default();
    assert_eq!(
        n, 0,
        "the voice on threads allocated {n} times while playing; the first:\n{first}"
    );
}
