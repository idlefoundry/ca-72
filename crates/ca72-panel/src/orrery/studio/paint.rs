use super::*;
use motion::{Clock, Pose};
use resvg::tiny_skia::IntRect;

impl Pack {
    fn decode(&'static self) -> Arc<Decoded> {
        self.cache.get(|| {
            std::thread::scope(|scope| {
                let face = scope.spawn(|| {
                    let mut plate = Pixmap::decode_png(self.plate).expect("Cycles plate");
                    // The source plates show a selected page. Return that
                    // cap to rest before compositing the live selection.
                    for part in &self.manifest.controls {
                        let [x, y] = part.pos;
                        if !(part.id == "rail.panel" || part.id == "rail.keys") {
                            continue;
                        }
                        let [w, h] = part.size;
                        let stride = plate.width() as usize;
                        for row in (y - h / 2.) as usize..(y + h / 2.).ceil() as usize {
                            for col in (x - w / 2.) as usize..(x + w / 2.).ceil() as usize {
                                let at = (row * stride + col) * 4;
                                let pixel = &mut plate.data_mut()[at..at + 3];
                                let [r, g, b] = [pixel[0], pixel[1], pixel[2]];
                                if r.saturating_sub(b) < 37 {
                                    continue;
                                }
                                if part.id == "rail.keys" {
                                    pixel.copy_from_slice(&[g / 2, g, b.saturating_add(41)]);
                                } else if g > 65 {
                                    // Bronze plate, recessed lettering.
                                    pixel.copy_from_slice(&[
                                        g,
                                        g.saturating_add(6),
                                        g.saturating_add(9),
                                    ]);
                                } else {
                                    pixel.copy_from_slice(&[g / 4, g / 2, g]);
                                }
                            }
                        }
                    }
                    Arc::new(plate)
                });
                let sheet = Pixmap::decode_png(self.sheet).expect("Cycles sprites");
                let frames = self
                    .manifest
                    .sprites
                    .iter()
                    .map(|(name, c)| {
                        let [w, h] = c.cell;
                        let cells = (0..c.count)
                            .map(|i| {
                                let x = c.at[0] + i % c.cols * w;
                                let y = c.at[1] + i / c.cols * h;
                                let region = IntRect::from_xywh(x as i32, y as i32, w, h)
                                    .expect("cell dimensions");
                                Arc::new(sheet.clone_rect(region).expect("sprite bounds"))
                            })
                            .collect();
                        (name.as_str(), cells)
                    })
                    .collect();
                Decoded {
                    face: face.join().expect("decode plate"),
                    frames,
                }
            })
        })
    }
}

fn resize(image: &Arc<Pixmap>, w: u32, h: u32) -> Arc<Pixmap> {
    if (image.width(), image.height()) == (w, h) {
        Arc::clone(image)
    } else {
        Arc::new(skin::resample(image, w, h))
    }
}

struct Images {
    face: Arc<Pixmap>,
    frames: Frames,
}

impl Images {
    fn fit(raw: &Decoded, scale: f64, w: u32, h: u32) -> Self {
        let size = |d: u32| (f64::from(d) * scale).round().max(1.) as u32;
        // Scale each cell in isolation so no filter can sample its neighbour.
        std::thread::scope(|scope| {
            let face = scope.spawn(|| resize(&raw.face, w, h));
            let frames = raw
                .frames
                .iter()
                .map(|(&name, sequence)| {
                    let cells = sequence
                        .iter()
                        .map(|p| resize(p, size(p.width()), size(p.height())))
                        .collect();
                    (name, cells)
                })
                .collect();
            Self {
                face: face.join().expect("resize plate"),
                frames,
            }
        })
    }
}

pub(crate) struct Movement {
    instrument: Instrument,
    _originals: Arc<Decoded>,
    images: Arc<Images>,
    accessories: OnceLock<super::super::Accessories>,
    crew: crew::Crew,
    stage: Stage,
    clock: Clock,
    shown: Vec<Pose>,
    scale: f64,
}

type Rect = [i32; 4];

impl Movement {
    pub(crate) fn new(
        instrument: Instrument,
        scale: f64,
        background: &mut Pixmap,
        height: i32,
        old: Option<Self>,
    ) -> Self {
        let raw = instrument.pack().decode();
        let (w, h) = (background.width(), height.max(1) as u32);
        let s = scale * UNIT;
        let lanes = std::thread::available_parallelism()
            .map_or(1, |n| n.get().min(if w >= 2000 { 6 } else { 3 }));
        let images = Arc::new(Images::fit(&raw, s, w, h));
        let (crew, clock) = match old {
            Some(m) if m.instrument == instrument && m.crew.lanes() == lanes => (m.crew, m.clock),
            Some(m) if m.instrument == instrument => (crew::Crew::new(lanes), m.clock),
            _ => (crew::Crew::new(lanes), Clock::default()),
        };
        let face = images.face.data();
        background.data_mut()[..face.len()].copy_from_slice(face);
        let stage = Stage::interleaved(background, h as usize, crew.lanes());
        Self {
            instrument,
            _originals: raw,
            images,
            accessories: OnceLock::new(),
            crew,
            stage,
            clock,
            shown: Vec::new(),
            scale: s,
        }
    }
    pub(crate) fn accessories(&self) -> &super::super::Accessories {
        self.accessories.get_or_init(|| {
            super::super::SHEETS
                .iter()
                .copied()
                .filter(|(name, _)| matches!(*name, "wheel" | "toggle" | "rocker"))
                .map(|(name, bytes)| {
                    let src = Pixmap::decode_png(bytes).expect("performance control");
                    (name, raster::Atlas::new(name, &src, self.scale))
                })
                .collect()
        })
    }

    /// Use the cabinet's original, unscaled cap. The residual turn is
    /// measured from the rendered witness, just as on the face.
    pub(crate) fn dial(&self, angle: f64, alternate: bool, diameter: f64) -> Pixmap {
        let (id, index, turn, width) = match self.instrument {
            MarbleRun => {
                let index = ((angle / 6.25 + 24.).round() as usize).min(48);
                (
                    if alternate { "red" } else { "blue" },
                    index,
                    angle + 150. - index as f64 * 6.25,
                    168.,
                )
            }
            _ => {
                let id = if alternate && self.instrument == LigneClaire {
                    "filter_attack"
                } else {
                    "tune"
                };
                let part = self
                    .instrument
                    .manifest()
                    .controls
                    .iter()
                    .find(|p| p.id == id)
                    .expect("dial master");
                (id, 0, angle - part.zero, part.size[0])
            }
        };
        let source = &self._originals.frames[id][index];
        let side = (diameter * 1.25).ceil().max(1.) as u32;
        let mut image = Pixmap::new(side, side).expect("dial patch");
        let turn = raster::Turn::new(
            source,
            [f64::from(side) / 2.; 2],
            turn,
            0.,
            diameter / width,
        );
        for (y, row) in image
            .data_mut()
            .as_chunks_mut::<4>()
            .0
            .chunks_mut(side as usize)
            .enumerate()
        {
            turn.row(row, y);
        }
        image
    }
    pub(crate) fn restore(&self, frame: &mut Pixmap, bg: &Pixmap, clip: Rect) {
        self.stage.restore(frame, bg, clip);
    }
    pub(crate) fn draw(&mut self, scene: &Scene, input: Input, now: Instant) -> Vec<Rect> {
        let poses = self.clock.poses(self.instrument, scene, input, now);
        let scale = self.scale;
        let bounds = |p: &Pose| p.rect(&self.images, scale);
        let mut dirty = Vec::new();
        for i in 0..poses.len().max(self.shown.len()) {
            let before = self.shown.get(i);
            let after = poses.get(i);
            if before != after {
                dirty.extend(
                    before
                        .into_iter()
                        .chain(after)
                        .filter(|p| p.visible)
                        .map(bounds),
                );
            }
        }
        self.shown = poses;
        if dirty.is_empty() {
            return dirty;
        }
        let dirty = crate::render::merged_parts(dirty);
        let images = Arc::clone(&self.images);
        let plan: Vec<_> = self
            .shown
            .iter()
            .copied()
            .filter(|p| p.visible)
            .filter_map(|p| {
                let r = bounds(&p);
                dirty.iter().any(|&d| overlap(r, d)).then_some((p, r))
            })
            .collect();
        let changes = dirty.clone();
        let st = &mut self.stage;
        let (w, height, lanes) = (st.width, st.height, self.crew.lanes());
        let work: crew::Work<Vec<[u8; 4]>> = Arc::new(move |i, pixels| {
            let first = |y: usize| y + (i + lanes - y % lanes) % lanes;
            let src = images.face.data().as_chunks::<4>().0;
            for &[l, t, r, b] in &changes {
                let lo = first(t.max(0) as usize);
                let hi = (b.max(0) as usize).min(height);
                if lo >= hi {
                    continue;
                }
                let left = l.clamp(0, w as i32) as usize;
                let right = r.clamp(0, w as i32) as usize;
                for y in (lo..hi).step_by(lanes) {
                    let j = y / lanes * w;
                    pixels[j + left..j + right].copy_from_slice(&src[y * w + left..y * w + right]);
                }
                for &(p, rect) in &plan {
                    if !overlap(rect, [l, lo as i32, r, hi as i32]) {
                        continue;
                    }
                    let a = left.max(rect[0].max(0) as usize);
                    let z = right.min(rect[2].max(0) as usize);
                    if a >= z {
                        continue;
                    }
                    let cells = &images.frames[p.name];
                    let k = p.frame.floor() as usize;
                    let img = &cells[k];
                    let rotation = p.turn.map(|degrees| {
                        raster::Turn::new(
                            img,
                            [p.at[0] * scale - a as f64, p.at[1] * scale],
                            degrees,
                            if p.name == "rotor" { 104. * scale } else { 0. },
                            p.zoom,
                        )
                    });
                    let from = img.data().as_chunks::<4>().0;
                    let alpha = (p.frame.fract() * 256.).round() as u64;
                    let next = if alpha > 0 {
                        cells[(k + 1) % cells.len()].data().as_chunks::<4>().0
                    } else {
                        &[]
                    };
                    for y in (first(lo.max(rect[1].max(0) as usize))
                        ..hi.min(rect[3].max(0) as usize))
                        .step_by(lanes)
                    {
                        let start = y / lanes * w;
                        let row = &mut pixels[start + a..start + z];
                        if let Some(turn) = &rotation {
                            turn.row(row, y);
                        } else {
                            let j = (y as i32 - rect[1]) as usize * img.width() as usize
                                + (a as i32 - rect[0]) as usize;
                            if alpha == 0 {
                                raster::over(row, &from[j..]);
                            } else {
                                raster::dissolve(row, &from[j..], &next[j..], alpha);
                            }
                        }
                    }
                }
            }
        });
        st.stripes = self.crew.run(std::mem::take(&mut st.stripes), &work);
        dirty
    }
}

fn overlap([l, t, r, b]: Rect, [x, y, u, v]: Rect) -> bool {
    l < u && r > x && t < v && b > y
}

impl Pose {
    fn rect(&self, images: &Images, s: f64) -> Rect {
        let img = &images.frames[self.name][0];
        let (w, h) = (img.width() as i32, img.height() as i32);
        let [x, y] = self.at.map(|p| p * s);
        if self.turn.is_some() {
            let radius = f64::from(w) * self.zoom * 0.5 + 1.;
            return [
                (x - radius).floor() as i32,
                (y - radius).floor() as i32,
                (x + radius).ceil() as i32,
                (y + radius).ceil() as i32,
            ];
        }
        let x = (x - f64::from(w) * 0.5).round() as i32;
        let y = (y - f64::from(h) * 0.5).round() as i32;
        [x, y, x + w, (y + h).min((self.bottom * s).round() as i32)]
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Lettering, Renderer};

    #[test]
    fn live_editors_share_clean_cells_and_release_them_after_resizing() {
        for face in Instrument::ALL {
            let instrument = face.pack();
            let raw = instrument.decode();
            let observer = Arc::downgrade(&raw);
            assert_eq!((raw.face.width(), raw.face.height()), (3840, face.height()));
            for (part, frames) in &raw.frames {
                for (i, frame) in frames.iter().enumerate() {
                    let w = frame.width() as usize;
                    let h = frame.height() as usize;
                    let border = frame
                        .data()
                        .chunks_exact(4)
                        .enumerate()
                        .filter(|(j, _)| {
                            j / w == 0 || j / w == h - 1 || j % w == 0 || j % w == w - 1
                        })
                        .map(|(_, p)| p[3])
                        .max();
                    assert_eq!(border, Some(0), "{face:?} {part} frame {i}");
                }
            }
            let open = || {
                Renderer::with_pack(
                    Look::mechanical(face),
                    Lettering::Standard,
                    1001. / art::W,
                    1.,
                )
            };
            let now = Instant::now();
            let scene = Scene::default();
            let input = Input::default();
            let mut a = open();
            let mut b = open();
            assert!(a.render_at(&scene, input, now));
            assert!(b.render_at(&scene, input, now));
            assert_eq!(Arc::strong_count(&raw), 3);
            drop(raw);
            let mut changed = scene.clone();
            for id in [
                "cutoff",
                "mod_wheel",
                "filter_mod",
                "pitch_wheel",
                "osc1_waveform",
            ] {
                changed.values[controls::index(id).unwrap()] = 0.85;
            }
            changed.performance.held[0] = 1 << 42;
            changed.performance.tempo = 96.;
            changed.velocity_lit = 8;
            assert!(a.render_at(&changed, input, now));
            assert!(a.frame().data() != b.frame().data(), "{face:?}");
            assert!(a.render_at(&scene, input, now));
            assert!(
                a.frame().data() == b.frame().data(),
                "{face:?} left a trail"
            );
            drop(b);
            a.rescale(823. / art::W, 1.);
            assert!(a.render_at(&scene, input, now));
            assert_eq!(observer.strong_count(), 1);
            drop(a);
            assert!(observer.upgrade().is_none(), "{face:?} retained RGBA");
        }
    }
}
