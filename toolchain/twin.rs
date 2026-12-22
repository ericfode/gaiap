use std::env::args_os;
use std::ffi::OsString;
use std::fs::OpenOptions;
use std::io::{Result, Write, stderr, stdout};
use std::os::unix::process::ExitStatusExt;
use std::process::{Command, ExitCode, Output, Stdio};

fn main() -> Result<ExitCode> {
    let words: Vec<OsString> = args_os().skip(1).collect();
    let [log, first, second, given @ ..] = words.as_slice() else {
        panic!("usage: twin LOG FIRST SECOND ARGUMENTS...")
    };
    let run = |program| Command::new(program).args(given).stdin(Stdio::null()).output();
    let (left, right) = (run(first)?, run(second)?);
    let agree = alike(&left, &right);
    let line = if agree { "same\n".to_string() } else { format!("different: {given:?}: {} and {}\n", shown(&left), shown(&right)) };
    OpenOptions::new().append(true).create(true).open(log)?.write_all(line.as_bytes())?;
    if !agree {
        eprintln!("The programs of the two compilers differ");
        return Ok(ExitCode::FAILURE);
    }
    stdout().write_all(&left.stdout)?;
    stderr().write_all(&left.stderr)?;
    Ok(ExitCode::from(left.status.code().unwrap_or_else(|| 128 + left.status.signal().unwrap_or(0)) as u8))
}

fn alike(left: &Output, right: &Output) -> bool {
    left.stdout == right.stdout
        && match (left.status.code(), right.status.code()) {
            (None, None) => place(&left.stderr).is_some_and(|told| Some(told) == place(&right.stderr)),
            (one, other) => one == other && left.stderr == right.stderr,
        }
}

fn place(told: &[u8]) -> Option<String> {
    let text = String::from_utf8_lossy(told);
    let (before, after) = text.split_once("/src/")?;
    let mut parts = after.split(':');
    let (file, line) = (parts.next()?, parts.next()?);
    let stem = file.strip_suffix(".rs").or(file.strip_suffix(".rt"))?;
    Some(format!("{}/src/{stem}:{line}", before.rsplit('/').next()?))
}

fn shown(run: &Output) -> String {
    let told = format!("{}, {:?}, {:?}", run.status, String::from_utf8_lossy(&run.stdout), String::from_utf8_lossy(&run.stderr));
    told.chars().take(300).collect()
}
