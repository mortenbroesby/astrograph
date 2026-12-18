//! All filenames are fixed, single components relative to a validated directory.
//! A replaced cache path must never redirect a reader's recency update.
use rustix::fs::{self as unix, AtFlags, Mode, OFlags};
use std::{
    ffi::CStr,
    fs::{self, File},
    io::{Read, Write},
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
};

fn owned(m: &fs::Metadata) -> bool {
    m.uid() == rustix::process::geteuid().as_raw()
}

fn open_at(parent: &File, name: &CStr, flags: OFlags) -> rustix::io::Result<File> {
    unix::openat(
        parent,
        name,
        flags | OFlags::NONBLOCK | OFlags::NOFOLLOW | OFlags::CLOEXEC,
        Mode::RUSR | Mode::WUSR,
    )
    .map(File::from)
}

fn directory(path: &Path, name: &CStr, create: bool, home: bool) -> Option<File> {
    let base = unix::open(
        path,
        OFlags::RDONLY | OFlags::DIRECTORY | OFlags::NOFOLLOW | OFlags::CLOEXEC,
        Mode::empty(),
    )
    .map(File::from)
    .ok()?;
    let m = base.metadata().ok()?;
    if !owned(&m) || m.mode() & (if home { 0o022 } else { 0o077 }) != 0 {
        return None;
    }
    if create
        && let Err(e) = unix::mkdirat(&base, name, Mode::RWXU)
        && e != rustix::io::Errno::EXIST
    {
        return None;
    }
    let dir = open_at(&base, name, OFlags::RDONLY | OFlags::DIRECTORY).ok()?;
    let m = dir.metadata().ok()?;
    (owned(&m) && m.mode() & 0o777 == 0o700).then_some(dir)
}
pub(super) fn cache(path: &Path, write: bool) -> Option<File> {
    directory(path, c"references-v1", write, false)
}
fn valid(f: &File) -> Option<()> {
    let m = f.metadata().ok()?;
    (owned(&m) && m.is_file() && m.nlink() == 1 && m.mode() & 0o777 == 0o600).then_some(())
}
pub(super) fn open(dir: &File, name: &CStr, create: bool) -> Option<File> {
    let f = open_at(
        dir,
        name,
        if create {
            OFlags::RDWR | OFlags::CREATE
        } else {
            OFlags::RDONLY
        },
    )
    .ok()?;
    valid(&f)?;
    Some(f)
}
pub(super) fn exists(dir: &File, name: &CStr) -> Option<bool> {
    match open_at(dir, name, OFlags::RDONLY) {
        Ok(f) => {
            valid(&f)?;
            Some(true)
        }
        Err(rustix::io::Errno::NOENT) => Some(false),
        Err(_) => None,
    }
}
pub(super) fn discard(dir: &File) {
    let _ = unix::unlinkat(dir, c"pending", AtFlags::empty());
}
pub(super) fn pending(dir: &File) -> Option<File> {
    open_at(
        dir,
        c"pending",
        OFlags::WRONLY | OFlags::CREATE | OFlags::EXCL,
    )
    .ok()
}
pub(super) fn commit(dir: &File, name: &CStr) -> Option<()> {
    unix::renameat(dir, c"pending", dir, name).ok()
}

pub(super) fn key(root: &Path, cache: &Path, create: bool) -> Option<[u8; 32]> {
    let home = PathBuf::from(std::env::var_os("HOME")?);
    if !home.is_absolute() {
        return None;
    }
    let home = home.canonicalize().ok()?;
    let path = home.join(".astrograph-auth");
    let root = root.canonicalize().ok()?;
    if [&*root, cache]
        .iter()
        .any(|base| path.starts_with(base) || base.starts_with(&path))
    {
        return None;
    }
    let dir = directory(&home, c".astrograph-auth", create, true)?;
    let read = || -> Option<[u8; 32]> {
        let mut f = open(&dir, c"v1", false)?;
        if f.metadata().ok()?.len() != 32 {
            return None;
        }
        let mut bytes = [0; 32];
        f.read_exact(&mut bytes).ok()?;
        Some(bytes)
    };
    if !create || exists(&dir, c"v1")? {
        return read();
    }
    dir.try_lock().ok()?;
    if exists(&dir, c"v1")? {
        return read();
    }
    discard(&dir);
    let mut bytes = [0; 32];
    getrandom::fill(&mut bytes).ok()?;
    let mut f = pending(&dir)?;
    f.write_all(&bytes).ok()?;
    f.sync_all().ok()?;
    commit(&dir, c"v1")?;
    read()
}
