//! Session and sound storage use the shared versioned codec. Processing only sees
//! bounded numeric snapshots. A concurrent edit can cost one block of latency.
use arp_contour::{MAX_POINTS, MAX_STEPS, PRESETS, Point, Records, StepKind};
use base64::{Engine, engine::general_purpose::STANDARD};
use nih_plug::params::persist::PersistentField;
use std::sync::atomic::{
    AtomicU64,
    Ordering::{Acquire, Relaxed, Release},
    fence,
};

// Two counts, preset and edit flag, then (id,x,y) per point and (kind,override) per step.
const WORDS: usize = 4 + 6 * MAX_POINTS + 2 * MAX_STEPS;

#[derive(Debug)]
pub struct Contours {
    version: AtomicU64,
    words: Box<[AtomicU64]>,
}

impl Default for Contours {
    fn default() -> Self {
        let c = Self {
            version: AtomicU64::new(0),
            words: (0..WORDS).map(|_| AtomicU64::new(0)).collect(),
        };
        c.store(&Records::default());
        c
    }
}

pub(super) fn buffer() -> Records {
    let mut r = Records::default();
    r.pitch_points.reserve(MAX_POINTS);
    r.velocity_points.reserve(MAX_POINTS);
    r.pitch_preset.reserve(16);
    r
}

impl Contours {
    pub fn revision(&self) -> u64 {
        self.version.load(Acquire)
    }

    // A single attempt. Odd revisions belong to a writer. The release/acquire
    // fences also catch readers that observe any word from a newer generation.
    fn publish(&self, write: impl FnOnce()) -> bool {
        let v = self.revision();
        if v & 1 != 0
            || self
                .version
                .compare_exchange(v, v + 1, Acquire, Relaxed)
                .is_err()
        {
            return false;
        }
        fence(Release);
        write();
        self.version.store(v.wrapping_add(2), Release);
        true
    }

    /// Only called while the preset helper has yielded ownership of its staging area.
    pub(crate) fn try_copy_prepared(&self, other: &Self) -> bool {
        self.publish(|| {
            for (to, from) in self.words.iter().zip(other.words.iter()) {
                to.store(from.load(Relaxed), Relaxed);
            }
        })
    }

    /// Editor and state loading only.
    pub fn store(&self, r: &Records) {
        while !self.publish(|| {
            let mut words = self.words.iter();
            let mut put = |v| words.next().expect("bounded record").store(v, Relaxed);
            put(PRESETS
                .iter()
                .position(|(name, _)| *name == r.pitch_preset)
                .unwrap_or(0) as u64);
            put(u64::from(r.pitch_edited));
            for points in [&r.pitch_points, &r.velocity_points] {
                put(points.len().min(MAX_POINTS) as u64);
                for p in points.iter().take(MAX_POINTS) {
                    put(p.id as u64);
                    put(p.x.to_bits());
                    put(p.y.to_bits());
                }
            }
            for (kind, edit) in r.step_states.iter().zip(r.pitch_edits) {
                put(match kind {
                    StepKind::Note => 0,
                    StepKind::Rest => 1,
                    StepKind::Tie => 2,
                });
                put(edit.unwrap_or(f64::NAN).to_bits());
            }
        }) {
            std::thread::yield_now();
        }
    }

    pub(super) fn read(&self, r: &mut Records, v: u64) -> bool {
        if v & 1 != 0 {
            return false;
        }
        let mut words = self.words.iter();
        let mut get = || words.next().expect("bounded record").load(Relaxed);
        r.pitch_preset.clear();
        r.pitch_preset
            .push_str(PRESETS.get(get() as usize).unwrap_or(&PRESETS[0]).0);
        r.pitch_edited = get() != 0;
        for points in [&mut r.pitch_points, &mut r.velocity_points] {
            points.clear();
            // A torn count is never trusted, even in the scratch copy.
            for _ in 0..(get() as usize).min(MAX_POINTS) {
                points.push(Point {
                    id: get() as i64,
                    x: f64::from_bits(get()),
                    y: f64::from_bits(get()),
                });
            }
        }
        for (kind, edit) in r.step_states.iter_mut().zip(&mut r.pitch_edits) {
            *kind = match get() {
                1 => StepKind::Rest,
                2 => StepKind::Tie,
                _ => StepKind::Note,
            };
            let y = f64::from_bits(get());
            *edit = y.is_finite().then_some(y);
        }
        fence(Acquire);
        self.version.load(Relaxed) == v
    }

    pub fn records(&self) -> Records {
        let mut r = buffer();
        while !self.read(&mut r, self.revision()) {
            std::thread::yield_now();
        }
        r
    }

    pub fn saved(&self) -> String {
        STANDARD.encode(self.records().to_bytes())
    }

    pub(crate) fn decode(text: &str) -> Records {
        // Both 128-point lanes, all overrides and the longest built-in name fit.
        (text.len() <= 10000)
            .then(|| STANDARD.decode(text).ok())
            .flatten()
            .and_then(|b| Records::from_bytes(&b).ok())
            .unwrap_or_default()
    }

    pub fn load(&self, text: &str) {
        self.store(&Self::decode(text));
    }
}

impl<'a> PersistentField<'a, String> for Contours {
    fn set(&self, value: String) {
        self.load(&value);
    }
    fn map<F: Fn(&String) -> R, R>(&self, f: F) -> R {
        f(&self.saved())
    }
}
