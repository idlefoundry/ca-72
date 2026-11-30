//! Dedicated native preview using the production editor and dialog dispatch in a private session.
//! See design/full/replay.md for the required environment and artifact paths.

use std::path::PathBuf;

fn main() -> Result<(), String> {
    if std::env::args()
        .skip(1)
        .any(|arg| arg == "--startup-error-study")
    {
        ca72_plugin::standalone_error::show(
            "Preview fixture: the standalone session could not start.",
        );
        return Ok(());
    }
    let shared = std::env::var_os("IDLE_FOUNDRY_SHARED")
        .map(PathBuf::from)
        .ok_or("set IDLE_FOUNDRY_SHARED to a private preview directory")?;
    let helper = std::env::var_os("CA72_PREVIEW_FX_HELPER")
        .map(PathBuf::from)
        .filter(|path| path.is_file())
        .ok_or("set CA72_PREVIEW_FX_HELPER to the built ca72-fx-helper")?;
    let input = std::env::var_os("CA72_NATIVE_LAYOUT").ok_or("missing CA72_NATIVE_LAYOUT")?;
    let assets = std::env::var_os("CA72_NATIVE_ART").ok_or("missing CA72_NATIVE_ART")?;
    ca72_panel::Look::open(std::path::Path::new(&input))
        .map_err(|report| report.to_string())?
        .with_native_assets(std::path::Path::new(&assets))?;
    let state_dir = shared.join("Preview");
    std::fs::create_dir_all(&state_dir).map_err(|error| error.to_string())?;
    let (chain, runner) = ca72_fx::Chain::new(ca72_fx::ChainOptions::new(helper.clone()));
    ca72_plugin::fx::install(runner);
    ca72_plugin::fx::install_host(chain.clone(), helper, Vec::new(), None, None);
    let result = nih_plug::wrapper::production::run_with_midi_reset_scope::<ca72_plugin::Ca72>(
        plugin_kit_standalone::AppOptions {
            app_id: "com.idlefoundry.ca72.native-preview".into(),
            state_dir,
            device_access: false,
        },
        &["pitch_wheel", "mod_wheel"],
        plugin_kit_standalone::MidiResetScope::Global,
    );
    let stopped = chain.shutdown();
    result?;
    stopped.map_err(|error| error.to_string())
}
