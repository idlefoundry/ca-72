//! Deterministic editor frames, with no host, audio device or window server.
//! See tools/brass-orrery/README.md for the capture and timing commands.
use ca72_panel::{Lettering, Look, Renderer, Scene, W, orrery::Input};
use std::{
    env,
    io::{self, Write},
    path::Path,
    time::{Duration, Instant},
};

mod clockwork;
use clockwork::{patch, set};
fn main() {
    let mut args = env::args().skip(1);
    let action = args.next().expect("bench | resize | angles | video");
    let width = args
        .next()
        .expect("width")
        .parse::<u32>()
        .expect("pixel width");
    let mut r = Renderer::with_pack(
        Look::brass_orrery(),
        Lettering::Standard,
        f64::from(width) / W,
        1.,
    );
    let mut scene = patch();
    let mut input = Input {
        mode: 1,
        ..Input::default()
    };
    let mut out = io::stdout().lock();
    let epoch = Instant::now();
    let mut frame = |i: u32, scene: &Scene, input: Input| {
        let now = epoch + Duration::from_secs_f64(f64::from(i) / 60.);
        let start = Instant::now();
        r.render_at(scene, input, now);
        start.elapsed().as_secs_f64() * 1000.
    };
    if action == "resize" {
        // A grip drag and a look switch: each step redraws the plate and every sprite.
        frame(0, &scene, input);
        let mut steps = Vec::new();
        for (i, w) in [width * 3 / 4, width, width / 2, width]
            .into_iter()
            .enumerate()
        {
            let start = Instant::now();
            r.rescale(f64::from(w) / W, 1.);
            r.render_at(&scene, input, epoch);
            steps.push(start.elapsed().as_secs_f64() * 1000.);
            let start = Instant::now();
            let mut fresh = Renderer::with_pack(
                Look::brass_orrery(),
                Lettering::Standard,
                f64::from(w) / W,
                1.,
            );
            fresh.render_at(&scene, input, epoch + Duration::from_secs(i as u64));
            steps.push(start.elapsed().as_secs_f64() * 1000.);
        }
        let ms = |s: Vec<f64>| {
            let max = s.iter().copied().fold(0., f64::max);
            (s.iter().sum::<f64>() / s.len() as f64, max)
        };
        let (resize, switch): (Vec<_>, Vec<_>) = steps.chunks(2).map(|p| (p[0], p[1])).unzip();
        let ((rm, rx), (sm, sx)) = (ms(resize), ms(switch));
        println!(
            "{width}px 4 resizes ms mean {rm:.1}, max {rx:.1}; 4 look switches ms mean {sm:.1}, max {sx:.1}"
        );
        return;
    }
    if action == "bench" {
        frame(0, &scene, input);
        let mut timings = Vec::with_capacity(120);
        for i in 1..=120 {
            let v = f64::from(i - 1) / 119.;
            set(&mut scene, "cutoff", v);
            set(&mut scene, "mod_wheel", v);
            input.filter = v * (v * std::f64::consts::TAU * 2.).sin();
            timings.push(frame(i, &scene, input));
        }
        std::hint::black_box(r.frame().data());
        timings.sort_by(f64::total_cmp);
        let q = |p: usize| timings[(120 * p).div_ceil(100) - 1];
        println!(
            "{}px 120 frames, ms p50 {:.4}, p95 {:.4}, p99 {:.4}, max {:.4}, p99 {:.1} fps",
            width,
            q(50),
            q(95),
            q(99),
            q(100),
            1000. / q(99)
        );
        return;
    }
    let height = (f64::from(width) * 0.625).round() as usize;
    let path = args.next().expect("directory for proofs");
    let folder = Path::new(&path);
    let face = |r: &Renderer| {
        let rect = resvg::tiny_skia::IntRect::from_xywh(0, 0, width, height as u32).expect("face");
        r.frame().clone_rect(rect).expect("frame")
    };
    if action == "angles" {
        for a in [0, 15, 30, 45, 90, 180] {
            set(&mut scene, "cutoff", f64::from(a) / 272.);
            set(&mut scene, "mod_wheel", f64::from(a) / 180.);
            scene.overload = f64::from(a) / 180.;
            r.render_at(&scene, input, epoch);
            face(&r)
                .save_png(folder.join(format!("angle-{a}.png")))
                .expect("write angle");
        }
        r.frame()
            .save_png(folder.join("panel.png"))
            .expect("write panel");
        return;
    }
    assert_eq!(action, "video");
    for i in 0..480 {
        let t = f64::from(i) / 480. * std::f64::consts::TAU;
        // Keep even the fastest passage below half a tooth per frame.
        let sweep = 0.5 - 0.46 * t.cos();
        set(&mut scene, "cutoff", sweep);
        set(&mut scene, "mod_wheel", 0.5 - 0.48 * (t * 3.).cos());
        set(&mut scene, "pitch_wheel", 0.5 + 0.31 * (t * 4.).sin());
        set(&mut scene, "mod_mix", 0.5 + 0.38 * t.sin());
        set(&mut scene, "contour_amount", 0.5 + 0.28 * (t * 2.).sin());
        set(&mut scene, "spread", 0.55 - 0.35 * t.cos());
        scene.overload = (0.5 + 0.5 * (t * 8.).sin()).powi(3) * sweep;
        input.filter = (t * 4.).sin() * sweep * 0.35;
        r.render_at(
            &scene,
            input,
            epoch + Duration::from_secs_f64(f64::from(i) / 60.),
        );
        if [0, 65, 179, 324].contains(&i) {
            face(&r)
                .save_png(folder.join(format!("key-{i}.png")))
                .expect("write key");
        }
        for row in r
            .frame()
            .data()
            .chunks_exact(r.frame().width() as usize * 4)
            .take(height)
        {
            out.write_all(&row[..width as usize * 4])
                .expect("video pipe");
        }
    }
}
