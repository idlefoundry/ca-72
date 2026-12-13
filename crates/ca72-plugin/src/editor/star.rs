//! Editor-only input and presentation of the GitHub card.

use super::{Editing, Instant, MouseButton, MouseEvent};
use ca72_panel::star::{Card, Hit};
use plugin_kit_update::star::{Scene, StarPrompt};

pub(super) struct Star {
    prompt: StarPrompt,
    pub(super) card: Option<Card>,
    resume: Resume,
}

// The shared clock handles the first showing. If a drawer interrupts an
// already visible question, give the player the same quiet interval again.
enum Resume {
    Ready,
    Covered,
    Waiting(Instant),
}

impl Star {
    pub(super) fn can_dismiss(&self) -> bool {
        self.card.is_some()
            && matches!(
                self.prompt.scene(),
                Scene::Prompt { .. } | Scene::Thanks { .. }
            )
    }

    pub(super) fn new(prompt: StarPrompt) -> Self {
        Self {
            prompt,
            card: None,
            resume: Resume::Ready,
        }
    }

    fn cover(&mut self) {
        if !matches!(self.resume, Resume::Ready)
            || matches!(self.prompt.scene(), Scene::Prompt { .. })
        {
            self.resume = Resume::Covered;
        }
        self.prompt.set_blocked(true);
    }

    fn tick(&mut self, blocked: bool, now: Instant) {
        if blocked {
            self.cover();
        } else {
            match self.resume {
                Resume::Covered => self.resume = Resume::Waiting(now),
                Resume::Waiting(start)
                    if now.saturating_duration_since(start)
                        >= crate::update::star_config().idle_before_showing =>
                {
                    self.resume = Resume::Ready
                }
                _ => {}
            }
            self.prompt
                .set_blocked(!matches!(self.resume, Resume::Ready));
        }
        self.prompt.tick(now);
    }
}

impl Editing {
    fn star_blocked(&self) -> bool {
        if self.star.is_none() {
            return false;
        }
        self.whats_new.is_some()
            || self.standalone_dialog_open()
            || self.browser.open
            || self.browser.sliding()
            || self.lower.open
            || self.lower.sliding()
            || self.expression_open
            || self.modulating.open
            || self.fx_view.list_open()
            || self.learning.holds_keys(&self.params.midi_map)
            || self.learning.list
            || self.mapping_on()
            || self.typing.is_some()
            || self.knob_entry.is_some()
            || self.macro_view.typing.is_some()
            || self.ultra_note
            // A MIDI Learn notice can outlast the armed control. Ordinary
            // hover tips, popups and cords paint underneath the card.
            || self.scene.note.is_some()
            || self.scene.learning.is_some()
            || self.strip_scene.learning.is_some()
            || !self.scene.marks.is_empty()
    }

    fn panel_drag_active(&self) -> bool {
        self.dragging() || self.modulating.patching.is_some() || self.modulating.depth.is_some()
    }

    pub(super) fn tick_star(&mut self, seen: bool, now: Instant) {
        // A held gesture keeps the editor busy without covering a visible card.
        if self.star.is_some() && (self.panel_drag_active() || self.playing.held() != [0; 2]) {
            self.star_activity(now);
        }
        let blocked = !seen || self.star_blocked();
        if let Some(star) = &mut self.star {
            star.tick(blocked, now);
        }
    }

    pub(super) fn star_activity(&mut self, now: Instant) {
        let blocked = self.star_blocked();
        if let Some(star) = &mut self.star {
            if blocked {
                star.cover();
            }
            star.prompt.record_activity(now);
            if let Resume::Waiting(start) = &mut star.resume {
                *start = now;
            }
        }
    }

    /// Recheck after the editor has opened a dialog or drawn a MIDI notice
    /// in this very frame. Both showing and removing the card need repainting.
    pub(super) fn update_star_card(&mut self) -> bool {
        let blocked = self.star_blocked();
        let Some(star) = &mut self.star else {
            return false;
        };
        if blocked {
            star.cover();
        }
        let scene = star.prompt.scene();
        if matches!(scene, Scene::Hidden) {
            return star.card.take().is_some();
        }
        if self.composed.is_some() && star.card.as_ref().is_some_and(|c| c.scene() == &scene) {
            return false;
        }
        star.card = Card::new(scene, &self.renderer, self.dpr);
        true
    }

    pub(super) fn star_escape(&mut self) -> bool {
        if let Some(star) = &mut self.star
            && star.can_dismiss()
        {
            star.prompt.press_dismiss();
            return true;
        }
        false
    }

    pub(super) fn star_mouse(&mut self, event: &MouseEvent, now: Instant) -> bool {
        if self.panel_drag_active() {
            return false;
        }
        let Some(star) = &mut self.star else {
            return false;
        };
        let Some(card) = &star.card else { return false };
        let (x, y) = match event {
            MouseEvent::CursorMoved { position, .. } => (position.x, position.y),
            MouseEvent::ButtonPressed { .. } | MouseEvent::WheelScrolled { .. } => self.pointer,
            _ => return false,
        };
        let Some(hit) = card.hit(x * self.dpr, y * self.dpr) else {
            return false;
        };
        // Keep consuming presses until the old pixels have been repainted.
        // A newly opened dialog, however, already owns the pointer.
        if matches!(star.prompt.scene(), Scene::Hidden) {
            if self.star_blocked() {
                return false;
            }
            if let MouseEvent::CursorMoved { position, .. } = event {
                self.pointer = (position.x, position.y);
            }
            return true;
        }
        if matches!(event, MouseEvent::CursorMoved { .. }) {
            self.pointer = (x, y);
            self.hover = None;
            self.tempo_hover = None;
            self.playing.hover = None;
        }
        if matches!(
            event,
            MouseEvent::ButtonPressed {
                button: MouseButton::Left,
                ..
            }
        ) {
            match hit {
                Hit::Star => star.prompt.press_star(now),
                Hit::Dismiss => star.prompt.press_dismiss(),
                Hit::Body => {}
            }
        }
        true
    }
}
