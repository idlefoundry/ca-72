//! Drawing and input geometry shared by the standalone settings and its preview inventory.

pub type Rect = [f64; 4];
pub const X: f64 = 360.0;
pub const Y: f64 = 155.0;
pub const WIDTH: f64 = 2380.0;
pub const HEIGHT: f64 = 1480.0;
pub const ROW_Y: f64 = 390.0;
pub const ROW_H: f64 = 90.0;
pub const VALUE_X: f64 = X + 560.0;
pub const NEXT_X: f64 = X + WIDTH - 100.0;
pub const BUTTON_Y: f64 = Y + HEIGHT - 125.0;
pub const MENU_ROW_H: f64 = 64.0;
pub const MENU_FOOT_H: f64 = 72.0;
pub const MENU_LIMIT: usize = 10;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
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

    pub const fn label(self, dirty: bool) -> &'static str {
        match self {
            Self::Refresh => "REFRESH",
            Self::Cancel => "CANCEL",
            Self::ApplyDone if dirty => "APPLY",
            Self::ApplyDone => "DONE",
        }
    }

    pub const fn bounds(self) -> Rect {
        let (left, right) = match self {
            Self::Refresh => (X + 45.0, X + 330.0),
            Self::Cancel => (X + WIDTH - 710.0, X + WIDTH - 405.0),
            Self::ApplyDone => (X + WIDTH - 365.0, X + WIDTH - 50.0),
        };
        [left, BUTTON_Y, right, BUTTON_Y + 75.0]
    }

    pub fn at(x: f64, y: f64) -> Option<Self> {
        Self::ALL
            .into_iter()
            .find(|action| contains(action.bounds(), x, y))
    }
}

pub const ROWS: [(&str, &str); 9] = [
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

pub const FOCUS_COUNT: usize = ROWS.len() + Action::ALL.len();

pub fn contains([x0, y0, x1, y1]: Rect, x: f64, y: f64) -> bool {
    (x0..x1).contains(&x) && (y0..y1).contains(&y)
}

pub fn row_bounds(row: usize) -> Rect {
    let top = ROW_Y + row as f64 * ROW_H;
    [X, top, X + WIDTH, top + ROW_H]
}

pub fn row_at(x: f64, y: f64) -> Option<(usize, bool)> {
    (0..ROWS.len())
        .find(|&row| contains(row_bounds(row), x, y))
        .map(|row| (row, x >= VALUE_X - 30.0))
}

pub const STATUS_Y: f64 = ROW_Y + ROW_H * ROWS.len() as f64 + 50.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MenuHit {
    Choice(usize),
    Previous,
    Next,
}

#[derive(Clone, Copy, Debug)]
pub struct MenuLayout {
    pub bounds: Rect,
    pub visible: usize,
}

impl MenuLayout {
    pub fn new(row: usize, visible: usize) -> Self {
        let height = visible as f64 * MENU_ROW_H + MENU_FOOT_H;
        let top = (row_bounds(row)[3])
            .min(BUTTON_Y - height - 15.0)
            .max(Y + 190.0);
        Self {
            bounds: [VALUE_X - 25.0, top, X + WIDTH - 10.0, top + height],
            visible,
        }
    }

    pub fn choice(self, index: usize) -> Rect {
        let [left, top, right, _] = self.bounds;
        let y = top + index as f64 * MENU_ROW_H;
        [left, y, right, y + MENU_ROW_H]
    }

    pub fn page(self, previous: bool) -> Rect {
        let [left, _, right, bottom] = self.bounds;
        let split = (left + right) / 2.0;
        let top = self.choice(self.visible)[1];
        if previous {
            [left, top, split, bottom]
        } else {
            [split, top, right, bottom]
        }
    }

    pub fn hit(self, x: f64, y: f64) -> Option<MenuHit> {
        if !contains(self.bounds, x, y) {
            return None;
        }
        let index = ((y - self.bounds[1]) / MENU_ROW_H) as usize;
        Some(if index < self.visible {
            MenuHit::Choice(index)
        } else if contains(self.page(true), x, y) {
            MenuHit::Previous
        } else {
            MenuHit::Next
        })
    }
}
