//! All filenames are fixed, single components relative to a validated directory.
//! A replaced cache path must never redirect a reader's recency update.
use std::{
    ffi::CStr,
    fs::{self, File, OpenOptions},
    io::{self, ErrorKind, Read, Write},
    os::{
        fd::{AsRawFd, FromRawFd},
        unix::fs::{MetadataExt, OpenOptionsExt},
    },
    path::{Path, PathBuf},
};

fn owned(m: &fs::Metadata) -> bool {
    // SAFETY: geteuid has no arguments and reads the effective user ID.
    m.uid() == unsafe { libc::geteuid() }
}

fn open_at(parent: &File, name: &CStr, flags: i32) -> io::Result<File> {
    // SAFETY: parent is live, name is NUL terminated, and the mode argument
    // uses the promoted integer type expected by variadic openat.
    let fd = unsafe {
        libc::openat(
            parent.as_raw_fd(),
            name.as_ptr(),
            flags | libc::O_NONBLOCK | libc::O_NOFOLLOW | libc::O_CLOEXEC,
            0o600 as libc::c_uint,
        )
    };
    if fd < 0 {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: successful openat returned a new descriptor owned only here.
    Ok(unsafe { File::from_raw_fd(fd) })
}

fn directory(path: &Path, name: &CStr, create: bool, home: bool) -> Option<File> {
    let base = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
        .open(path)
        .ok()?;
    let m = base.metadata().ok()?;
    if !owned(&m) || m.mode() & (if home { 0o022 } else { 0o077 }) != 0 {
        return None;
    }
    // SAFETY: name is a single NUL-terminated component under the live parent.
    if create
        && unsafe { libc::mkdirat(base.as_raw_fd(), name.as_ptr(), 0o700) } != 0
        && io::Error::last_os_error().kind() != ErrorKind::AlreadyExists
    {
        return None;
    }
    let dir = open_at(&base, name, libc::O_RDONLY | libc::O_DIRECTORY).ok()?;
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
            libc::O_RDWR | libc::O_CREAT
        } else {
            libc::O_RDONLY
        },
    )
    .ok()?;
    valid(&f)?;
    Some(f)
}
pub(super) fn exists(dir: &File, name: &CStr) -> Option<bool> {
    match open_at(dir, name, libc::O_RDONLY) {
        Ok(f) => {
            valid(&f)?;
            Some(true)
        }
        Err(e) if e.kind() == ErrorKind::NotFound => Some(false),
        Err(_) => None,
    }
}
pub(super) fn discard(dir: &File) {
    // SAFETY: unlinkat removes only the directory entry, never a link target.
    unsafe {
        libc::unlinkat(dir.as_raw_fd(), c"pending".as_ptr(), 0);
    }
}
pub(super) fn pending(dir: &File) -> Option<File> {
    open_at(
        dir,
        c"pending",
        libc::O_WRONLY | libc::O_CREAT | libc::O_EXCL,
    )
    .ok()
}
pub(super) fn commit(dir: &File, name: &CStr) -> Option<()> {
    let fd = dir.as_raw_fd();
    // SAFETY: both names are NUL-terminated and relative to this live descriptor.
    (unsafe { libc::renameat(fd, c"pending".as_ptr(), fd, name.as_ptr()) } == 0).then_some(())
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
    File::open("/dev/urandom")
        .ok()?
        .read_exact(&mut bytes)
        .ok()?;
    let mut f = pending(&dir)?;
    f.write_all(&bytes).ok()?;
    f.sync_all().ok()?;
    commit(&dir, c"v1")?;
    read()
}
