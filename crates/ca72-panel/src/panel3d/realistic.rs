//! The built-in REALISTIC cabinet uses unprinted plates, so the editor owns
//! every legend, actuator, readout and hit target at every window scale.
use super::{
    FaceRect, LampParams, Manifest, composite_clipped, extract_cell_lit_into,
    render_knob_smooth_into, render_lamp_params, studio_light_gain,
};
use crate::art::{self, Layer};
use crate::controls::Mark;
use crate::render::Scene;
use crate::skin::Part;
use crate::strip::Rail;
use resvg::tiny_skia::{FilterQuality, IntRect, Pixmap, PixmapPaint, Transform};
use std::sync::OnceLock;

fn manifest() -> &'static Manifest {
    static PACK: OnceLock<Manifest> = OnceLock::new();
    PACK.get_or_init(|| {
        serde_json::from_str(include_str!("../../assets/cycles3d/manifest.json"))
            .expect("built-in panel dimensions")
    })
}

// The large angle strips are immutable and shared by all open editors.
// Decode the keyboard and each wheel only when first shown.
macro_rules! picture {
    ($file:literal) => {{
        static IMAGE: OnceLock<Pixmap> = OnceLock::new();
        IMAGE.get_or_init(|| {
            Pixmap::decode_png(include_bytes!(concat!(
                "../../assets/cycles3d/",
                $file,
                ".png"
            )))
            .expect("built-in panel artwork")
        })
    }};
}

pub(crate) fn plate(dst: &mut Pixmap, src: &Pixmap, y: i32, height: u32) {
    let sx = dst.width() as f32 / src.width() as f32;
    let sy = height as f32 / src.height() as f32;
    dst.draw_pixmap(
        0,
        0,
        src.as_ref(),
        &PixmapPaint {
            quality: FilterQuality::Bicubic,
            ..Default::default()
        },
        Transform::from_scale(sx, sy).post_translate(0., y as f32),
        None,
    );
}

fn upper() -> &'static Pixmap {
    picture!("live/upper")
}

pub(crate) fn cabinet(dst: &mut Pixmap, foot: i32, scale: f64) {
    let rail_end = ((art::PANEL_H + crate::strip::RAIL) * scale).round() as i32;
    dst.fill(resvg::tiny_skia::Color::from_rgba8(33, 31, 29, 255));
    plate(dst, upper(), 0, foot as u32);
    // The rail itself is inserted by the strip renderer, which knows whether
    // the host has effects. Keep an opaque backing at fractional boundaries.
    let end = dst.height();
    plate(
        dst,
        picture!("live/global"),
        rail_end,
        end - rail_end as u32,
    );
}

pub(crate) fn rail(dst: &mut Pixmap, rail: Rail, scale: f64) {
    let src = match rail {
        Rail::Plugin => picture!("live/plugin"),
        Rail::Effects => picture!("live/standalone"),
    };
    let height =
        ((art::PANEL_H + crate::strip::RAIL) * scale).round() - (art::PANEL_H * scale).round();
    plate(dst, src, 0, height as u32);
}

/// The preset drawer shares the rail's glass, engraved caps and lighting.
pub fn preset_drawer(scale: f64) -> crate::presets::DrawerRenderer {
    crate::presets::DrawerRenderer::with_plate(
        scale,
        Some(std::borrow::Cow::Borrowed(picture!("live/presets"))),
    )
}

pub(crate) fn lit_tab() -> &'static Pixmap {
    picture!("live/tab-lit")
}

pub(crate) fn satin() -> &'static Pixmap {
    static METAL: OnceLock<Pixmap> = OnceLock::new();
    METAL.get_or_init(|| {
        upper()
            .clone_rect(IntRect::from_xywh(540, 250, 740, 740).expect("nonempty satin sample"))
            .expect("satin sample inside the plate")
    })
}

type Patch = (i32, i32, Pixmap);

fn placed_into(
    src: &Pixmap,
    center: (f64, f64),
    anchor: [f32; 2],
    scale: f64,
    size: f64,
    reuse: Option<Pixmap>,
) -> Option<Patch> {
    let k = scale * size / f64::from(manifest().face.px_per_unit);
    let w = (f64::from(src.width()) * k).round().max(1.) as u32;
    let h = (f64::from(src.height()) * k).round().max(1.) as u32;
    let mut out = match reuse {
        Some(mut p) if p.width() == w && p.height() == h => {
            p.data_mut().fill(0);
            p
        }
        _ => Pixmap::new(w, h)?,
    };
    plate(&mut out, src, 0, h);
    Some((
        (center.0 * scale - f64::from(anchor[0]) * k).round() as i32,
        (center.1 * scale - f64::from(anchor[1]) * k).round() as i32,
        out,
    ))
}

/// Copy a rectangular cell `(ox, oy, cw, ch)` from `atlas` into `dst`, reusing its allocation.
fn copy_atlas_cell_into(
    atlas: &Pixmap,
    ox: u32,
    oy: u32,
    cw: u32,
    ch: u32,
    dst: &mut Option<Pixmap>,
) -> Option<()> {
    let reuse = dst
        .as_ref()
        .is_some_and(|p| p.width() == cw && p.height() == ch);
    if !reuse {
        *dst = Pixmap::new(cw, ch);
    }
    let out = dst.as_mut()?;
    let aw = atlas.width() as usize * 4;
    let row_bytes = cw as usize * 4;
    let src = atlas.data();
    let dst_data = out.data_mut();
    for y in 0..ch as usize {
        let s_off = (oy as usize + y) * aw + ox as usize * 4;
        let d_off = y * row_bytes;
        dst_data[d_off..d_off + row_bytes].copy_from_slice(&src[s_off..s_off + row_bytes]);
    }
    Some(())
}

pub(crate) fn hardware_into(
    layer: &Layer,
    scale: f64,
    scratch: &mut Option<Pixmap>,
    reuse: Option<Pixmap>,
) -> Option<Patch> {
    let (x, y) = layer.origin;
    if let Some(wheel) = &layer.wheel {
        let (atlas, span) = match wheel.mark {
            Mark::Line => (picture!("live/pitch"), 70.),
            Mark::Dot => (picture!("live/mod"), 76.),
        };
        let frame = ((0.5 + wheel.turn / span).clamp(0., 1.) * 48.).round() as u32;
        copy_atlas_cell_into(
            atlas,
            (frame % 7) * 128,
            (frame / 7) * 306,
            128,
            306,
            scratch,
        )?;
        let cell = scratch.as_ref()?;
        return placed_into(cell, (x, y), [64., 153.], scale, 1., reuse);
    }
    let sp = layer.sprites.first()?;
    let (key, atlas, index, ratio) = match sp.part {
        Part::Knob => ("knob_std", picture!("knob-std-atlas"), 0, 1.),
        Part::KnobBig => ("knob_big", picture!("knob-big-atlas"), 0, 1.),
        Part::Pointer if sp.size.0 * crate::skin::POINTER_BODY < 90. => (
            "knob_pointer_small",
            picture!("knob-pointer-small-atlas"),
            0,
            1.,
        ),
        Part::Pointer => ("knob_pointer", picture!("knob-pointer-atlas"), 0, 1.),
        Part::RockerBlue | Part::RockerOrange | Part::RockerIvory => {
            let p = layer.paddle.as_ref()?;
            let (name, atlas) = match (sp.part, p.deg != 0.) {
                (Part::RockerBlue, true) => {
                    ("rocker_vert_blue", picture!("rocker-vert-blue-atlas"))
                }
                (Part::RockerBlue, false) => {
                    ("rocker_horiz_blue", picture!("rocker-horiz-blue-atlas"))
                }
                (Part::RockerIvory, _) => {
                    ("rocker_horiz_ivory", picture!("rocker-horiz-ivory-atlas"))
                }
                (_, true) => ("rocker_vert_red", picture!("rocker-vert-red-atlas")),
                (_, false) => ("rocker_horiz_red", picture!("rocker-horiz-red-atlas")),
            };
            (name, atlas, u32::from(p.on), p.pw / 112.)
        }
        Part::Power => (
            "rocker_power",
            picture!("rocker-power-atlas"),
            u32::from(sp.flip.1),
            sp.size.1 / 124.,
        ),
        Part::ToggleUp | Part::ToggleMid | Part::ToggleDown => {
            let i = match sp.part {
                Part::ToggleUp => 2,
                Part::ToggleMid => 1,
                _ => 0,
            };
            if sp.deg == 0. {
                ("toggle_vert", picture!("toggle-vert-atlas"), i, 1.)
            } else {
                ("toggle_horiz", picture!("toggle-horiz-atlas"), 2 - i, 1.)
            }
        }
        _ => return None,
    };
    let spec = &manifest().sprites[key];
    let mut gain = studio_light_gain([x as f32, y as f32], art::W as f32, art::H as f32);
    if !layer.over.is_empty() {
        gain *= 0.5;
    }
    if let (Some(start), Some(end)) = (spec.angles_deg.first(), spec.angles_deg.last()) {
        let v = (sp.deg as f32 - start) / (end - start);
        render_knob_smooth_into(atlas, spec, v.clamp(0., 1.), gain, scratch);
    } else {
        extract_cell_lit_into(atlas, spec, index, gain, scratch);
    }
    let pixels = scratch.as_ref()?;
    placed_into(
        pixels,
        (x + sp.at.0, y + sp.at.1),
        spec.anchor,
        scale,
        ratio,
        reuse,
    )
}

pub(crate) fn is_hardware_layer(layer: &Layer) -> bool {
    if layer.wheel.is_some() {
        return true;
    }
    let Some(sp) = layer.sprites.first() else {
        return false;
    };
    matches!(
        sp.part,
        Part::Knob
            | Part::KnobBig
            | Part::Pointer
            | Part::RockerBlue
            | Part::RockerOrange
            | Part::RockerIvory
            | Part::Power
            | Part::ToggleUp
            | Part::ToggleMid
            | Part::ToggleDown
    ) && (!matches!(
        sp.part,
        Part::RockerBlue | Part::RockerOrange | Part::RockerIvory
    ) || layer.paddle.is_some())
}

// Shade the existing dark glass in linear light. The damage includes the
// falloff beyond the bezel, so switching a lamp off clears its entire halo.
pub(crate) fn lamps(
    scale: f64,
    scene: &Scene,
    previous: Option<&Scene>,
    mut draw: impl FnMut(LampParams, f32, FaceRect),
) {
    let face = &manifest().face;
    let k = scale as f32 / face.px_per_unit;
    for source in &manifest().lamps {
        let drive = |s: &Scene| {
            if source.id == "power" {
                if s.power { source.default_drive } else { 0. }
            } else {
                s.overload as f32
            }
        };
        let level = drive(scene);
        if previous.is_some_and(|old| drive(old) == level) || (previous.is_none() && level == 0.) {
            continue;
        }
        let mut lamp = LampParams::from_spec(source);
        lamp.pos = [
            (source.pos[0] - face.faceplate_rect_px[0]) * k,
            source.pos[1] * k,
        ];
        lamp.dome_r *= k;
        lamp.bezel_outer_r *= k;
        draw(lamp, level, lamp.dirty_rect());
    }
}

pub(crate) fn light(dst: &mut Pixmap, scale: f64, scene: &Scene, [x0, y0, x1, y1]: [i32; 4]) {
    let clip = FaceRect { x0, y0, x1, y1 };
    lamps(scale, scene, None, |lamp, drive, area| {
        if clip.intersects(area) {
            render_lamp_params(dst, lamp, drive, clip)
        }
    });
}

fn keys() -> &'static Pixmap {
    picture!("live/keys")
}

/// The travel atlas stores only differences from rest. Reconstruct each face
/// before scaling so its grain survives the change in lighting. The physical
/// key shapes stay fixed even at the limits of MIDI transposition.
fn shade_key(patch: &mut Pixmap, left: u32, top: u32, index: usize) {
    use crate::keyboard::{AREA, Scene, rect, white_shape};
    let root = Scene::default().root;
    let note = root + index as u8;
    let [x0, y0, x1, y1] = rect(root, note).expect("physical key");
    let shape = white_shape(root, note);
    let rest = keys();
    let dx = (AREA[2] - AREA[0]) / f64::from(rest.width());
    let dy = (AREA[3] - AREA[1]) / f64::from(rest.height());
    let stride = patch.width() as usize;
    for (row, pixels) in patch.data_mut().chunks_exact_mut(4 * stride).enumerate() {
        let y = AREA[1] + (f64::from(top) + row as f64 + 0.5) * dy;
        let (l, r) = match shape {
            Some(s) if y < s[2][1] => (s[0][0], s[1][0]),
            _ => (x0, x1),
        };
        let travel = ((y - y0) / (y1 - y0)).clamp(0., 1.);
        let start = ((top as usize + row) * rest.width() as usize + left as usize) * 4;
        for (col, pixel) in pixels.chunks_exact_mut(4).enumerate() {
            let x = AREA[0] + (f64::from(left) + col as f64 + 0.5) * dx;
            if !(l..r).contains(&x) || !(y0..y1).contains(&y) {
                // A travel crop can overlap a neighbour held in the same chord.
                pixel.fill(0);
                continue;
            }
            if pixel[3] == 0 {
                let i = start + 4 * col;
                pixel.copy_from_slice(&rest.data()[i..i + 4]);
            }
            let edge = (x - l).min(r - x);
            if shape.is_some() {
                // The front sinks farther than the hinge. Occlusion deepens
                // along the exposed side walls and under the rounded lip.
                let side = (1. - edge / (4. + 7. * travel)).max(0.);
                let lip = (1. - (y1 - y) / 10.).max(0.);
                let gain = 0.77 - 0.16 * travel - 0.25 * side * side - 0.28 * lip;
                for (c, warmth) in pixel.iter_mut().zip([1., 0.97, 0.93]) {
                    *c = (f64::from(*c) * gain * warmth).round() as u8;
                }
            } else {
                // Tilting the glossy black face brings the studio light
                // into view. Keep its bevel and steep front facet dark.
                let bevel = (edge / 5.).min(1.);
                let front = ((y1 - y - 17.) / 7.).clamp(0., 1.);
                let across = (x - l) / (r - l);
                let light = (38. + 46. * travel - 12. * across) * bevel * front;
                for c in &mut pixel[..3] {
                    *c = (f64::from(*c) * 0.78 + light).round() as u8;
                }
            }
        }
    }
}

/// The rest position and the individual pressed-key patches share the
/// editor's keyboard coordinates. Accidentals sit above naturals in chords.
pub(crate) struct Keybed {
    rest: Pixmap,
    travel: &'static Pixmap,
    patches: [Option<Patch>; crate::keyboard::KEYS],
    x: i32,
    y: i32,
}

impl Keybed {
    pub(crate) fn new(scale: f64) -> Self {
        let [l, t, r, b] = crate::keyboard::AREA;
        let px = |v: f64| (v * scale).round() as i32;
        let (x, y) = (px(l), px(t) - px(art::PANEL_H));
        let (w, h) = ((px(r) - x) as u32, (px(b) - px(t)) as u32);
        let mut rest = Pixmap::new(w, h).expect("keyboard at window scale");
        plate(&mut rest, keys(), 0, h);
        Self {
            rest,
            // Decode alongside the keybed so a first note never decodes a PNG.
            travel: picture!("live/travel"),
            patches: std::array::from_fn(|_| None),
            x,
            y,
        }
    }

    pub(crate) fn over(
        &mut self,
        dst: &mut Pixmap,
        scene: &crate::keyboard::Scene,
        [x0, y0, x1, y1]: [i32; 4],
    ) {
        let clip = FaceRect { x0, y0, x1, y1 };
        composite_clipped(dst, &self.rest, self.x, self.y, clip);
        if scene.held == [0, 0] {
            return;
        }
        static FRAMES: OnceLock<Vec<[u32; 5]>> = OnceLock::new();
        let frames = FRAMES.get_or_init(|| {
            serde_json::from_str(include_str!("../../assets/cycles3d/live/travel.json"))
                .expect("key positions")
        });
        let atlas = self.travel;
        let sx = f64::from(self.rest.width()) / f64::from(atlas.width());
        let sy = f64::from(self.rest.height()) / f64::from(atlas.height() / 3);
        for accidentals in [false, true] {
            for (i, &[l, t, r, b, row]) in frames.iter().enumerate() {
                let n = usize::from(scene.root) + i;
                if (row == 2) != accidentals
                    || n >= 128
                    || scene.held[n / 64] & (1 << (n % 64)) == 0
                {
                    continue;
                }
                let (x, y, pixels) = self.patches[i].get_or_insert_with(|| {
                    let rect = IntRect::from_xywh(
                        l as i32,
                        (t + row * (atlas.height() / 3)) as i32,
                        r - l,
                        b - t,
                    )
                    .expect("nonempty key");
                    let mut patch = atlas.clone_rect(rect).expect("key within travel atlas");
                    shade_key(&mut patch, l, t, i);
                    let left = (f64::from(l) * sx).round() as i32;
                    let top = (f64::from(t) * sy).round() as i32;
                    let width = (f64::from(r) * sx).round() as i32 - left;
                    let height = (f64::from(b) * sy).round() as i32 - top;
                    let mut out = Pixmap::new(width as u32, height as u32)
                        .expect("pressed key at window scale");
                    plate(&mut out, &patch, 0, height as u32);
                    (self.x + left, self.y + top, out)
                });
                composite_clipped(dst, pixels, *x, *y, clip);
            }
        }
    }
}

/// Use narrower legend spacing on the metal face, especially between the
/// OSC. 3 switch and range scale. Numerals keep their dial coordinates.
pub(crate) fn silkscreen(ink: &str) -> String {
    ink.replace(
        &format!("scale({} 1)", crate::svg::N(art::STRETCH)),
        "scale(1 1)",
    )
    .replace(
        "stroke-width='0.7' paint-order='stroke'",
        "stroke-width='0.4' paint-order='stroke'",
    )
}

/// Reuse all menu measurements, hit boxes and selection marks. Only the
/// face, header, edge and inactive ink change on the hardware finish.
pub(crate) fn dress_menu(menu: &mut Layer) {
    let paint = r#"<defs>
        <linearGradient id='satin' x1='0' y1='0' x2='1' y2='1'>
        <stop stop-color='#343331'/><stop offset='.4' stop-color='#282725'/><stop offset='1' stop-color='#1c1b1a'/>
        </linearGradient>
        <linearGradient id='recess' x1='0' y1='0' x2='0' y2='1'>
        <stop stop-color='#040403'/><stop offset='.12' stop-color='#0b110e'/><stop offset='1' stop-color='#161715'/>
        </linearGradient></defs>"#;
    let ink = menu
        .body
        .replace("fill='#1f2228'", "fill='url(#satin)'")
        .replace("fill='#14161a'", "fill='url(#recess)'")
        .replace("stroke='#4a4640'", "stroke='#756753'")
        .replace("fill='#8a909c'", "fill='#b6ab97'")
        .replace("fill='#3a3022'", "fill='#654326'");
    menu.body = format!("{paint}{ink}");
}
