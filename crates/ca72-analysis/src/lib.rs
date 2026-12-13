//! Shared signal measurements and the CA-72 reference matching workflow.

pub use plugin_kit_analysis::{
    Analysis, analyze, compare, fft, loudness, onsets, peak, pitch, spectrum, wav,
};

pub mod matching;
