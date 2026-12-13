//! Agents (issue #76; decisions.md R-MCP, docs/mcp.md): an AI agent operates the CA-72 as a
//! player does, through the Model Context Protocol. An agent's client starts the bridge,
//! `ca72-mcp`, which speaks MCP on its standard input and output (newline-delimited
//! JSON-RPC 2.0, as the owner's DAW's `daw mcp` does: DAW-v3's `crates/daw-api/src/mcp.rs`,
//! DESIGN 7.6, whose patterns are reused here), finds the CA-72s open on this computer that
//! allow agents ([`discovery`]) and passes each tool's call to the one chosen over a local
//! socket ([`server`]). There the editor carries it out on its own thread, at its next frame,
//! through the same paths its pointer, its keys and its drawer take (`editor/agent.rs`): a
//! parameter set through the host's context as a gesture of its own, a preset chosen as the
//! drawer chooses it, a note played as the on-screen keyboard plays one. Nothing reaches the
//! audio thread but what the editor's own changes do (the parameters' atomics, the local
//! notes' queue).
//!
//! Off unless the player allows it (SETTINGS: AGENTS, or `--agents` for one session): until
//! then no socket exists. The same socket serves Linux, macOS and Windows. Only the
//! standalone application listens in this version; a plug-in in a host is the next step
//! (docs/mcp.md).

pub mod audio;
pub mod awake;
pub mod bridge;
pub mod discovery;
pub mod mcp;
pub mod modulation;
pub mod server;
pub mod setup;
pub mod tools;
pub mod values;

// Keep dispatch and transport local for the offline tools, prompts and instance protocol.
pub use plugin_kit_agent::{ApiError, PROTOCOL, Reply, arg, codes, flag_arg, text_arg};
use std::sync::atomic::{AtomicBool, Ordering};

/// The local socket a CA-72 listens on and a bridge reaches it by: Unix's, and on Windows the
/// same AF_UNIX socket (Windows 10 1803 and later), so that one path serves both.
#[cfg(unix)]
pub(crate) use std::os::unix::net::{UnixListener as Listener, UnixStream as Stream};
#[cfg(windows)]
pub(crate) use uds_windows::{UnixListener as Listener, UnixStream as Stream};

/// `--agents` given to the standalone: agents allowed for this session whatever the setting.
static FORCED: AtomicBool = AtomicBool::new(false);

/// The standalone application's end (`bin/standalone.rs`'s `finish`, decisions.md R-QUIT):
/// this process's record and socket removed if anything left them (its editor's server
/// removes them as the window closes), so that no bridge finds a CA-72 that has gone.
pub fn end_of_app() {
    let dir = discovery::dir();
    let id = server::own_id("standalone");
    let _ = std::fs::remove_file(discovery::record_path(&dir, &id));
    let _ = std::fs::remove_file(discovery::socket_path(&dir, &id));
}

/// Agents allowed for this session (the standalone's `--agents`).
pub fn force(on: bool) {
    FORCED.store(on, Ordering::Relaxed);
}

pub fn forced() -> bool {
    FORCED.load(Ordering::Relaxed)
}
