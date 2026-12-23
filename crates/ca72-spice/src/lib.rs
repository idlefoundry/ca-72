//! ngspice as the offline circuit reference (`docs/circuit/`).
//!
//! The model is derived from transcribed netlists of the instrument's boards
//! (`circuits/boards/`). ngspice solves those netlists at the circuit level; the
//! real-time models are checked against its answers. ngspice is a tool here, never a
//! dependency of the plug-in: nothing in it links or starts ngspice.
//!
//! - [`Ngspice::find`] looks for the binary: `CA72_NGSPICE`, then the newest
//!   `~/.local/opt/ngspice-*/bin/ngspice`, then Homebrew's, then `PATH`.
//! - [`Ngspice::run`] writes a netlist, appends a control block that runs the given
//!   analyses and writes each one's vectors to a binary rawfile, runs ngspice in batch
//!   mode and reads the rawfiles back ([`Plot`]).
//! - Anything ngspice reports as an error (a singular matrix, a timestep too small, an
//!   unknown model, a failed analysis) is an [`Error`], never a partial result.
//!
//! Tests that need ngspice call [`for_test`]: without ngspice 47 ([`REFERENCE`]) it says
//! so and the test returns early, unless `CA72_REQUIRE_NGSPICE` is set (the Linux
//! reference machine), where a missing or other ngspice fails the test.

pub use plugin_kit_spice::{Error, Plot, REFERENCE, crossings, parse_raw, resample};
use std::path::{Path, PathBuf};
use std::process::Command;

/// A located ngspice binary and its version line.
#[derive(Debug, Clone)]
pub struct Ngspice {
    pub path: PathBuf,
    /// For example `ngspice-47`.
    pub version: String,
}

impl Ngspice {
    /// Looks for ngspice (see the crate documentation).
    pub fn find() -> Result<Ngspice, Error> {
        let mut candidates: Vec<PathBuf> = Vec::new();
        if let Some(p) = std::env::var_os("CA72_NGSPICE") {
            candidates.push(PathBuf::from(p));
        }
        if let Some(home) = std::env::var_os("HOME") {
            let opt = Path::new(&home).join(".local/opt");
            if let Ok(dir) = std::fs::read_dir(&opt) {
                let mut found: Vec<(u32, PathBuf)> = dir
                    .filter_map(Result::ok)
                    .filter_map(|e| {
                        let name = e.file_name().to_string_lossy().into_owned();
                        let n = name.strip_prefix("ngspice-")?.parse::<u32>().ok()?;
                        Some((n, e.path().join("bin/ngspice")))
                    })
                    .collect();
                found.sort();
                candidates.extend(found.into_iter().rev().map(|(_, p)| p));
            }
        }
        candidates.push(PathBuf::from("/opt/homebrew/bin/ngspice"));
        candidates.push(PathBuf::from("/usr/local/bin/ngspice"));
        candidates.push(PathBuf::from("ngspice"));
        let mut tried = Vec::new();
        for c in candidates {
            match version_of(&c) {
                Some(version) => return Ok(Ngspice { path: c, version }),
                None => tried.push(c.display().to_string()),
            }
        }
        Err(Error::NotFound(format!("tried {}", tried.join(", "))))
    }

    /// Runs `netlist` (a complete circuit without `.control` or `.end`) in `work`, running
    /// each of `analyses` (`op`, `tran 1u 10m`, `dc v1 0 5 0.01`, ...) in turn, and
    /// returns their plots in the same order.
    pub fn run(&self, netlist: &str, analyses: &[&str], work: &Path) -> Result<Vec<Plot>, Error> {
        std::fs::create_dir_all(work).map_err(|e| Error::Io(e.to_string()))?;
        let cir_name = "circuit.cir";
        let log_name = "ngspice.log";
        let cir = work.join(cir_name);
        let log = work.join(log_name);
        let mut text = String::with_capacity(netlist.len() + 512);
        text.push_str(netlist.trim_end());
        text.push_str("\n.control\nset filetype=binary\nset noaskquit\n");
        let mut raws = Vec::new();
        for (i, a) in analyses.iter().enumerate() {
            let raw = work.join(format!("plot{i}.raw"));
            let _ = std::fs::remove_file(&raw);
            text.push_str(a);
            text.push('\n');
            // ngspice runs in `work`, so the rawfile is named relatively: a path with a
            // space would be split into two arguments by `write`.
            text.push_str(&format!("write plot{i}.raw all\n"));
            raws.push(raw);
        }
        text.push_str("quit\n.endc\n.end\n");
        std::fs::write(&cir, &text).map_err(|e| Error::Io(e.to_string()))?;
        // Resolve explicit relative executable paths before changing the child's cwd.
        // A bare executable name still uses PATH lookup.
        let program =
            if self.path.is_relative() && self.path.file_name() != Some(self.path.as_os_str()) {
                std::path::absolute(&self.path).map_err(|e| Error::Io(e.to_string()))?
            } else {
                self.path.clone()
            };
        let out = Command::new(program)
            .arg("-b")
            .arg("-o")
            .arg(log_name)
            .arg(cir_name)
            .current_dir(work)
            .output()
            .map_err(|e| Error::Io(format!("{}: {e}", self.path.display())))?;
        let mut messages = std::fs::read_to_string(&log).unwrap_or_default();
        messages.push_str(&String::from_utf8_lossy(&out.stdout));
        messages.push_str(&String::from_utf8_lossy(&out.stderr));
        let errors = error_lines(&messages);
        if !errors.is_empty() {
            return Err(Error::Simulator(errors.join("\n")));
        }
        if !out.status.success() {
            return Err(Error::Simulator(format!(
                "exit status {}\n{}",
                out.status,
                tail(&messages, 30)
            )));
        }
        let mut plots = Vec::new();
        for raw in &raws {
            let bytes = std::fs::read(raw).map_err(|e| {
                Error::Raw(format!("{}: {e}\n{}", raw.display(), tail(&messages, 30)))
            })?;
            let mut p = parse_raw(&bytes)?;
            if p.len() != 1 {
                return Err(Error::Raw(format!(
                    "{} holds {} plots",
                    raw.display(),
                    p.len()
                )));
            }
            plots.push(p.remove(0));
        }
        Ok(plots)
    }
}

/// ngspice for a test: `None` (after saying why) when it is not installed or is not
/// [`REFERENCE`], unless `CA72_REQUIRE_NGSPICE` is set, when either panics.
pub fn for_test(test: &str) -> Option<Ngspice> {
    let why = match Ngspice::find() {
        Ok(n) if n.version == REFERENCE => return Some(n),
        Ok(n) => format!("{} is {}, not {REFERENCE}", n.path.display(), n.version),
        Err(e) => e.to_string(),
    };
    if std::env::var_os("CA72_REQUIRE_NGSPICE").is_some() {
        panic!("{test}: CA72_REQUIRE_NGSPICE is set and {why}");
    }
    eprintln!("SKIPPED {test}: {why}");
    None
}

fn version_of(path: &Path) -> Option<String> {
    let out = Command::new(path).arg("-v").output().ok()?;
    let text = String::from_utf8_lossy(&out.stdout).into_owned();
    text.lines()
        .find_map(|l| {
            let l = l.trim_start_matches(['*', ' ']);
            l.strip_prefix("ngspice-")
                .map(|rest| format!("ngspice-{}", rest.split_whitespace().next().unwrap_or("")))
        })
        .or_else(|| text.contains("ngspice").then(|| "ngspice".to_string()))
}

/// Lines of ngspice's output that mean the result cannot be trusted.
fn error_lines(messages: &str) -> Vec<String> {
    const BAD: &[&str] = &[
        "error",
        "singular matrix",
        "timestep too small",
        "simulation(s) aborted",
        "unknown model",
        "unknown subckt",
        "could not find",
        "no such vector",
        "iteration limit reached",
        "doanalyses:",
    ];
    // "Dynamic gmin stepping failed" and the like are not errors by themselves: ngspice
    // goes on to the next method. They count only when no later method completed.
    const STEPPING: &[&str] = &["gmin stepping failed", "source stepping failed"];
    // Lines ngspice prints that contain those words but are not errors.
    const BENIGN: &[&str] = &[
        "note: can't find the initialization file",
        "reltol",
        "errors: 0",
    ];
    let lower_all = messages.to_ascii_lowercase();
    let recovered = lower_all.contains("stepping completed");
    messages
        .lines()
        .filter(|l| {
            let lower = l.to_ascii_lowercase();
            let bad = BAD.iter().any(|b| lower.contains(b))
                || (!recovered && STEPPING.iter().any(|b| lower.contains(b)));
            bad && !BENIGN.iter().any(|b| lower.contains(b))
        })
        .map(str::to_string)
        .collect()
}

fn tail(s: &str, n: usize) -> String {
    let lines: Vec<&str> = s.lines().collect();
    lines[lines.len().saturating_sub(n)..].join("\n")
}
