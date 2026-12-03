//! Exercise the packaged helper's stdin/stdout framing with Ohr Hello messages.

use daw_ipc::protocol::{self, Reply};
use std::io::Write;
use std::process::{Command, Stdio};

#[test]
fn hello_accepts_v5_and_rejects_the_old_version_and_bad_prefix() {
    let mut child = Command::new(env!("CARGO_BIN_EXE_ca72-fx-helper"))
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let input = b"\x1eBAD1 {\"id\":1,\"op\":\"hello\",\"version\":5}\n\
                  \x1eDAW1 {\"id\":2,\"op\":\"hello\",\"version\":4}\n\
                  \x1eDAW1 {\"id\":3,\"op\":\"hello\",\"version\":5}\n\
                  \x1eDAW1 {\"id\":4,\"op\":\"quit\"}\n";
    child.stdin.take().unwrap().write_all(input).unwrap();
    let output = child.wait_with_output().unwrap();
    assert!(output.status.success());
    let replies: Vec<Reply> = String::from_utf8(output.stdout)
        .unwrap()
        .lines()
        .filter_map(protocol::decode)
        .map(Result::unwrap)
        .collect();
    assert_eq!(
        replies.iter().map(|reply| reply.id).collect::<Vec<_>>(),
        [2, 3, 4]
    );
    assert!(!replies[0].ok);
    assert!(
        replies[0]
            .error
            .as_deref()
            .unwrap()
            .contains("helper speaks 5")
    );
    assert!(replies[1].ok);
    assert_eq!(replies[1].result["version"], 5);
}
