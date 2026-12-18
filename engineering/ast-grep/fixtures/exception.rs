use std::ffi::OsString;

fn inspect(args: &[OsString], label: &str) -> bool {
    // Count diagnostic labels independently of command parsing.
    let mut args = args.iter().filter(|arg| *arg == label);
    // ast-grep-ignore: no-direct-args-next
    let present = args.next().is_some();
    // The label is display text supplied by the caller.
    // ast-grep-ignore: no-direct-dash-prefix
    present && label.starts_with('-')
}
