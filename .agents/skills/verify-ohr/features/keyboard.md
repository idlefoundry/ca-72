# Playing from the keyboard

The standalone can play from its on-screen piano or a typing keyboard. The
on-screen key reflects a local held note and releases when the input ends.

## Sub-features

- `keyboard-pointer` plays and releases a note from the on-screen keyboard.
- `keyboard-typing` enables **TYPING**, holds `A` for C3, then releases it.
- `keyboard-octave` shifts the typing layout with `Z` and `X`.

## How to get to it (user POV)

Open Ohr standalone and choose **KEYS**. Click a piano key or enable **TYPING**
(the keyboard icon by **TEMPO**) and press a letter. Use `Z` or `X` to shift the
typing octave. **PANIC** releases notes.

## Driving it with X11

**Preconditions.** Launch and dismiss first-run notes. Show **KEYS**, start with
TYPING off and keep the main window focused. Coordinate examples are for the
Classic 1333 × 761 outer window. Locate the equivalent controls if the layout differs.

- **Pointer.** Capture `ohr_shot pointer-up`. Run
  `xdotool mousemove --window "$ohr_window" 186 690 mousedown 1`, capture
  `ohr_shot pointer-held`, then `xdotool mouseup 1` and `ohr_shot pointer-released`.
  The first white key changes appearance while held and returns on release.
- **Typing.** Run `ohr_click TYPING 242 27`, move the pointer off the rail with
  `xdotool mousemove --window "$ohr_window" 30 45`, and check the header shows
  A's starting note at C3. Focus with `xdotool windowfocus --sync "$ohr_window"`.
  Run `xdotool keydown a`, capture `ohr_shot typing-held`, then
  `xdotool keyup a` and capture `ohr_shot typing-released`. Check the C3 key
  against a frame taken before keydown.
- **Octave.** Run `xdotool key x` and capture `ohr_shot octave-up`.
  The header should show C4 for A, and the C4 key should respond to a new
  `keydown a` and `keyup a` pair. Run `xdotool key z` to return to C3.

## Gotchas

- Allow a repaint between each gesture and screenshot. Send keyup or mouseup even
  if a capture fails, or close the private session.
- Text entry takes priority over TYPING. The visible keyboard range and typing
  octave are independent. Confirm the note is inside the visible range for a
  visual assertion.
- This journey proves visual response. For sound, add a controlled audio output and
  capture the note onset and release. A physical MIDI controller is a separate input route.
