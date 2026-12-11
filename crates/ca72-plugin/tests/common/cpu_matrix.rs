//! Paced, editor-closed CLAP measurement. Run via scripts/cpu-matrix.py with a
//! separate process per binary and affinity so each uses the matching worker budget.

use super::{In, Instance, session};
use std::io::{BufRead, Write};
use std::time::{Duration, Instant};

fn cpu_time() -> Duration {
    // SAFETY: clock_gettime writes one timespec into valid storage on success.
    unsafe {
        let mut time = std::mem::MaybeUninit::<libc::timespec>::uninit();
        assert_eq!(
            libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, time.as_mut_ptr()),
            0
        );
        let time = time.assume_init();
        Duration::new(time.tv_sec as u64, time.tv_nsec as u32)
    }
}

#[test]
#[ignore = "paced measurement, run with scripts/cpu-matrix.py"]
fn cpu_matrix_case() {
    for line in std::io::stdin().lock().lines() {
        let line = line.unwrap();
        let parameters: Vec<u32> = line
            .split_whitespace()
            .map(|n| n.parse().unwrap())
            .collect();
        let &[rate, block, quality, voices, count] = parameters.as_slice() else {
            panic!("expected rate block quality voices instances");
        };
        measure(rate, block, quality, voices, count);
    }
}

fn measure(rate: u32, block: u32, quality: u32, voices: u32, count: u32) {
    let state = session(&[
        ("osc1_on", 1.0),
        ("osc1_volume", 0.7),
        ("osc2_on", 1.0),
        ("osc2_volume", 0.4),
        ("osc2_frequency", 0.52),
        ("osc3_on", 0.0),
        ("cutoff", 0.63),
        ("emphasis", 0.35),
        ("unison", 0.0),
        ("poly", f64::from(voices != 0)),
        ("voices", f64::from(voices.max(2))),
        ("quality", f64::from(quality)),
    ]);
    let instances: Vec<_> = (0..count)
        .map(|_| {
            let plugin = Instance::with_rate_block(f64::from(rate), block);
            assert!(plugin.load(&state));
            assert_eq!(plugin.value("quality"), f64::from(quality));
            assert_eq!(plugin.value("poly"), f64::from(voices != 0));
            assert_eq!(plugin.value("voices"), f64::from(voices.max(2)));
            plugin
        })
        .collect();

    // One audio callback renders every instance in series, as on a single track.
    // If overloaded, skip the elapsed periods so renders never run in a catch-up spin.
    let period = Duration::from_secs_f64(f64::from(block) / f64::from(rate));
    let warm = (rate * 4 / 100).div_ceil(block);
    let measured = (rate * 6 / 100).div_ceil(block).max(24);
    let mut times = Vec::with_capacity(measured as usize);
    let mut peak = vec![0.0f32; instances.len()];
    let mut due = Instant::now() + period;
    let mut cpu_start = Duration::ZERO;
    let mut cpu_end = Duration::ZERO;
    let mut events = Vec::with_capacity(16);
    let keys = &([43, 50, 55, 59, 62, 67, 71, 74])[..voices.max(1) as usize];
    for frame in 0..warm + measured {
        let first = frame * block;
        events.clear();
        for (at, on, transpose) in [
            (0, true, 0),
            (51, false, 0),
            (52, true, 2),
            (75, false, 2),
            (76, true, 0),
        ] {
            let sample = at * rate / 1_000;
            if (first..first + block).contains(&sample) {
                for &key in keys {
                    events.push(In::Midi(
                        sample - first,
                        [
                            if on { 0x90 } else { 0x80 },
                            key + transpose,
                            if on { 96 } else { 0 },
                        ],
                    ));
                }
            }
        }
        if let Some(wait) = due.checked_duration_since(Instant::now()) {
            std::thread::sleep(wait);
        }
        if frame == warm {
            cpu_start = cpu_time();
        }
        let mut elapsed = Duration::ZERO;
        for (k, plugin) in instances.iter().enumerate() {
            let (_, left, right) = plugin.stereo_with(block, &events, |process| {
                let start = Instant::now();
                let status = process();
                elapsed += start.elapsed();
                assert_ne!(status, clap_sys::process::CLAP_PROCESS_ERROR);
            });
            for x in left.iter().chain(&right) {
                peak[k] = peak[k].max(x.abs());
            }
        }
        if frame >= warm {
            times.push(elapsed.as_secs_f64() / period.as_secs_f64());
        }
        if frame + 1 == warm + measured {
            cpu_end = cpu_time();
        }
        due += period;
        let now = Instant::now();
        if let Some(over) = now.checked_duration_since(due) {
            let elapsed_periods = (over.as_nanos() / period.as_nanos()) as u32;
            due += period * (elapsed_periods + 1);
        }
    }
    assert!(
        peak.iter().all(|&p| p > 0.0001),
        "silent CLAP instance: {peak:?}"
    );

    let cpu = (cpu_end - cpu_start).as_secs_f64() / (period * measured).as_secs_f64();
    let mean = times.iter().sum::<f64>() / f64::from(measured);
    let late = times.iter().filter(|&&fraction| fraction > 1.0).count();
    times.sort_by(f64::total_cmp);
    let p99 = times[(times.len() * 99).div_ceil(100) - 1];
    let cores = ca72_rt::cores();
    let workers = ca72_plugin::engine::budget_workers(count as usize);
    // Retire this case's instances and workers before the next process begins its case.
    drop(instances);
    println!(
        "cpu_matrix: mean={mean:.9} p99={p99:.9} late={late} blocks={measured} cpu={cpu:.9} cores={} fast={} worker_budget={workers}",
        cores.all, cores.fast,
    );
    std::io::stdout().flush().unwrap();
}
