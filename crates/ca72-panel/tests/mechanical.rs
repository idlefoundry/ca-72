//! Exercise the final pixels, including dirty restoration. Keep these editors
//! in a separate process from the atlas lifetime tests.
use ca72_panel::{
    Lettering, Look, Pixmap, Renderer, Scene, W, art, controls,
    orrery::{Input, studio::Instrument},
    render::{MOD_KEYS, TIMED_DIALS, TIMED_KEYS, WAVEFORMS},
};
use std::time::Instant;

fn index(id: &str) -> usize {
    controls::index(id).expect("panel parameter")
}

fn changed(before: &Pixmap, after: &Pixmap, (x, y): (f64, f64), radius: i32) -> usize {
    let mut count = 0;
    for v in y.round() as i32 - radius..=y.round() as i32 + radius {
        for u in x.round() as i32 - radius..=x.round() as i32 + radius {
            let offset = (v as usize * before.width() as usize + u as usize) * 4;
            let a = &before.data()[offset..offset + 3];
            let b = &after.data()[offset..offset + 3];
            count += usize::from(a.iter().zip(b).any(|(old, new)| old.abs_diff(*new) > 22));
        }
    }
    count
}

#[test]
fn continuous_tracks_and_live_cabinet_print_restore_without_trails() {
    let time = Instant::now();
    let input = Input::default();
    for (look, radii, start, end, saw, overload, ultra) in [
        (
            Look::brass_orrery(),
            [85., 85., 77.],
            -100.,
            138.,
            (3024., 283.),
            (287., 1070.),
            (1093., 2111.),
        ),
        (
            Look::mechanical(Instrument::PneumaticWorks),
            [99.; 3],
            -120.,
            120.,
            (1247., 1605.),
            (1858., 775.),
            (3679., 1685.),
        ),
        (
            Look::mechanical(Instrument::MarbleRun),
            [71.; 3],
            -130.,
            130.,
            (1017., 1034.),
            (2090., 360.),
            (3630., 1687.),
        ),
        (
            Look::mechanical(Instrument::LigneClaire),
            [57.5; 3],
            -96.,
            96.,
            (1137., 1245.),
            (1861., 1472.),
            (3692., 1075.),
        ),
    ] {
        let scale = 1920. / W;
        let mut r = Renderer::with_pack(look, Lettering::Standard, scale, 1.);
        let name = r.look().name.clone();
        let centre = |id: &str| {
            let (x, y) = r.arrangement().controls[index(id)].centre();
            (x * scale, y * scale - f64::from(r.top_px()))
        };
        let dials = WAVEFORMS.map(centre);
        let keys = MOD_KEYS.map(centre);
        let timed = TIMED_DIALS.map(centre);
        let sync = TIMED_KEYS.map(centre);
        let glide = centre("glide");
        let mut scene = Scene::default();
        for t in &mut scene.timed {
            t.inert = true;
        }
        let off = scene.clone();
        r.render_at(&scene, input, time);
        let base = r.frame().clone();
        for shape in &mut scene.shape {
            shape.continuous = true;
        }
        r.render_at(&scene, input, time);
        let arced = r.frame().clone();
        assert!(
            changed(&base, &arced, (saw.0 / 2., saw.1 / 2.), 6) > 8,
            "{name} OSC 3 saw"
        );
        for (n, (x, y)) in dials.into_iter().enumerate() {
            // Keep the actual knobs at the same first stop. Each of nine
            // probes is outside the moving cap and away from the MOD key.
            for sample in 0..=8 {
                let angle = start + (end - start) * f64::from(sample) / 8.;
                let (dx, dy) = art::polar(radii[n] * 0.5, angle);
                assert!(
                    changed(&base, &arced, (x + dx, y + dy), 2) >= 2,
                    "{name} OSC {n} at {angle}"
                );
            }
            scene.shape[n].orb = Some(art::SHAPE_PLACES / 2.);
            scene.values[index(MOD_KEYS[n])] = 1.;
        }
        for (t, key) in scene.timed.iter_mut().zip(TIMED_KEYS) {
            t.inert = false;
            scene.values[index(key)] = 1.;
        }
        scene.glide_long = true;
        scene.values[index("quality")] = 1.;
        scene.opening.coil = 1.;
        scene.overload = 1.;
        r.render_at(&scene, input, time);
        for (n, (x, y)) in dials.into_iter().enumerate() {
            let (dx, dy) = art::polar(radii[n] * 0.5, (start + end) / 2.);
            assert!(
                changed(&arced, r.frame(), (x + dx, y + dy), 5) > 8,
                "{name} orb {n}"
            );
        }
        for point in keys.into_iter().chain(sync).chain(timed) {
            assert!(
                changed(&base, r.frame(), point, 45) > 40,
                "{name} at {point:?}"
            );
        }
        for (x, y) in [overload, ultra] {
            assert!(
                changed(&base, r.frame(), (x / 2., y / 2.), 5) > 6,
                "{name} lamp {x} {y}"
            );
        }
        assert!(changed(&base, r.frame(), glide, 70) > 12, "{name} LONG");
        // Stored MOD/TIMED settings must not light the switches until
        // continuous mode or the LO range is selected again.
        let mut disabled = off.clone();
        for id in MOD_KEYS.into_iter().chain(TIMED_KEYS) {
            disabled.values[index(id)] = 1.;
        }
        r.render_at(&disabled, input, time);
        assert!(r.frame().data() == base.data(), "{name} inert switches");
        r.render_at(&off, input, time);
        assert!(r.frame().data() == base.data(), "{name} left stale pixels");
    }
}
