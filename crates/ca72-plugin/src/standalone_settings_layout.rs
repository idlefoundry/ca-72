//! Drawing and hit coordinates shared by the standalone dialog and its panel inventory.

use std::ops::Range;

pub const X: f64 = 360.0;
pub const Y: f64 = 155.0;
pub const WIDTH: f64 = 2380.0;
pub const HEIGHT: f64 = 1480.0;
pub const ROW_Y: f64 = 390.0;
pub const ROW_H: f64 = 90.0;
pub const VALUE_X: f64 = X + 560.0;
pub const NEXT_X: f64 = X + WIDTH - 100.0;
pub const BUTTON_Y: f64 = Y + HEIGHT - 125.0;
pub const BUTTON_HEIGHT: f64 = 75.0;
pub const BACKEND_BASELINE: f64 = Y + 153.0;

/// Source order, shared by row data, hit-testing and keyboard navigation.
pub const SETTINGS: [(&str, &str); 9] = [
    ("output_device", "OUTPUT DEVICE"),
    ("output_channels", "OUTPUT CHANNELS"),
    ("external_input", "EXTERNAL INPUT"),
    ("input_channels", "INPUT CHANNELS"),
    ("sample_rate", "SAMPLE RATE"),
    ("buffer_size", "BUFFER REQUEST"),
    ("midi_inputs", "MIDI INPUTS"),
    ("midi_channel", "MIDI CHANNEL"),
    ("tempo", "TEMPO"),
];
pub const ROWS: usize = SETTINGS.len();
pub const TEMPO_ROW: usize = ROWS - 1;
pub const STATUS_BASELINE: f64 = ROW_Y + ROW_H * ROWS as f64 + 50.0;
pub const FOCUS_COUNT: usize = ROWS + Action::ALL.len();

#[derive(Clone, Copy, Debug)]
pub enum Action {
    Refresh,
    Cancel,
    ApplyDone,
}

impl Action {
    pub const ALL: [Self; 3] = [Self::Refresh, Self::Cancel, Self::ApplyDone];

    pub const fn id(self) -> &'static str {
        match self {
            Self::Refresh => "refresh",
            Self::Cancel => "cancel",
            Self::ApplyDone => "apply_done",
        }
    }

    pub const fn label(self, changed: bool) -> &'static str {
        match self {
            Self::Refresh => "REFRESH",
            Self::Cancel => "CANCEL",
            Self::ApplyDone if changed => "APPLY",
            Self::ApplyDone => "DONE",
        }
    }

    pub const fn x(self) -> Range<f64> {
        match self {
            Self::Refresh => X + 45.0..X + 330.0,
            Self::Cancel => X + WIDTH - 710.0..X + WIDTH - 405.0,
            Self::ApplyDone => X + WIDTH - 365.0..X + WIDTH - 50.0,
        }
    }
}

pub fn menu_rectangle(row: usize, visible: usize) -> [f64; 4] {
    let height = visible as f64 * 64.0 + 72.0;
    let top = (ROW_Y + row as f64 * ROW_H + ROW_H)
        .min(BUTTON_Y - height - 15.0)
        .max(Y + 190.0);
    [VALUE_X - 25.0, top, X + WIDTH - VALUE_X - 10.0, height]
}
