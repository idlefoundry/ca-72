//! Deterministic 60 Hz host-independent editor capture. Timings include
//! the lower strip controls, dirty-region restoration and compositing.
mod clockwork;
use ca72_panel::{
    Lettering, Look, Renderer, W,
    orrery::{Input, studio::Instrument},
};
use clockwork::{patch, set};
use std::{
    env,
    io::{self, Write},
    path::PathBuf,
    time::{Duration, Instant},
};

fn main() {
    let mut args = env::args().skip(1);
    let action = args.next().expect("bench, proof or video");
    let slug = args.next().expect("instrument slug");
    let face = Instrument::ALL
        .into_iter()
        .find(|f| f.id().ends_with(&format!(".{slug}")))
        .expect("instrument");
    let w: u32 = args.next().expect("width").parse().expect("pixels");
    let h = (f64::from(face.height()) * f64::from(w) / 3840.).round() as u32;
    let dir = PathBuf::from(args.next().unwrap_or_else(|| "out".into()));
    let bench = action == "bench";
    assert!(bench || action == "proof" || action == "video");
    if !bench {
        std::fs::create_dir_all(&dir).expect("capture directory");
    }
    let mut r = Renderer::with_pack(
        Look::mechanical(face),
        Lettering::Standard,
        f64::from(w) / W,
        1.,
    );
    let mut s = patch();
    let mut input = Input {
        mode: 1,
        ..Default::default()
    };
    let mut stdout = io::stdout().lock();
    let epoch = Instant::now();
    let mut timings = Vec::with_capacity(120);
    // One fully painted first frame before sampling.
    r.render_at(&s, input, epoch);
    for i in 0..if bench { 120 } else { 480 } {
        let t = std::f64::consts::TAU * i as f64 / if bench { 120. } else { 480. };
        let sweep = 0.5 - 0.46 * t.cos();
        let vca = 0.55 - 0.4 * (t * 2. + 0.5).cos();
        for (id, v) in [
            ("cutoff", sweep),
            ("emphasis", 0.5 + 0.42 * (t * 2.).sin()),
            ("volume", vca),
            ("mod_wheel", 0.5 - 0.48 * (t * 3.).cos()),
            ("pitch_wheel", 0.5 + 0.42 * (t * 4.).sin()),
            ("mod_mix", 0.5 + 0.38 * t.sin()),
            ("contour_amount", 0.5 + 0.34 * (t * 2.).sin()),
            ("filter_decay", 0.5 + 0.28 * (t * 3.).sin()),
            ("loudness_sustain", vca),
            ("osc1_range", 0.2 * ((2.5 - 2.5 * t.cos()).round())),
            ("osc1_waveform", 0.2 * ((2.5 + 2.5 * t.sin()).round())),
        ] {
            set(&mut s, id, v);
        }
        let pulse = (0.5 + 0.5 * (t * 12.).sin()).powi(3);
        s.overload = pulse * sweep;
        s.performance.output = (0.26 + 0.63 * vca + 0.24 * pulse).min(1.);
        s.performance.tempo = 120. + 24. * t.sin();
        s.performance.held = [0; 2];
        s.velocity_lit = (s.performance.output * 10.) as usize;
        for interval in [0, 7, 12] {
            let midi = 48 + interval + [0, 3, 7, 10, 12, 10, 7, 3][i / 30 % 8];
            s.performance.held[midi / 64] |= 1 << (midi % 64);
        }
        input.filter = (t * 4.).sin() * 0.33;
        let now = epoch + Duration::from_secs_f64((i + 1) as f64 / 60.);
        let start = Instant::now();
        assert!(r.render_at(&s, input, now));
        timings.push(start.elapsed().as_secs_f64() * 1000.);
        std::hint::black_box(r.frame().data());
        if bench {
            continue;
        }
        if [0, 60, 135, 240, 360, 479].contains(&i) {
            let crop = resvg::tiny_skia::IntRect::from_xywh(0, 0, w, h).expect("crop");
            r.frame()
                .clone_rect(crop)
                .expect("face")
                .save_png(dir.join(format!("phase-{i}.png")))
                .expect("phase");
            if i == 60 {
                r.frame().save_png(dir.join("editor.png")).expect("editor");
            }
        }
        if action == "video" {
            for row in r
                .frame()
                .data()
                .chunks_exact(r.frame().width() as usize * 4)
                .take(h as usize)
            {
                stdout.write_all(&row[..w as usize * 4]).expect("raw RGBA");
            }
        }
    }
    if bench {
        timings.sort_by(f64::total_cmp);
        let q = |p: usize| timings[(timings.len() * p).div_ceil(100) - 1];
        writeln!(
            stdout,
            "{slug} {w} {} frames ms p50 {:.4} p95 {:.4} p99 {:.4} max {:.4}",
            timings.len(),
            q(50),
            q(95),
            q(99),
            q(100)
        )
        .expect("report");
    }
}
