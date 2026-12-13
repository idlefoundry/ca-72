//! CA-72's release identity and drawer presentation (R27). The shared check owns the
//! subprocesses and only starts a request or opens a browser on a button press.

use ca72_panel::presets::{Tone, UpdateScene};
use kit::star::{StarConfig, StarPrompt};
use plugin_kit_update as kit;
pub use plugin_kit_update::Release;
#[cfg(test)]
pub(crate) use plugin_kit_update::fake;

const APP: kit::App = kit::App {
    name: "CA-72",
    version: VERSION,
    repository: "https://github.com/idlefoundry/ca-72",
};

pub const RELEASES: &str = "https://github.com/idlefoundry/ca-72/releases";

pub(crate) fn star_config() -> StarConfig {
    StarConfig {
        app_name: APP.name,
        repository: Some(APP.repository),
        ..StarConfig::default()
    }
}

/// Only an editor which has opened a window counts. Recheck the shared file
/// before showing in case another window has already saved the choice.
pub(crate) fn star_prompt(path: &std::path::Path, now: std::time::Instant) -> Option<StarPrompt> {
    let settings = plugin_kit_settings::Settings::at(path);
    let record = settings.record_open()?;
    let check = settings.clone();
    Some(
        StarPrompt::new(
            star_config(),
            record.opens,
            record.dismissed,
            now,
            move || {
                if let Err(error) = settings.dismiss_star_prompt() {
                    nih_plug::nih_log!("Could not save the GitHub star choice: {error}");
                }
            },
        )
        .with_dismissal_check(move || check.is_star_prompt_dismissed()),
    )
}

/// This build's version.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// The commit this build was made from, empty for a build of the release's tag (build.rs).
pub const BUILD: &str = env!("CA72_BUILD");

/// The version as the editor shows it: `0.2.4` for the release; any other build adds its
/// commit, `0.2.4 · 602B298`, so that it cannot pass for the release.
pub fn shown() -> String {
    shown_for(VERSION, BUILD)
}

fn shown_for(version: &str, build: &str) -> String {
    if build.is_empty() {
        version.to_owned()
    } else {
        format!("{version} · {}", build.to_uppercase())
    }
}

#[derive(Debug)]
pub struct Update(kit::Update);

impl Default for Update {
    fn default() -> Self {
        Self(kit::Update::new(APP))
    }
}

impl Update {
    #[cfg(test)]
    pub(crate) fn with(fetch: kit::Fetch, open: kit::Open) -> Self {
        Self(kit::Update::with(APP, fetch, open))
    }

    /// MCP may only ask for a check. Accept only the explicit check action,
    /// leaving download and browser actions to the player.
    pub fn checks(&self) -> bool {
        self.0.scene().button == "CHECK FOR UPDATES"
    }

    pub fn press(&mut self) {
        self.0.press();
    }

    pub fn tick(&mut self) {
        self.0.tick();
    }

    pub fn scene(&self) -> UpdateScene {
        drawer(self.0.scene())
    }
}

fn drawer(scene: kit::Scene) -> UpdateScene {
    // Only the idle and checking captions carry the build suffix. The release
    // comparison and installer names always use the unadorned version.
    let text = if !BUILD.is_empty() && scene.text == format!("CA-72 {VERSION}") {
        format!("CA-72 {}", shown())
    } else {
        scene.text
    };
    let tone = match scene.tone {
        kit::Tone::Dim => Tone::Dim,
        kit::Tone::News => Tone::News,
        kit::Tone::Trouble => Tone::Trouble,
    };
    UpdateScene {
        text,
        tone,
        button: scene.button,
    }
}

#[cfg(test)]
mod tests {
    use super::fake::*;
    use super::*;
    use ca72_panel::presets::update_fits;
    use kit::{Fetch, INSTALLER, browse, curl, numbers};
    use std::fs::File;
    use std::io;
    use std::path::PathBuf;
    use std::process::{Child, Command, Stdio};
    use std::time::{Duration, Instant};

    /// GitHub's answer for a release tagged `tag`, cut to what is read, its assets those
    /// 0.1.0's had.
    fn answer(tag: &str) -> Vec<u8> {
        let v = tag.trim_start_matches('v');
        let asset = |n: &str| {
            serde_json::json!({
                "name": format!("CA-72-{v}-{n}"),
                "browser_download_url": format!("{RELEASES}/download/{tag}/CA-72-{v}-{n}"),
                "state": "uploaded",
            })
        };
        let assets: Vec<_> = [
            "git-sources.tar.gz",
            "Linux-x86_64.tar.gz",
            "macOS.pkg",
            "Windows-setup.exe",
        ]
        .into_iter()
        .map(asset)
        .collect();
        serde_json::to_vec(&serde_json::json!({
            "html_url": format!("{RELEASES}/tag/{tag}"),
            "tag_name": tag,
            "name": format!("CA-72 {v}"),
            "draft": false,
            "prerelease": false,
            "assets": assets,
        }))
        .unwrap()
    }

    #[test]
    fn the_release_check_uses_this_build_and_repository() {
        assert!(numbers(VERSION).is_some());
        assert_eq!(APP.agent(), format!("CA-72/{VERSION}"));
        assert_eq!(APP.releases(), RELEASES);
        let manifest = include_str!("../../../Cargo.toml");
        let repository = manifest
            .lines()
            .find_map(|l| l.strip_prefix("repository = \""))
            .and_then(|l| l.strip_suffix('"'))
            .expect("the workspace's repository");
        assert_eq!(RELEASES, format!("{repository}/releases"));
        assert_eq!(
            APP.latest(),
            repository.replace("https://github.com/", "https://api.github.com/repos/")
                + "/releases/latest"
        );
    }

    #[test]
    fn every_scene_fits_the_drawer() {
        for scene in kit::Update::every_scene(APP) {
            let s = drawer(scene);
            assert!(update_fits(&s), "{s:?}");
        }
    }

    /// The version as shown (build.rs): the release's alone; any other build with its commit,
    /// which still fits the drawer beside its button, a long version's too.
    #[test]
    fn a_build_other_than_the_release_names_its_commit() {
        assert_eq!(shown_for("0.2.4", ""), "0.2.4");
        assert_eq!(shown_for("0.2.4", "602b298"), "0.2.4 · 602B298");
        assert_eq!(shown(), shown_for(VERSION, BUILD));
        for button in ["CHECK FOR UPDATES", "CHECKING…"] {
            let s = UpdateScene {
                text: format!("CA-72 {}", shown_for("10.10.10", "602b298")),
                tone: Tone::Dim,
                button: button.into(),
            };
            assert!(update_fits(&s), "{s:?}");
        }
    }

    /// A canned answer, by the release it names, for a stand-in for curl to print.
    fn canned(release: &str) -> PathBuf {
        std::env::temp_dir().join(format!("ca72-update-tests-{release}.json"))
    }

    /// Something that prints `file`, as curl prints GitHub's answer.
    fn print(file: PathBuf, out: File) -> io::Result<Child> {
        let mut c = if cfg!(windows) {
            let mut c = Command::new("cmd");
            c.arg("/C").arg("type").arg(file);
            c
        } else {
            let mut c = Command::new("cat");
            c.arg(file);
            c
        };
        c.stdout(out).stderr(Stdio::null()).spawn()
    }

    /// GitHub naming 99.0.0, and this build's version, the latest.
    fn names_99(_: &kit::App, out: File) -> io::Result<Child> {
        print(canned("99"), out)
    }

    fn names_this(_: &kit::App, out: File) -> io::Result<Child> {
        print(canned("this"), out)
    }

    /// Something that fails, as curl does on an HTTP error.
    fn failing(_: &kit::App, out: File) -> io::Result<Child> {
        let mut c = if cfg!(windows) {
            let mut c = Command::new("cmd");
            c.args(["/C", "exit 22"]);
            c
        } else {
            let mut c = Command::new("sh");
            c.args(["-c", "exit 22"]);
            c
        };
        c.stdout(out).spawn()
    }

    /// Something that takes far longer than anyone waits.
    fn stuck(_: &kit::App, out: File) -> io::Result<Child> {
        let mut c = if cfg!(windows) {
            let mut c = Command::new("ping");
            c.args(["-n", "120", "127.0.0.1"]);
            c
        } else {
            let mut c = Command::new("sleep");
            c.arg("120");
            c
        };
        c.stdout(out).spawn()
    }

    /// The frames until the check is over (10 s at most).
    fn settle(u: &mut Update) {
        let t0 = Instant::now();
        while u.0.checking() {
            assert!(t0.elapsed() < Duration::from_secs(10), "still checking");
            u.tick();
            std::thread::sleep(Duration::from_millis(5));
        }
    }

    fn file_of(u: &Update) -> PathBuf {
        u.0.answer_file().expect("checking")
    }

    /// A newer release: its version shown, DOWNLOAD opening its installer, and what to do
    /// with it; the answer's file gone once read.
    #[test]
    fn a_newer_release_offers_its_installer() {
        std::fs::write(canned("99"), answer("v99.0.0")).unwrap();
        let mut u = Update::with(names_99, browser);
        assert!(u.checks());
        let s = u.scene();
        assert_eq!(
            (s.text.as_str(), s.button.as_str()),
            (format!("CA-72 {}", shown()).as_str(), "CHECK FOR UPDATES")
        );
        u.press();
        assert_eq!(u.scene().button, "CHECKING…");
        assert!(!u.checks());
        let file = file_of(&u);
        // Pressed again while it checks: nothing more.
        u.press();
        assert_eq!(file_of(&u), file);
        settle(&mut u);
        assert!(!file.exists(), "{file:?} left behind");
        assert!(!u.checks());
        let s = u.scene();
        assert_eq!(
            s,
            UpdateScene {
                text: format!("99.0.0 IS OUT (THIS IS {VERSION})"),
                tone: Tone::News,
                button: "DOWNLOAD".into(),
            }
        );
        u.press();
        let want = match INSTALLER {
            Some(i) => format!("{RELEASES}/download/v99.0.0/CA-72-99.0.0-{i}"),
            None => format!("{RELEASES}/tag/v99.0.0"),
        };
        assert_eq!(opened(), vec![want]);
        assert_eq!(u.scene().text, "CLOSE THE DAW, THEN INSTALL IT");
        // A browser that will not open says so.
        let mut u = Update::with(names_99, no_browser);
        u.press();
        settle(&mut u);
        u.press();
        assert_eq!(
            (u.scene().text.as_str(), u.scene().tone),
            ("NO BROWSER WOULD OPEN", Tone::Trouble)
        );
        let _ = std::fs::remove_file(canned("99"));
    }

    /// A release with links outside this repository must only open our releases page.
    #[test]
    fn the_browser_is_sent_only_to_the_releases() {
        let mut v: serde_json::Value = serde_json::from_slice(&answer("v99.0.0")).unwrap();
        for asset in v["assets"].as_array_mut().unwrap() {
            asset["browser_download_url"] = "https://example.com/installer".into();
        }
        v["html_url"] = "https://example.com/release".into();
        let file = canned("foreign");
        std::fs::write(&file, serde_json::to_vec(&v).unwrap()).unwrap();
        let mut u = Update::with(|_, out| print(canned("foreign"), out), browser);
        u.press();
        settle(&mut u);
        assert_eq!(u.scene().button, "DOWNLOAD");
        assert!(!u.checks());
        u.press();
        assert_eq!(opened(), vec![RELEASES]);
        let _ = std::fs::remove_file(file);
    }

    /// This build's release the latest: up to date, and it may be asked again.
    #[test]
    fn the_latest_release_is_up_to_date() {
        std::fs::write(canned("this"), answer(&format!("v{VERSION}"))).unwrap();
        let mut u = Update::with(names_this, browser);
        u.press();
        settle(&mut u);
        assert_eq!(
            u.scene(),
            UpdateScene {
                text: format!("{VERSION} IS UP TO DATE"),
                tone: Tone::Dim,
                button: "CHECK FOR UPDATES".into(),
            }
        );
        assert!(u.checks());
        // Asked again: checked again.
        u.press();
        assert_eq!(u.scene().button, "CHECKING…");
        settle(&mut u);
        assert_eq!(u.scene().text, format!("{VERSION} IS UP TO DATE"));
        assert!(opened().is_empty());
        let _ = std::fs::remove_file(canned("this"));
    }

    /// curl missing, or failing: the releases' page offered instead.
    #[test]
    fn a_failed_check_offers_the_releases_page() {
        for fetch in [no_curl as Fetch, failing] {
            let mut u = Update::with(fetch, browser);
            u.press();
            settle(&mut u);
            assert_eq!(
                u.scene(),
                UpdateScene {
                    text: "COULD NOT CHECK".into(),
                    tone: Tone::Trouble,
                    button: "RELEASES PAGE".into(),
                }
            );
            assert!(!u.checks());
            u.press();
            assert_eq!(opened(), vec![RELEASES.to_owned()]);
        }
    }

    /// The editor closed while curl works: curl ended at once (not waited for), its file
    /// gone.
    #[test]
    fn closing_the_editor_ends_curl() {
        let mut u = Update::with(stuck, browser);
        u.press();
        assert!(!u.checks());
        let file = file_of(&u);
        std::thread::sleep(Duration::from_millis(200));
        u.tick();
        assert!(u.0.checking());
        let t0 = Instant::now();
        drop(u);
        assert!(t0.elapsed() < Duration::from_secs(5), "{:?}", t0.elapsed());
        assert!(!file.exists(), "{file:?} left behind");
    }

    /// GitHub asked by the system's curl (`cargo test -p ca72-plugin -- --ignored
    /// github_names_its_latest_release`; the network's).
    #[test]
    #[ignore = "asks GitHub"]
    fn github_names_its_latest_release() {
        let mut u = Update::with(curl, browser);
        u.press();
        let t0 = Instant::now();
        while u.0.checking() {
            assert!(t0.elapsed() < Duration::from_secs(31));
            u.tick();
            std::thread::sleep(Duration::from_millis(20));
        }
        eprintln!("{:?}", u.scene());
        assert!(u.checks() || u.scene().tone == Tone::News, "{u:?}");
    }

    /// `url` opened in this system's browser as DOWNLOAD and RELEASES PAGE open it: the
    /// opener (macOS's `open`, `xdg-open`) ended well, or runs on (the browser itself).
    fn opens(url: &str) {
        let opener = browse(url).expect("a browser opened");
        if let Some(mut o) = opener {
            let t0 = Instant::now();
            while t0.elapsed() < Duration::from_secs(15) {
                if let Some(status) = o.try_wait().unwrap() {
                    assert!(status.success(), "{status}");
                    return;
                }
                std::thread::sleep(Duration::from_millis(50));
            }
        }
    }

    /// The releases' page opened in this system's browser (`cargo test -p ca72-plugin --
    /// --ignored the_browser_opens_the_releases_page`).
    #[test]
    #[ignore = "opens the browser"]
    fn the_browser_opens_the_releases_page() {
        opens(RELEASES);
    }

    /// Exercise the real download path even if this build is already up to date.
    #[test]
    #[ignore = "asks GitHub and downloads an installer"]
    fn the_browser_downloads_this_systems_installer() {
        let app = kit::App {
            version: "0.0.0",
            ..APP
        };
        let mut u = Update(kit::Update::with(app, curl, browser));
        u.press();
        let t0 = Instant::now();
        while u.0.checking() {
            assert!(t0.elapsed() < Duration::from_secs(31));
            u.tick();
            std::thread::sleep(Duration::from_millis(20));
        }
        assert_eq!(u.scene().button, "DOWNLOAD");
        u.press();
        let urls = opened();
        assert_eq!(urls.len(), 1);
        if let Some(i) = INSTALLER {
            assert!(urls[0].ends_with(i), "{urls:?}");
        }
        opens(&urls[0]);
    }
}
