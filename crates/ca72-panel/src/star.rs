//! The GitHub card sits in the top right of the viewport, independent of
//! where a skin starts its panel. Paint and hit testing share physical pixels.

use crate::fonts::{FAMILY, Fonts, Weight};
use crate::svg::{N, escape};
use crate::{Pixmap, Renderer};
use plugin_kit_update::star::Scene;
use resvg::tiny_skia::{PixmapPaint, Transform};

const WIDTH: f64 = 800.0;
const MARGIN: f64 = 30.0;
const STAR: [f64; 4] = [40.0, 162.0, 464.0, 84.0];
const DISMISS: [f64; 4] = [526.0, 162.0, 234.0, 84.0];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Hit {
    Star,
    Dismiss,
    Body,
}

/// Rasterize once per scene or size change. A hidden prompt has no card.
#[derive(Debug)]
pub struct Card {
    scene: Scene,
    image: Pixmap,
    x: i32,
    y: i32,
    scale: f64,
}

impl Card {
    pub fn new(scene: Scene, renderer: &Renderer, dpr: f64) -> Option<Self> {
        let height = match scene {
            Scene::Hidden => return None,
            Scene::Prompt { .. } => 286.0,
            Scene::Starring { .. } => 132.0,
            Scene::Thanks { .. } => 164.0,
        };
        let scale = renderer.scale().max(0.35 * dpr) * renderer.lettering().text();
        let y = (MARGIN * scale).round() as i32;
        let mut image = Pixmap::new(
            (WIDTH * scale).ceil() as u32,
            (height * scale).ceil() as u32,
        )?;
        let x = renderer.frame().width() as i32 - image.width() as i32 - y;
        let fonts = renderer.fonts();
        let (r, g, b) = renderer.look().colours.lamp.unwrap_or((240, 170, 68));
        let svg = format!(
            "<svg xmlns='http://www.w3.org/2000/svg' width='{WIDTH}' height='{height}'>
             <rect x='4' y='9' width='792' height='{}' rx='25' fill='#000' opacity='.38'/>
             <rect x='4' y='3' width='792' height='{}' rx='24' fill='#1f2228' stroke='#72634e' stroke-width='3'/>
             <rect x='41' y='30' width='7' height='45' rx='3' fill='#{r:02x}{g:02x}{b:02x}'/>
             <g font-family='{FAMILY}' fill='#ebe6d8'>{}</g></svg>",
            height - 10.0, height - 13.0, content(&scene, fonts)
        );
        let options = resvg::usvg::Options {
            fontdb: fonts.database(),
            ..Default::default()
        };
        let tree = resvg::usvg::Tree::from_str(&svg, &options).expect("the card's SVG parses");
        resvg::render(
            &tree,
            Transform::from_scale(scale as f32, scale as f32),
            &mut image.as_mut(),
        );
        Some(Self {
            scene,
            image,
            x,
            y,
            scale,
        })
    }

    pub fn scene(&self) -> &Scene {
        &self.scene
    }

    pub fn draw(&self, frame: &mut Pixmap) {
        frame.draw_pixmap(
            self.x,
            self.y,
            self.image.as_ref(),
            &PixmapPaint::default(),
            Transform::identity(),
            None,
        );
    }

    pub fn hit(&self, x: f64, y: f64) -> Option<Hit> {
        let x = x - f64::from(self.x);
        let y = y - f64::from(self.y);
        if !(0.0..f64::from(self.image.width())).contains(&x)
            || !(0.0..f64::from(self.image.height())).contains(&y)
        {
            return None;
        }
        if matches!(self.scene, Scene::Prompt { .. }) {
            for ([left, top, w, h], hit) in [(STAR, Hit::Star), (DISMISS, Hit::Dismiss)] {
                if (left..left + w).contains(&(x / self.scale))
                    && (top..top + h).contains(&(y / self.scale))
                {
                    return Some(hit);
                }
            }
        }
        Some(Hit::Body)
    }
}

fn content(scene: &Scene, fonts: &Fonts) -> String {
    // Some packs have wider lettering than Jost.
    let size = |s: &str, pt, weight, width: f64| {
        N(pt * (width / fonts.advance(s, pt, weight, 0.0)).min(1.0))
    };
    let copy = |title: &str, body: &str| {
        format!(
            "<text x='67' y='70' font-size='{}' font-weight='bold'>{}</text>
             <text x='40' y='126' font-size='{}' fill='#dbd8cf'>{}</text>",
            size(title, 48.0, Weight::Bold, 690.0),
            escape(title),
            size(body, 38.0, Weight::Regular, 720.0),
            escape(body)
        )
    };
    let button = |[x, y, w, h]: [f64; 4], fill, edge| {
        format!(
            "<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='14' fill='{fill}' stroke='{edge}' stroke-width='3'/>"
        )
    };
    match scene {
        Scene::Hidden => String::new(),
        Scene::Prompt {
            title,
            body,
            primary,
            secondary,
        } => format!(
            "{}{}{}
             <g font-weight='bold' text-anchor='middle'>
             <path fill='#251c10' d='M94 179l7 16 18 2-13 12 3 18-15-9-16 9 3-18-13-12 18-2Z'/>
             <text x='301' y='217' font-size='{}' fill='#251c10'>{}</text>
             <text x='643' y='217' font-size='{}'>{}</text></g>",
            copy(title, body),
            button(STAR, "#edb45e", "#ffd489"),
            button(DISMISS, "#2b2e34", "#67645f"),
            size(primary, 39.0, Weight::Bold, 332.0),
            escape(primary),
            size(secondary, 39.0, Weight::Bold, 202.0),
            escape(secondary)
        ),
        Scene::Starring { label } => format!(
            "{}<text x='400' y='75' text-anchor='middle' font-size='39' font-weight='bold' fill='#c8c5ba'>{}</text>",
            button([68.0, 22.0, 664.0, 80.0], "#323236", "#514b42"),
            escape(label)
        ),
        Scene::Thanks { title, body } => copy(title, body),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Lettering, Skin, W};
    use plugin_kit_update::star::{StarConfig, StarPrompt};
    use std::time::{Duration, Instant};

    #[test]
    fn the_card_and_its_targets_fit_the_viewport_at_each_scale() {
        let start = Instant::now();
        let mut prompt = StarPrompt::new(
            StarConfig {
                app_name: "CA-72",
                repository: Some("https://github.com/idlefoundry/ca-72"),
                ..StarConfig::default()
            },
            5,
            false,
            start,
            || panic!("drawing never dismisses"),
        );
        prompt.tick(start + Duration::from_secs(30));
        for (skin, lettering, width, dpr) in [
            (Skin::Drawn, Lettering::Standard, 640, 1.0),
            (Skin::Worn, Lettering::Large, 860, 1.5),
            (Skin::Drawn, Lettering::Large, 1380, 2.0),
            (Skin::Worn, Lettering::Standard, 3108, 1.0),
        ] {
            let scale = f64::from(width) * dpr / W;
            let renderer = Renderer::with_look(skin, lettering, scale, dpr);
            assert!(Card::new(Scene::Hidden, &renderer, dpr).is_none());
            for scene in [
                prompt.scene(),
                Scene::Starring {
                    label: "Starring...",
                },
                Scene::Thanks {
                    title: "Thanks for the star!",
                    body: "It really helps CA-72 grow.".into(),
                },
            ] {
                let card = Card::new(scene, &renderer, dpr).expect("visible card");
                let mut frame = Pixmap::new(
                    renderer.frame().width(),
                    (crate::presets::DRAWER_TOP * scale) as u32,
                )
                .expect("compact viewport");
                assert!(card.x > 0 && card.y > 0);
                assert!(card.x as u32 + card.image.width() < frame.width());
                assert!(card.y as u32 + card.image.height() < frame.height());
                card.draw(&mut frame);
                assert_eq!(frame.pixel(0, 0).expect("outside").alpha(), 0);
                let x = card.x as u32 + card.image.width() / 2;
                let y = card.y as u32 + card.image.height() / 2;
                assert_eq!(frame.pixel(x, y).expect("inside").alpha(), 255);
                assert_eq!(card.hit(0.0, 0.0), None);
                let hit = |x, y| {
                    card.hit(
                        f64::from(card.x) + x * card.scale,
                        f64::from(card.y) + y * card.scale,
                    )
                };
                assert_eq!(hit(400.0, 60.0), Some(Hit::Body));
                if matches!(card.scene(), Scene::Prompt { .. }) {
                    assert_eq!(hit(94.0, 206.0), Some(Hit::Star));
                    assert_eq!(hit(300.0, 206.0), Some(Hit::Star));
                    assert_eq!(hit(516.0, 206.0), Some(Hit::Body));
                    assert_eq!(hit(640.0, 206.0), Some(Hit::Dismiss));
                } else {
                    assert_eq!(hit(300.0, 206.0), None);
                }
            }
        }
    }
}
