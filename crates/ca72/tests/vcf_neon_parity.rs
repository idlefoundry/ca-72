//! Bit-exact (`max_abs_diff == 0.0`, identical IEEE-754 bit patterns) parity checks for
//! paired HI and ULTRA `Vcf` and `Voice` renders on all architectures (including the
//! `aarch64` NEON `solve5` path), with a 1-LSB negative control proving the comparator
//! detects any single-bit perturbation.

use ca72::filter_cal::CALIBRATED;
use ca72::vcf::{FilterMode, Vcf};
use ca72::voice::{Jacks, Quality, Voice, Waveform};

fn verify_buffers_bit_exact(reference: &[f64], candidate: &[f64]) -> Result<f64, String> {
    if reference.len() != candidate.len() {
        return Err(format!(
            "length mismatch: {} vs {}",
            reference.len(),
            candidate.len()
        ));
    }
    let mut max_abs_diff = 0.0f64;
    for (i, (&a, &b)) in reference.iter().zip(candidate).enumerate() {
        if a.to_bits() != b.to_bits() {
            return Err(format!(
                "sample {i}: {a:e} (0x{:016x}) != {b:e} (0x{:016x})",
                a.to_bits(),
                b.to_bits()
            ));
        }
        let d = (a - b).abs();
        if d > max_abs_diff {
            max_abs_diff = d;
        }
    }
    Ok(max_abs_diff)
}

fn check_vcf_pair_bit_exact(quality: Quality, oversample: usize, samples: usize) {
    let rate = 48_000.0;
    let tau = 2.0 * core::f64::consts::PI;

    let make_vcf = || {
        let mut v = Vcf::new(rate, oversample);
        v.circuit = CALIBRATED.circuit();
        v.prepare(oversample);
        v.set_quality(quality);
        v
    };

    let (mut solo_a, mut solo_b) = (make_vcf(), make_vcf());
    let (mut pair_a, mut pair_b) = (make_vcf(), make_vcf());

    let mut ref_a = Vec::with_capacity(samples);
    let mut ref_b = Vec::with_capacity(samples);
    let mut out_a = Vec::with_capacity(samples);
    let mut out_b = Vec::with_capacity(samples);

    for k in 0..samples {
        let t = k as f64 / rate;
        // Sweep emphasis across [0, 1] and include heavily driven / saturated pulses so both
        // the diagonal fast path and pivoted fallback are exercised.
        let emp_a = 0.5 + 0.5 * (tau * 1.3 * t).sin();
        let emp_b = 0.5 + 0.5 * (tau * 1.9 * t).cos();
        solo_a.circuit.r73_pos = emp_a;
        pair_a.circuit.r73_pos = emp_a;
        solo_b.circuit.r73_pos = emp_b;
        pair_b.circuit.r73_pos = emp_b;

        let amp_a = if k % 17 == 0 { 4e-3 } else { 40e-6 };
        let amp_b = if k % 13 == 0 { 6e-3 } else { 55e-6 };
        let xa = (
            amp_a * (tau * 110.0 * t).sin(),
            3e-5,
            2e-6 * 2.0f64.powf(7.0 * (0.5 + 0.5 * (tau * 2.5 * t).sin())),
        );
        let xb = (
            amp_b * (tau * 165.0 * t).cos(),
            3e-5,
            2e-6 * 2.0f64.powf(7.0 * (0.5 + 0.5 * (tau * 3.1 * t).cos())),
        );

        ref_a.push(solo_a.tick(xa.0, xa.1, xa.2));
        ref_b.push(solo_b.tick(xb.0, xb.1, xb.2));
        let (ya, yb) = Vcf::tick_pair(&mut pair_a, &mut pair_b, xa, xb);
        out_a.push(ya);
        out_b.push(yb);
    }

    assert_eq!(
        verify_buffers_bit_exact(&ref_a, &out_a),
        Ok(0.0),
        "{quality:?}: lane A diverged"
    );
    assert_eq!(
        verify_buffers_bit_exact(&ref_b, &out_b),
        Ok(0.0),
        "{quality:?}: lane B diverged"
    );

    // 1-LSB negative control on real audio output.
    let mut perturbed = out_a;
    let mid = samples / 2;
    perturbed[mid] = f64::from_bits(perturbed[mid].to_bits() ^ 1);
    assert!(
        verify_buffers_bit_exact(&ref_a, &perturbed).is_err(),
        "1-LSB negative control must reject single-bit audio diff"
    );
}

#[test]
fn paired_vcf_hi_and_ultra_are_bit_exact_with_negative_control() {
    check_vcf_pair_bit_exact(Quality::Potato, 4, 4_096);
    check_vcf_pair_bit_exact(Quality::HighFidelity, 8, 2_048);
}

fn check_voice_pair_bit_exact(quality: Quality, samples: usize) {
    let rate = 48_000.0;
    let tau = 2.0 * core::f64::consts::PI;

    let make_voice = |seed: u64, key: i32, cutoff: f64, emphasis: f64| {
        let mut v = Voice::prototype(rate);
        v.set_seed(seed);
        v.panel.quality = quality;
        v.panel.cutoff = cutoff;
        v.panel.emphasis = emphasis;
        v.panel.osc[1].on = true;
        v.panel.osc[1].waveform = Waveform::Square;
        v.panel.osc[2].on = true;
        v.panel.osc[2].waveform = Waveform::Triangle;
        v.panel.ext_on = true;
        v.panel.ext_volume = 0.85;
        v.note(key, true);
        v
    };

    let mut solo_a = make_voice(17, 40, 0.38, 0.82);
    let mut solo_b = make_voice(29, 55, 0.62, 0.15);
    let mut pair_a = solo_a.clone();
    let mut pair_b = solo_b.clone();

    let mut ref_a = Vec::with_capacity(samples);
    let mut ref_b = Vec::with_capacity(samples);
    let mut out_a = Vec::with_capacity(samples);
    let mut out_b = Vec::with_capacity(samples);

    for k in 0..samples {
        let t = k as f64 / rate;
        let cutoff_a = 0.40 + 0.25 * (tau * 1.7 * t).sin();
        let cutoff_b = 0.55 + 0.25 * (tau * 2.3 * t).cos();
        let emp_a = if k > samples / 2 { 0.0 } else { 0.85 };
        let emp_b = if k > samples / 3 { 0.95 } else { 0.0 };
        for v in [&mut solo_a, &mut pair_a] {
            v.panel.cutoff = cutoff_a;
            v.panel.emphasis = emp_a;
            if k == samples / 4 {
                v.panel.filter_mode = FilterMode::Band;
                v.panel.filter_poles = 3;
            }
        }
        for v in [&mut solo_b, &mut pair_b] {
            v.panel.cutoff = cutoff_b;
            v.panel.emphasis = emp_b;
            if k == samples / 2 {
                v.panel.filter_mode = FilterMode::Notch;
                v.panel.filter_poles = 2;
            }
        }

        let ja = Jacks {
            ext: 0.75 * (tau * 90.0 * t).sin(),
            ..Jacks::default()
        };
        let jb = Jacks {
            ext: 0.65 * (tau * 135.0 * t).cos(),
            ..Jacks::default()
        };

        ref_a.push(solo_a.tick_jacks(&ja));
        ref_b.push(solo_b.tick_jacks(&jb));
        let ha = pair_a.before_filter(&ja);
        let hb = pair_b.before_filter(&jb);
        let (fa, fb) = Voice::filter_pair(&mut pair_a, &ha, &mut pair_b, &hb);
        out_a.push(pair_a.after_filter(&ha, fa));
        out_b.push(pair_b.after_filter(&hb, fb));
    }

    assert_eq!(
        verify_buffers_bit_exact(&ref_a, &out_a),
        Ok(0.0),
        "{quality:?}: paired voice A diverged"
    );
    assert_eq!(
        verify_buffers_bit_exact(&ref_b, &out_b),
        Ok(0.0),
        "{quality:?}: paired voice B diverged"
    );
    assert!(
        solo_a.probe() == pair_a.probe() && solo_b.probe() == pair_b.probe(),
        "{quality:?}: final voice state diverged"
    );
}

#[test]
fn paired_voice_hi_and_ultra_are_bit_exact() {
    check_voice_pair_bit_exact(Quality::Potato, 6_000);
    check_voice_pair_bit_exact(Quality::HighFidelity, 2_000);
}
