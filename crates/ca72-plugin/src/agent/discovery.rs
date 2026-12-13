//! Where the CA-72s that allow agents can be found: each writes a record of itself (its
//! process, kind, version and socket) into a folder of the user's own while it listens, and
//! removes it as it stops; the bridge reads the folder, and drops a record whose CA-72 has
//! gone without removing it (its socket answers no more).
//!
//! The folder is `$CA72_AGENT_DIR` if set (the tests'), else `ca-72` in the user's runtime
//! folder (`$XDG_RUNTIME_DIR`, which only the user may enter), else `ca-72-<user>` in the
//! temporary folder (on macOS the user's own). It is made readable by the user alone, and the
//! sockets in it too: only the user's own programs reach a CA-72 (decisions.md R-MCP).

pub use plugin_kit_agent::discovery::{Record, ensure, record_path, socket_path};
use std::path::{Path, PathBuf};

/// The folder records and sockets are in.
pub fn dir() -> PathBuf {
    plugin_kit_agent::discovery::dir("ca-72", "CA72_AGENT_DIR")
}

/// The record written (whole, by a rename, so that a reader never sees half of it).
pub fn publish(dir: &Path, r: &Record) -> Result<(), String> {
    let path = record_path(dir, &r.id);
    let tmp = dir.join(format!(".{}.json.tmp", r.id));
    let text = serde_json::to_string_pretty(r).map_err(|e| e.to_string())?;
    std::fs::write(&tmp, text).map_err(|e| format!("{}: {e}", tmp.display()))?;
    std::fs::rename(&tmp, &path).map_err(|e| format!("{}: {e}", path.display()))
}

/// Every record in the folder, oldest first (none if there is no folder).
pub fn records(dir: &Path) -> Vec<Record> {
    let Ok(rd) = std::fs::read_dir(dir) else {
        return Vec::new();
    };
    let mut list: Vec<Record> = rd
        .filter_map(Result::ok)
        .map(|e| e.path())
        .filter(|p| {
            p.extension().is_some_and(|x| x == "json")
                && !p
                    .file_name()
                    .is_some_and(|n| n.to_string_lossy().starts_with('.'))
        })
        .filter_map(|p| std::fs::read_to_string(p).ok())
        .filter_map(|t| serde_json::from_str(&t).ok())
        .collect();
    list.sort_by(|a: &Record, b: &Record| (a.started, &a.id).cmp(&(b.started, &b.id)));
    list
}

/// The records of the CA-72s that answer: one whose socket refuses (it has gone) is removed
/// with its socket.
pub fn live(dir: &Path) -> Vec<Record> {
    records(dir)
        .into_iter()
        .filter(|r| {
            let alive = reachable(Path::new(&r.endpoint));
            if !alive {
                let _ = std::fs::remove_file(record_path(dir, &r.id));
                let _ = std::fs::remove_file(&r.endpoint);
            }
            alive
        })
        .collect()
}

#[cfg(any(unix, windows))]
fn reachable(path: &Path) -> bool {
    super::Stream::connect(path).is_ok()
}

#[cfg(not(any(unix, windows)))]
fn reachable(_path: &Path) -> bool {
    false
}

#[cfg(all(test, any(unix, windows)))]
mod tests {
    use super::*;

    fn record(id: &str, started: u64, endpoint: &Path) -> Record {
        Record {
            id: id.into(),
            pid: 1,
            kind: "standalone".into(),
            version: "0".into(),
            protocol: super::super::PROTOCOL,
            endpoint: endpoint.to_string_lossy().into_owned(),
            started,
        }
    }

    /// Records are read oldest first; one whose socket does not answer is removed.
    #[test]
    fn records_are_read_and_the_dead_removed() {
        let t = tempfile::tempdir().expect("tempdir");
        let dir = t.path().join("agents");
        ensure(&dir).expect("ensure");
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = std::fs::metadata(&dir).expect("meta").permissions().mode();
            assert_eq!(mode & 0o777, 0o700);
        }
        let live_sock = socket_path(&dir, "standalone-2");
        let _listener = crate::agent::Listener::bind(&live_sock).expect("bind");
        publish(&dir, &record("standalone-2", 20, &live_sock)).expect("publish");
        publish(
            &dir,
            &record("standalone-1", 10, &socket_path(&dir, "standalone-1")),
        )
        .expect("publish");
        std::fs::write(dir.join("junk.json"), "{").expect("junk");
        let all: Vec<String> = records(&dir).into_iter().map(|r| r.id).collect();
        assert_eq!(all, ["standalone-1", "standalone-2"]);
        let alive: Vec<String> = live(&dir).into_iter().map(|r| r.id).collect();
        assert_eq!(alive, ["standalone-2"]);
        assert!(!record_path(&dir, "standalone-1").exists());
    }

    /// A folder others may enter is made the user's alone.
    #[cfg(unix)]
    #[test]
    fn an_open_folder_is_made_private() {
        use std::os::unix::fs::PermissionsExt;
        let t = tempfile::tempdir().expect("tempdir");
        let dir = t.path().join("open");
        std::fs::create_dir(&dir).expect("mkdir");
        std::fs::set_permissions(&dir, std::fs::Permissions::from_mode(0o777)).expect("chmod");
        ensure(&dir).expect("ensure");
        let mode = std::fs::metadata(&dir).expect("meta").permissions().mode();
        assert_eq!(mode & 0o777, 0o700);
    }
}
