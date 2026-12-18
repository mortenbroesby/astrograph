//! Run each ordinary cache scenario in its own libtest process and home.
use std::{
    env, fs,
    path::{Path, PathBuf},
    process::{Command, Output},
};

const CHILD: &str = "ASTROGRAPH_ISOLATED_CACHE_CHILD";

pub(crate) fn isolated(run: impl FnOnce(&Path)) {
    if let Some(home) = env::var_os(CHILD) {
        let home = PathBuf::from(home);
        run(&home);
        assert!(home.join("cache").is_dir());
        fs::File::create_new(home.join("completed")).unwrap();
        return;
    }
    let thread = std::thread::current();
    let name = thread.name().expect("named libtest thread");
    let (output, completed) = launch(name);
    assert!(completed, "isolated {name}: {output:?}");
}

fn launch(name: &str) -> (Output, bool) {
    let mut builder = tempfile::Builder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        builder.permissions(fs::Permissions::from_mode(0o700));
    }
    let dir = builder.tempdir().unwrap();
    let home = dir.path().canonicalize().unwrap();
    let output = Command::new(env::current_exe().unwrap())
        .args(["--exact", name, "--nocapture"])
        .env(CHILD, &home)
        .env("HOME", &home)
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", home.join("cache"))
        .output()
        .unwrap();
    let completed = output.status.success() && home.join("completed").is_file();
    dir.close().unwrap();
    (output, completed)
}

#[test]
fn rejects_empty_selection_and_failed_child() {
    if let Some(home) = env::var_os(CHILD) {
        // Even a marker cannot authorize a failed process.
        fs::write(Path::new(&home).join("completed"), []).unwrap();
        std::process::exit(42);
    }
    let (empty, accepted) = launch("test_cache::missing_test");
    assert!(empty.status.success() && !accepted, "{empty:?}");
    let (failed, accepted) = launch("test_cache::rejects_empty_selection_and_failed_child");
    assert!(failed.status.code() == Some(42) && !accepted, "{failed:?}");
}

#[test]
fn completes_in_isolated_home() {
    isolated(|home| {
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            assert_eq!(home.metadata().unwrap().permissions().mode() & 0o777, 0o700);
        }
        fs::create_dir(home.join("cache")).unwrap();
        assert_eq!(env::var_os("HOME").unwrap(), home);
        assert_eq!(
            env::var_os("ASTROGRAPH_CACHE_DIR").unwrap(),
            home.join("cache")
        );
        assert_eq!(env::var("ASTROGRAPH_NO_CACHE").unwrap(), "0");
    });
}
