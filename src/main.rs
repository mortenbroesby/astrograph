use std::{env, process::ExitCode};

fn main() -> ExitCode {
    let mut args = env::args_os().skip(1);
    if args.next().as_deref() == Some("--version".as_ref()) && args.next().is_none() {
        println!("astrograph {}", env!("CARGO_PKG_VERSION"));
        ExitCode::SUCCESS
    } else {
        eprintln!("Usage: astrograph --version");
        ExitCode::from(2)
    }
}
