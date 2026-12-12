use ca72_panel::{Scene, controls::index};
pub fn set(s: &mut Scene, id: &str, v: f64) {
    s.values[index(id).expect("CA-72 control")] = v;
}

pub fn patch() -> Scene {
    let mut scene = Scene::default();
    for (id, v) in [
        ("osc1_range", 0.6),
        ("osc2_range", 0.6),
        ("osc3_range", 0.4),
        ("osc1_waveform", 0.4),
        ("osc2_waveform", 0.6),
        ("osc2_frequency", 0.53),
        ("osc3_frequency", 0.375),
        ("osc1_volume", 0.74),
        ("osc2_volume", 0.60),
        ("osc3_volume", 0.39),
        ("osc1_on", 1.),
        ("osc2_on", 1.),
        ("osc3_on", 1.),
        ("osc_mod", 1.),
        ("osc3_control", 1.),
        ("noise_volume", 0.21),
        ("ext_volume", 0.34),
        ("noise_type", 1.),
        ("noise_on", 1.),
        ("tune", 0.5),
        ("glide", 0.25),
        ("mod_mix", 0.60),
        ("glide_on", 1.),
        ("emphasis", 0.3),
        ("contour_amount", 0.73),
        ("filter_mod", 1.),
        ("keyboard_control_2", 1.),
        ("filter_attack", 0.24),
        ("filter_decay", 0.58),
        ("filter_sustain", 0.85),
        ("loudness_attack", 0.14),
        ("loudness_decay", 0.45),
        ("loudness_sustain", 0.74),
        ("volume", 0.67),
        ("feedback", 0.22),
        ("main_output", 1.),
        ("pitch_wheel", 0.5),
        ("entropy", 0.38),
        ("spread", 0.62),
        ("voices", 0.5),
        ("quality", 0.5),
        ("filter_mode", 0.2),
        ("filter_poles", 0.8),
    ] {
        set(&mut scene, id, v)
    }
    scene
}
