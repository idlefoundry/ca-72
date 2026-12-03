//! CA-72 CPU and render comparison at 48 kHz and 128 frames.
//!
//! Run with `cargo test --release -p ca72-plugin --test ultra_rt -- --ignored --nocapture`.
//! Set CA72_QUALITY to ultra, hi or lo, CA72_VOICES to 1 or 10, and CA72_WORKERS to
//! the worker count (0 measures the audio thread alone). CA72_CAPTURE points at a
//! directory for interleaved little-endian stereo f32s from the stress cases.
//! Build with `--features ca72/profile` to print the circuit's per-stage timings.

#![cfg(not(feature = "assert_process_allocs"))]
#![allow(unsafe_code, clippy::unwrap_used)]

use ca72::tuning::Range;
use ca72::vcf::FilterMode;
use ca72_plugin::engine::{
    Controls, Engine, Event, set_budget_for_measurement, set_split_for_measurement,
};
use std::alloc::{GlobalAlloc, Layout, System};
use std::io::{BufWriter, Write};
use std::sync::Mutex;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering::Relaxed};
use std::time::{Duration, Instant};

const RATE: f64 = 48_000.0;
const FRAMES: usize = 128;
const KEYS: [u8; 10] = [0, 7, 12, 16, 19, 24, 28, 31, 34, 36];
const ROOTS: [u8; 8] = [45, 41, 43, 48, 40, 45, 50, 43];

struct Counting;
static ARMED: AtomicBool = AtomicBool::new(false);
static ALLOCS: AtomicUsize = AtomicUsize::new(0);

static FIRST: Mutex<Option<std::backtrace::Backtrace>> = Mutex::new(None);

fn count_alloc() {
    if ARMED.load(Relaxed) && ALLOCS.fetch_add(1, Relaxed) == 0 {
        ARMED.store(false, Relaxed);
        *FIRST.lock().unwrap() = Some(std::backtrace::Backtrace::force_capture());
        ARMED.store(true, Relaxed);
    }
}

// SAFETY: Each method passes its arguments and contract through to System.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        count_alloc();
        // SAFETY: The caller supplied a valid layout for System.
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        // SAFETY: The pointer and layout are from the underlying allocator.
        unsafe { System.dealloc(ptr, layout) }
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        count_alloc();
        // SAFETY: The pointer and layout are from System, and size is valid.
        unsafe { System.realloc(ptr, layout, size) }
    }
}

#[global_allocator]
static ALLOCATOR: Counting = Counting;

fn env(name: &str, default: usize) -> usize {
    std::env::var(name).map_or(default, |n| n.parse().unwrap())
}

fn controls(quality: &str, voices: usize) -> Controls {
    let mut c = Controls {
        poly: voices != 1,
        voices,
        entropy: 0.5,
        spread: 0.7,
        ultra: quality == "ultra",
        potato: quality == "lo",
        ..Controls::default()
    };
    c.panel.osc[1].on = true;
    c.panel.osc[1].freq = 0.52;
    c.panel.osc[2].on = true;
    c.panel.osc[2].range = Range::Lo;
    c.panel.filter_mod = true;
    c.panel.mod_wheel = 0.4;
    c.panel.glide_on = true;
    c.panel.glide = 0.15;
    c.panel.emphasis = 0.5;
    c
}

#[derive(Clone, Copy, Debug)]
enum Patch {
    Chords,
    SelfOscillation,
    Feedback,
    FmDrive,
    ShapeSweep,
}

fn run(
    quality: &str,
    voices: usize,
    workers: usize,
    patch: Patch,
    blocks: usize,
    warm: usize,
    capture: Option<&std::path::Path>,
) {
    let mut c = controls(quality, voices);
    match patch {
        Patch::SelfOscillation => {
            c.panel.osc.iter_mut().for_each(|osc| osc.on = false);
            c.panel.filter_mod = false;
            c.panel.emphasis = 1.0;
        }
        Patch::Feedback => {
            c.panel.ext_on = true;
            c.panel.ext_volume = 0.9;
            c.feedback = 0.6;
        }
        Patch::FmDrive | Patch::ShapeSweep => {
            c.panel.osc_mod = true;
            c.panel.mod_wheel = 0.75;
            c.panel.emphasis = 0.78;
            c.drive = 14.0;
        }
        Patch::Chords => {}
    }
    let mut engine = Engine::new();
    engine.set(&c);
    engine.prepare(RATE, 73);
    let actual_workers = engine.start_workers(workers, None);
    assert_eq!(actual_workers, workers);
    // Thread startup happens off the audio thread. Let newly spawned workers
    // finish setting up their runtime before the first counted callback.
    if actual_workers > 0 {
        std::thread::sleep(Duration::from_millis(30));
    }
    let mut samples = Vec::with_capacity(capture.map_or(0, |_| blocks * FRAMES));
    let mut durations = Vec::with_capacity(blocks - warm);
    let mut held = [0; 10];
    let modes = [
        FilterMode::Lo,
        FilterMode::Hi,
        FilterMode::Band,
        FilterMode::High,
        FilterMode::Notch,
    ];
    let (mut left, mut right) = ([0.0; FRAMES], [0.0; FRAMES]);
    let mut peak = 0.0f32;
    ca72::prof::take();
    ALLOCS.store(0, Relaxed);
    for block in 0..blocks {
        let start = Instant::now();
        ARMED.store(true, Relaxed);
        if block % 192 == 168 {
            for &key in &held[..voices] {
                engine.event(Event::Note { key, on: false });
            }
        }
        if block.is_multiple_of(192) {
            let root = ROOTS[block / 192 % ROOTS.len()];
            for (key, offset) in held.iter_mut().zip(KEYS).take(voices) {
                *key = root + offset;
                engine.event(Event::Note {
                    key: *key,
                    on: true,
                });
            }
        }
        c.panel.cutoff =
            0.5 + 0.2 * (block as f64 * FRAMES as f64 * std::f64::consts::TAU / RATE).sin();
        if matches!(patch, Patch::ShapeSweep) {
            let shape = block * 20 / blocks;
            c.panel.filter_mode = modes[shape / 4];
            c.panel.filter_poles = 1 + (shape % 4) as u8;
        }
        engine.set(&c);
        engine.render(&[], &mut left, &mut right);
        engine.end_block(FRAMES);
        ARMED.store(false, Relaxed);
        if block >= warm {
            durations.push(start.elapsed().as_secs_f64());
        }
        for (&l, &r) in left.iter().zip(&right) {
            assert!(l.is_finite() && r.is_finite());
            peak = peak.max(l.abs()).max(r.abs());
            if capture.is_some() {
                samples.push([l, r]);
            }
        }
    }
    let allocs = ALLOCS.load(Relaxed);
    let silent_runs = engine.silent_runs();
    let profile = ca72::prof::take();
    let mean = durations.iter().sum::<f64>() / durations.len() as f64;
    durations.sort_by(f64::total_cmp);
    let p99 = durations[(durations.len() - 1) * 99 / 100];
    let rt = 100.0 * RATE / FRAMES as f64;
    println!(
        "quality={quality} patch={patch:?} voices={voices} workers={actual_workers} blocks={blocks} mean_rt_pct={:.6} p99_rt_pct={:.6} allocs={allocs} silent_runs={silent_runs} peak={peak}",
        mean * rt,
        p99 * rt
    );
    for (name, nanos) in ca72::prof::NAMES.iter().zip(profile) {
        if nanos > 0 {
            println!(
                "{name:20} {:.3} ms",
                Duration::from_nanos(nanos).as_secs_f64() * 1000.0
            );
        }
    }
    assert_eq!(allocs, 0, "{:?}", FIRST.lock().unwrap().take());
    assert_eq!(silent_runs, 0);
    assert!(peak > 1e-4, "inaudible {patch:?}");
    if let Some(dir) = capture {
        let path = dir.join(format!("{quality}-{voices}-{patch:?}.f32"));
        let mut file = BufWriter::new(std::fs::File::create(path).unwrap());
        for frame in samples {
            for channel in frame {
                file.write_all(&channel.to_le_bytes()).unwrap();
            }
        }
        file.flush().unwrap();
    }
}

#[test]
#[ignore = "manual real-time benchmark and render comparison"]
fn ultra_rt() {
    let quality = std::env::var("CA72_QUALITY").unwrap_or_else(|_| "ultra".to_owned());
    assert!(matches!(quality.as_str(), "ultra" | "hi" | "lo"));
    let voices = env("CA72_VOICES", 10);
    assert!(matches!(voices, 1 | 10));
    let workers = env("CA72_WORKERS", 0);
    set_budget_for_measurement(workers.max(1));
    set_split_for_measurement(Some(0));
    let capture = std::env::var_os("CA72_CAPTURE").map(std::path::PathBuf::from);
    let blocks = env("CA72_BLOCKS", 1125);
    assert!(blocks > 375);
    run(
        &quality,
        voices,
        workers,
        Patch::Chords,
        blocks,
        375,
        capture.as_deref(),
    );
    if let Some(path) = capture.as_deref() {
        for patch in [
            Patch::SelfOscillation,
            Patch::Feedback,
            Patch::FmDrive,
            Patch::ShapeSweep,
        ] {
            run(&quality, voices, workers, patch, blocks, 375, Some(path));
        }
    }
}
