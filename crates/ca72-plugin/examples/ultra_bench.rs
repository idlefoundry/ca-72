//! Deterministic single-core throughput and null verification for ca72.

/// Allocations, frees and bytes asked for while a real-time section is armed.
#[allow(unsafe_code)]
mod audit {
    #[cfg(not(feature = "assert_process_allocs"))]
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};

    static ARMED: AtomicBool = AtomicBool::new(false);
    static ALLOCS: AtomicU64 = AtomicU64::new(0);
    static FREES: AtomicU64 = AtomicU64::new(0);
    static BYTES: AtomicU64 = AtomicU64::new(0);

    #[derive(Debug)]
    #[cfg(not(feature = "assert_process_allocs"))]
    pub struct Allocator;

    // SAFETY: Every operation forwards the caller's arguments to System.
    #[cfg(not(feature = "assert_process_allocs"))]
    unsafe impl GlobalAlloc for Allocator {
        unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
            if ARMED.load(Ordering::Relaxed) {
                ALLOCS.fetch_add(1, Ordering::Relaxed);
                BYTES.fetch_add(layout.size() as u64, Ordering::Relaxed);
            }
            // SAFETY: The caller supplies a valid GlobalAlloc layout.
            unsafe { System.alloc(layout) }
        }
        unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
            if ARMED.load(Ordering::Relaxed) {
                FREES.fetch_add(1, Ordering::Relaxed);
            }
            // SAFETY: The caller supplies the pointer and layout of the System allocation.
            unsafe { System.dealloc(ptr, layout) }
        }
        unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {
            if ARMED.load(Ordering::Relaxed) {
                ALLOCS.fetch_add(1, Ordering::Relaxed);
                BYTES.fetch_add(size as u64, Ordering::Relaxed);
            }
            // SAFETY: The caller preserves GlobalAlloc's pointer, layout and size contract.
            unsafe { System.realloc(ptr, layout, size) }
        }
    }

    /// A real-time section: counted from here until it is dropped.
    #[derive(Debug)]
    pub struct Section;

    impl Section {
        pub fn enter() -> Section {
            ARMED.store(true, Ordering::SeqCst);
            Section
        }
    }

    impl Drop for Section {
        fn drop(&mut self) {
            ARMED.store(false, Ordering::SeqCst);
        }
    }

    /// `[allocations, frees, bytes]` over every section so far.
    pub fn totals() -> [u64; 3] {
        [
            ALLOCS.load(Ordering::SeqCst),
            FREES.load(Ordering::SeqCst),
            BYTES.load(Ordering::SeqCst),
        ]
    }
}

// With this feature enabled, nih_plug supplies the global allocator.
#[cfg(not(feature = "assert_process_allocs"))]
#[global_allocator]
static ALLOCATOR: audit::Allocator = audit::Allocator;

/// The whole process on logical core 0, at high (not real-time) priority.
#[cfg(windows)]
#[allow(unsafe_code)]
mod pin {
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetCurrentProcess() -> isize;
        fn SetProcessAffinityMask(process: isize, mask: usize) -> i32;
        fn GetProcessAffinityMask(process: isize, mask: *mut usize, system: *mut usize) -> i32;
        fn SetPriorityClass(process: isize, class: u32) -> i32;
    }
    const HIGH_PRIORITY_CLASS: u32 = 0x80;

    /// Pins to core 0 and reads the mask back.
    pub fn core0() -> Result<usize, String> {
        let (mut mask, mut system) = (0usize, 0usize);
        // SAFETY: The process pseudo-handle is valid and both output pointers refer to live integers.
        let ok = unsafe {
            let p = GetCurrentProcess();
            SetProcessAffinityMask(p, 1) != 0
                && GetProcessAffinityMask(p, &mut mask, &mut system) != 0
                && SetPriorityClass(p, HIGH_PRIORITY_CLASS) != 0
        };
        if ok && mask == 1 {
            Ok(mask)
        } else {
            Err(format!("could not pin to core 0 (mask {mask:#x})"))
        }
    }
}

#[cfg(target_os = "linux")]
#[allow(unsafe_code)]
mod pin {
    use std::ffi::c_int;

    unsafe extern "C" {
        fn sched_setaffinity(pid: c_int, size: usize, mask: *const usize) -> c_int;
        fn sched_getaffinity(pid: c_int, size: usize, mask: *mut usize) -> c_int;
    }

    /// Pin to logical core 0 and read back the mask for this thread.
    pub fn core0() -> Result<usize, String> {
        let mut mask = [0usize; 128 / size_of::<usize>()];
        let size = size_of_val(&mask);
        mask[0] = 1;
        // SAFETY: pid 0 denotes the calling thread. Both calls receive aligned buffers
        // of their exact byte length and write at most that length.
        let success = unsafe {
            sched_setaffinity(0, size, mask.as_ptr()) == 0
                && sched_getaffinity(0, size, mask.as_mut_ptr()) == 0
        };
        if success && mask[0] == 1 && mask[1..].iter().all(|&word| word == 0) {
            Ok(1)
        } else {
            Err("could not verify affinity to core 0 alone".into())
        }
    }
}

#[cfg(not(any(windows, target_os = "linux")))]
mod pin {
    pub fn core0() -> Result<usize, String> {
        Err("pinning to core 0 is written for Windows and Linux only".into())
    }
}

// These cases exercise the plug-in engine with all voices on the caller's thread,
// plus the circuit's public entry points on their first sample and after live edits.
use ca72::vcf::{FilterMode, Vcf, table_hermite};
use ca72::voice::{Jacks, ModDirection, Panel, Quality, Voice, Waveform};
use ca72_plugin::Ca72;
use ca72_plugin::engine::{Controls, Engine, Event};
use ca72_plugin::params::Ca72Params;
use ca72_plugin::smooth::Smooth;
use nih_plug::context::process::TestProcessContext;
use nih_plug::prelude::{Param, Params, ProcessMode};
use std::hint::black_box;
use std::sync::Arc;
use std::time::{Duration, Instant};

const RATES: [f64; 3] = [44_100.0, 48_000.0, 96_000.0];
const BLOCK: usize = 512;
const ODD: [usize; 7] = [1, 3, 7, 13, 65, 129, 513];
const TRIALS: usize = 5;
const BENCH_CASES: [Scenario; 3] = [Scenario::Saw, Scenario::Chord, Scenario::Hot];

#[derive(Clone, Copy, PartialEq, Eq)]
enum Scenario {
    Saw,
    Chord,
    Hot,
    Switch,
    Fm,
    Cold,
    Settle,
}

impl Scenario {
    fn name(self) -> &'static str {
        match self {
            Self::Saw => "mono_saw",
            Self::Chord => "poly_chord_stealing",
            Self::Hot => "hot_resonance",
            Self::Switch => "live_switch_odd_blocks",
            Self::Fm => "audio_rate_fm_pwm",
            Self::Cold => "cold_public_dsp",
            Self::Settle => "host_smoother_settle",
        }
    }
}

const CASES: [Scenario; 7] = [
    Scenario::Saw,
    Scenario::Chord,
    Scenario::Hot,
    Scenario::Switch,
    Scenario::Fm,
    Scenario::Cold,
    Scenario::Settle,
];

fn engine(scenario: Scenario, rate: f64, timing: bool) -> (Vec<f64>, Duration) {
    let mut controls = Controls {
        ultra: true,
        poly: matches!(scenario, Scenario::Chord | Scenario::Switch),
        voices: 7,
        spread: 0.65,
        ..Controls::default()
    };
    if scenario == Scenario::Hot {
        controls.drive = 18.0;
        controls.panel.emphasis = 1.0;
        controls.panel.osc[1].on = true;
        controls.panel.osc[2].on = true;
    }
    if scenario == Scenario::Switch {
        controls.panel.ext_on = true;
        controls.panel.ext_volume = 0.6;
    }
    let mut engine = Engine::new();
    engine.set(&controls);
    engine.prepare(rate, 0x2a3d);
    assert_eq!(engine.workers(), 0);
    engine.never_sleep(true);
    let len = if timing { 12 * BLOCK } else { 8192 };
    let input: Vec<f32> = (0..len)
        .map(|i| (0.7 * libm::sin(i as f64 * 1237.0 * std::f64::consts::TAU / rate)) as f32)
        .collect();
    let (mut left, mut right) = (vec![0.0; len], vec![0.0; len]);
    let mut spent = Duration::ZERO;
    let blocks = if scenario == Scenario::Switch {
        &ODD[..]
    } else {
        &[BLOCK]
    };
    ca72::prof::take();
    let mut from = 0;
    for block in blocks.iter().cycle() {
        if from == len {
            break;
        }
        let end = (from + block).min(len);
        let rt = audit::Section::enter();
        let start = Instant::now();
        let mut i = from;
        while i < end {
            if i == 0 {
                engine.event(Event::Note { key: 47, on: true });
            }
            if controls.poly && i >= 107 && (i - 107).is_multiple_of(641) {
                let note = ((i - 107) / 641) as u8;
                engine.event(Event::Note {
                    key: 52 + note,
                    on: true,
                });
                engine.event(Event::Note {
                    key: 69 + note,
                    on: true,
                });
            }
            if scenario == Scenario::Hot && i.is_multiple_of(71) {
                let p = (i / 71 % 19) as f64 / 18.0;
                controls.panel.cutoff = 0.1 + 0.8 * p;
                controls.panel.emphasis = 0.7 + 0.3 * p;
                engine.set(&controls);
                engine.event(Event::PitchBend((2.0 * p - 1.0) as f32));
            }
            if scenario == Scenario::Switch && i.is_multiple_of(397) {
                let phase = i / 397;
                controls.panel.filter_mode = [
                    FilterMode::Lo,
                    FilterMode::Band,
                    FilterMode::High,
                    FilterMode::Notch,
                ][phase % 4];
                controls.panel.filter_poles = (phase % 4 + 1) as u8;
                controls.panel.noise_on = phase % 2 == 1;
                controls.panel.noise_volume = if phase % 3 == 1 { 0.6 } else { 0.0 };
                controls.panel.ext_on = phase % 3 != 1;
                controls.panel.ext_volume = if phase % 5 == 2 { 0.0 } else { 0.6 };
                controls.power = phase % 7 != 3;
                controls.ultra = phase % 6 != 4;
                engine.set(&controls);
            }
            let mut to = end;
            if controls.poly {
                to = to.min(if i < 107 {
                    107
                } else {
                    i + 641 - (i - 107) % 641
                });
            }
            if scenario == Scenario::Hot {
                to = to.min(i + 71 - i % 71);
            }
            if scenario == Scenario::Switch {
                to = to.min(i + 397 - i % 397);
            }
            let ext = if scenario == Scenario::Switch {
                &input[i..to]
            } else {
                &[]
            };
            engine.render(ext, &mut left[i..to], &mut right[i..to]);
            i = to;
        }
        black_box(engine.end_block(end - from));
        spent += start.elapsed();
        drop(rt);
        from = end;
    }
    assert!(!engine.render_faulted(), "caller-thread rendering faulted");
    (
        left.into_iter()
            .zip(right)
            .flat_map(|(l, r)| [f64::from(l), f64::from(r)])
            .collect(),
        spent,
    )
}

fn fm(rate: f64) -> Vec<f64> {
    let mut panel = Panel {
        quality: Quality::HighFidelity,
        emphasis: 1.0,
        ext_on: true,
        ext_volume: 0.4,
        ..Panel::default()
    };
    panel.osc[0].waveform = Waveform::Square;
    panel.osc[1].on = true;
    panel.shape[0].continuous = true;
    panel.shape[0].modulated = true;
    panel.shape[0].direction = ModDirection::Onward;
    let mut voice = Voice::new(rate, panel);
    voice.set_seed(0xc501);
    let mut output = vec![0.0; 4096];
    let rt = audit::Section::enter();
    voice.set_drive(libm::pow(10.0, 18.0 / 20.0));
    voice.note(50, true);
    for (i, sample) in output.iter_mut().enumerate() {
        let t = i as f64 * std::f64::consts::TAU / rate;
        voice.panel.shape[0].at = 0.7 * libm::sin(319.0 * t);
        voice.panel.cutoff = 0.5 + 0.45 * libm::sin(81.0 * t);
        voice.panel.emphasis = 0.95 + 0.05 * libm::sin(37.0 * t);
        voice.panel.pitch_wheel = libm::sin(211.0 * t);
        *sample = voice.tick_jacks(&Jacks {
            ext: 0.5 * libm::sin(997.0 * t),
            osc: Some(0.75 * libm::sin(733.0 * t)),
            filter: Some(0.85 * libm::sin(511.0 * t)),
            ..Jacks::default()
        });
    }
    drop(rt);
    output
}

fn cold(rate: f64) -> Vec<f64> {
    // Construction and explicit preparation are allowed to allocate. The first unstruck
    // sample, first use of each oversampling factor and later caller mutations may not.
    let mut a = Vcf::new(rate, 4);
    let mut b = Vcf::new(rate * 1.125, 2);
    a.prepare(2);
    a.set_quality(Quality::HighFidelity);
    b.set_quality(Quality::HighFidelity);
    let mut table = [0.0, 0.2, 0.4, 0.7, 1.0];
    let mut output = vec![0.0; 4 * 2304];
    let rt = audit::Section::enter();
    for (i, row) in output.chunks_exact_mut(4).enumerate() {
        if i == 811 {
            a.set_oversample(2);
            a.set_shape(FilterMode::Notch, 3);
            table[2] = 0.41;
        }
        if i == 1373 {
            a.celsius += 2.0;
            a.circuit.r14 *= 0.71;
            a.prewarp_hz = 0.0;
            a.set_oversample(4);
            b.set_shape(FilterMode::High, 2);
        }
        let t = i as f64 * std::f64::consts::TAU / rate;
        let input = if i < 121 {
            0.0
        } else {
            3e-5 * libm::sin(1459.0 * t)
        };
        let bias = 5e-6 + 1e-6 * libm::sin(59.0 * t);
        let (x, y) = Vcf::tick_pair(&mut a, &mut b, (input, 1e-5, bias), (-input, 2e-5, bias));
        let (value, slope) = table_hermite(&table, -1.0, 0.5, libm::sin(t * 227.0));
        row.copy_from_slice(&[x, y, value, slope]);
    }
    drop(rt);
    output
}

fn settle(rate: f64) -> Vec<f64> {
    let params = Arc::new(Ca72Params::default());
    let host = TestProcessContext::<Ca72>::new(
        Arc::clone(&params) as Arc<dyn Params>,
        rate as f32,
        ProcessMode::Realtime,
    );
    let param = &params.cutoff;
    let mut smooth = Smooth::default();
    smooth.prepare(rate, 513, &params);
    let mut samples = vec![0.0; 1024];
    let rt = audit::Section::enter();
    for (i, sample) in samples.iter_mut().enumerate() {
        if i == 13 || i == 23 || i == 29 {
            let value = if i == 23 { -2.0 } else { 4.0 };
            assert!(host.automate(param.as_ptr(), param.preview_normalized(value)));
            smooth.follow(&params);
        }
        smooth.advance(ODD[i % 5]);
        *sample = f64::from(smooth.value(param));
    }
    assert!(!smooth.moving());
    assert_eq!(smooth.value(param).to_bits(), param.value().to_bits());
    drop(rt);
    samples
}

fn render(scenario: Scenario, rate: f64) -> Vec<f64> {
    match scenario {
        Scenario::Fm => fm(rate),
        Scenario::Cold => cold(rate),
        Scenario::Settle => settle(rate),
        _ => engine(scenario, rate, false).0,
    }
}

fn profile() -> Result<(), String> {
    for scenario in BENCH_CASES {
        let (_, time) = engine(scenario, 48_000.0, true);
        let totals = ca72::prof::take();
        if totals.iter().all(|&n| n == 0) {
            return Err("profile needs cargo build with --features ca72/profile".into());
        }
        println!(
            "PROFILE case={} render_ms={:.3}",
            scenario.name(),
            time.as_secs_f64() * 1e3
        );
        for (part, nanos) in ca72::prof::NAMES.iter().zip(totals) {
            println!("{part}\t{:.3} ms", nanos as f64 / 1e6);
        }
    }
    Ok(())
}

fn golden_stem(dir: &std::path::Path, scenario: Scenario, rate: f64) -> std::path::PathBuf {
    dir.join(format!("{}_{}", scenario.name(), rate as u32))
}

fn checked_render(scenario: Scenario, rate: f64) -> Result<Vec<f64>, String> {
    let samples = render(scenario, rate);
    if samples.is_empty()
        || samples
            .iter()
            .any(|&x| !x.is_finite() || !(x as f32).is_finite())
    {
        return Err(format!(
            "{} at {rate}: empty or nonfinite output",
            scenario.name()
        ));
    }
    Ok(samples)
}

fn capture(dir: &std::path::Path) -> Result<(), String> {
    std::fs::create_dir_all(dir).map_err(|e| e.to_string())?;
    for scenario in CASES {
        for rate in RATES {
            let samples = checked_render(scenario, rate)?;
            let stem = golden_stem(dir, scenario, rate);
            let audio: Vec<u8> = samples
                .iter()
                .flat_map(|&x| (x as f32).to_le_bytes())
                .collect();
            let subnormal: Vec<u8> = samples
                .iter()
                .map(|&x| u8::from(x.is_subnormal() || (x as f32).is_subnormal()))
                .collect();
            std::fs::write(stem.with_extension("f32"), audio).map_err(|e| e.to_string())?;
            std::fs::write(stem.with_extension("subnormal"), subnormal)
                .map_err(|e| e.to_string())?;
            println!(
                "CAPTURE case={} rate={rate} samples={}",
                scenario.name(),
                samples.len()
            );
        }
    }
    rt_gate("CAPTURE_ALLOC")
}

fn db(amplitude: f64) -> f64 {
    20.0 * amplitude.log10()
}

fn verify(dir: &std::path::Path) -> Result<(), String> {
    let mut worst = [f64::NEG_INFINITY; 4];
    let (mut bit_exact, mut new_subnormal) = (0, 0);
    for scenario in CASES {
        for rate in RATES {
            let stem = golden_stem(dir, scenario, rate);
            let audio = std::fs::read(stem.with_extension("f32")).map_err(|e| e.to_string())?;
            let subnormal =
                std::fs::read(stem.with_extension("subnormal")).map_err(|e| e.to_string())?;
            let samples = checked_render(scenario, rate)?;
            if audio.len() != samples.len() * 4 || subnormal.len() != samples.len() {
                return Err(format!(
                    "{} at {rate}: reference length mismatch",
                    scenario.name()
                ));
            }
            let mut equal = true;
            let mut new = 0;
            let (mut d2, mut g2, mut dp, mut gp) = (0.0, 0.0, 0.0_f64, 0.0_f64);
            for ((&out, pcm), &sub) in samples.iter().zip(audio.chunks_exact(4)).zip(&subnormal) {
                let reference = f32::from_le_bytes([pcm[0], pcm[1], pcm[2], pcm[3]]);
                if !reference.is_finite() || sub > 1 {
                    return Err(format!("{} at {rate}: invalid reference", scenario.name()));
                }
                let signal = out as f32;
                equal &= signal.to_bits() == reference.to_bits();
                new += usize::from(sub == 0 && (out.is_subnormal() || signal.is_subnormal()));
                let d = f64::from(signal) - f64::from(reference);
                let g = f64::from(reference);
                d2 += d * d;
                g2 += g * g;
                dp = dp.max(d.abs());
                gp = gp.max(g.abs());
            }
            let rms = (d2 / samples.len() as f64).sqrt();
            let reference_rms = (g2 / samples.len() as f64).sqrt();
            let figures = [
                db(rms),
                db(rms / reference_rms.max(1e-12)),
                db(dp),
                db(dp / gp.max(1e-12)),
            ];
            for (w, f) in worst.iter_mut().zip(figures) {
                *w = w.max(f);
            }
            bit_exact += usize::from(equal);
            new_subnormal += new;
            println!(
                "VERIFY case={} rate={rate} samples={} rms_abs_db={:.2} rms_rel_db={:.2} peak_abs_db={:.2} peak_rel_db={:.2} new_subnormal={new} f32_identical={equal}",
                scenario.name(),
                samples.len(),
                figures[0],
                figures[1],
                figures[2],
                figures[3],
            );
        }
    }
    let [allocs, frees, bytes] = audit::totals();
    let good = worst[0] < -110.0
        && worst[1] < -110.0
        && worst[2] < -100.0
        && worst[3] < -100.0
        && new_subnormal == 0
        && [allocs, frees, bytes] == [0; 3];
    let total = CASES.len() * RATES.len();
    let verdict = if good { "VERIFY_OK" } else { "VERIFY_FAIL" };
    println!(
        "VERIFY_SUMMARY worst_rms_abs_db={:.2} worst_rms_rel_db={:.2} worst_peak_db={:.2} worst_peak_rel_db={:.2} f32_identical={bit_exact}/{total} nonfinite=0 new_subnormal={new_subnormal} allocs={allocs} frees={frees} bytes={bytes} {verdict}",
        worst[0], worst[1], worst[2], worst[3],
    );
    if good {
        Ok(())
    } else {
        Err("a null or real-time gate failed".into())
    }
}

fn rt_gate(label: &str) -> Result<(), String> {
    let [allocs, frees, bytes] = audit::totals();
    println!("{label} allocs={allocs} frees={frees} bytes={bytes}");
    if [allocs, frees, bytes] == [0; 3] {
        Ok(())
    } else {
        Err("audio used the heap".into())
    }
}

fn bench() -> Result<(), String> {
    let cases = BENCH_CASES;
    let mut means = [0.0; 3];
    for (rate, mean) in RATES.into_iter().zip(&mut means) {
        let mut times = [[0.0; TRIALS]; 3];
        for trial in 0..=TRIALS {
            for (scenario, laps) in cases.into_iter().zip(&mut times) {
                let (samples, time) = engine(scenario, rate, true);
                let (sum, power) = samples
                    .iter()
                    .fold((0.0, 0.0), |(s, p), x| (s + x, p + x * x));
                if !power.is_finite() || power == 0.0 {
                    return Err(format!(
                        "{} at {rate}: nonfinite or silent benchmark",
                        scenario.name()
                    ));
                }
                black_box(sum);
                if trial > 0 {
                    laps[trial - 1] =
                        time.as_secs_f64() * 1e6 / (samples.len() / (2 * BLOCK)) as f64;
                }
            }
        }
        for (scenario, mut laps) in cases.into_iter().zip(times) {
            laps.sort_by(f64::total_cmp);
            let median = laps[TRIALS / 2];
            *mean += median / cases.len() as f64;
            println!(
                "BENCH case={} rate={rate} us_per_512={median:.3} min={:.3} max={:.3}",
                scenario.name(),
                laps[0],
                laps[TRIALS - 1]
            );
        }
        println!(
            "BENCH_RATE rate={rate} us_per_512={mean:.3} rt_cpu_pct={:.3}",
            *mean * rate / (BLOCK as f64 * 10_000.0)
        );
    }
    let [allocs, frees, bytes] = audit::totals();
    println!(
        "BENCH_SUMMARY mean_us_per_512={:.3} us_44100={:.3} us_48000={:.3} us_96000={:.3} allocs={allocs} frees={frees} bytes={bytes}",
        means.iter().sum::<f64>() / 3.0,
        means[0],
        means[1],
        means[2],
    );
    rt_gate("BENCH_ALLOC")
}

fn main() -> Result<(), String> {
    if cfg!(feature = "assert_process_allocs") {
        return Err(
            "ultra_bench requires a build without assert_process_allocs to count allocations"
                .into(),
        );
    }
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mask = pin::core0()?;
    println!("PIN affinity_mask={mask:#x} core=0");
    match args.iter().map(String::as_str).collect::<Vec<_>>()[..] {
        ["capture", dir] => capture(std::path::Path::new(dir)),
        ["verify", dir] => verify(std::path::Path::new(dir)),
        ["bench"] => bench(),
        ["profile"] => profile(),
        _ => Err("usage: ultra_bench capture <dir> | verify <dir> | bench".into()),
    }
}
