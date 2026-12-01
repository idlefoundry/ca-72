use ca72_fx::{Chain, ChainOptions};

#[test]
fn empty_effects_chain_passes_stereo_through_bit_for_bit() {
    let (_chain, mut runner) = Chain::new(ChainOptions::new("unused-fx-helper".into()));
    // Distinguish channels and include signed zero, subnormals and repeated runs.
    let amplitudes = [0.0_f32, -0.0, f32::from_bits(1), -0.75, 1.0, -1.0, 0.125];
    for frames in [0, 1, 31, 32, 127, 128, 129, 4_097] {
        let mut left: Vec<_> = (0..frames)
            .map(|i| amplitudes[i % amplitudes.len()])
            .collect();
        let mut right: Vec<_> = (0..frames)
            .map(|i| amplitudes[(i * 3 + 1) % amplitudes.len()])
            .collect();
        let expected = (left.clone(), right.clone());
        runner.process(&mut left, &mut right, None);
        for (sample, ((l, r), (x, y))) in left
            .iter()
            .zip(&right)
            .zip(expected.0.iter().zip(&expected.1))
            .enumerate()
        {
            assert_eq!(
                (l.to_bits(), r.to_bits()),
                (x.to_bits(), y.to_bits()),
                "{frames} frames, sample {sample}: expected ({x:?}, {y:?}), got ({l:?}, {r:?})"
            );
        }
    }
}
