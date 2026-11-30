use ca72_panel::{
    Arrangement, CONTROLS, Layout, Lettering, Target, art, controls::Place, fonts::Fonts,
};
use skin_pack::Report;

#[test]
fn orbital_module_upper_centres_hit_the_source_editor_controls() {
    let mut report = Report::default();
    let arrangement = Arrangement::read(include_str!("../../../design/layout.toml"), &mut report)
        .unwrap_or_else(|| panic!("{report}"));
    let layout = Layout::measure_in(&Fonts::new(), Lettering::Standard, &arrangement);
    for (index, control) in CONTROLS.iter().enumerate() {
        if control.place != Place::Panel {
            continue;
        }
        let (x, y) = arrangement.control(index).centre();
        assert_eq!(
            ca72_panel::interact::hit(&layout, &arrangement, x, y),
            Some(Target::Control(index)),
            "{} at ({x}, {y})",
            control.param
        );
    }
    let (x, y) = arrangement.power_at();
    assert_eq!(
        ca72_panel::interact::hit(&layout, &arrangement, x, y),
        Some(Target::Power)
    );
    let (x, y, w, h) = art::tempo_window(arrangement.plate_at());
    assert!(art::tempo_hit(&arrangement, x + w / 2., y + h / 2.));
    for key in art::TempoKey::ALL {
        let (x, y) = art::tempo_key_at(&arrangement, key);
        assert_eq!(art::tempo_key_hit(&arrangement, x, y), Some(key));
    }
}
