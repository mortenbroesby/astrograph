use super::*;
use std::fs;
use std::os::unix::fs::{PermissionsExt, symlink};

#[test]
fn shared_snapshot_recovery() {
    const CHILD: &str = "ASTROGRAPH_TEST_SNAPSHOT_CHILD";
    let home = if let Some(dir) = std::env::var_os(CHILD) {
        PathBuf::from(dir).canonicalize().unwrap()
    } else {
        let dir = std::env::temp_dir().join(format!("astrograph-snapshot-{}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let status = std::process::Command::new(std::env::current_exe().unwrap())
            .arg("call_hierarchy::exclusions::shared::tests::shared_snapshot_recovery")
            .arg("--exact")
            .env(CHILD, &dir)
            .env("HOME", &dir)
            .env("ASTROGRAPH_NO_CACHE", "0")
            .env("ASTROGRAPH_CACHE_DIR", dir.join("cache"))
            .status()
            .unwrap();
        fs::remove_dir_all(dir).unwrap();
        assert!(status.success());
        return;
    };
    use crate::prepare_index::run;
    let root = home.join("checkout");
    fs::create_dir(&root).unwrap();
    let src = "import { alpha } from './provider'; alpha();";
    fs::write(root.join("a.ts"), src).unwrap();
    fs::write(root.join("b.ts"), src).unwrap();
    let prepare = || run(&root).unwrap()["relationships"].clone();
    assert_eq!(prepare()["written"], 1);
    let load = || {
        let mut session = Session::default();
        session.refresh(&root);
        session
    };
    let mut reader = load();
    let syntax = Dialect::from_path(Path::new("a.ts")).unwrap();
    let mut budget = ScanBudget::new();
    assert!(matches!(
        reader.probe(syntax, src, "other", &mut budget),
        super::super::Probe::Hit(_)
    ));
    assert!(matches!(
        reader.probe(syntax, src, "alpha", &mut budget),
        super::super::Probe::Bypass
    ));
    let dir = home.join("cache/references-v1");
    let file = || {
        (0..2)
            .map(|i| dir.join(i.to_string()))
            .find(|p| p.exists())
            .unwrap()
    };
    assert_eq!(reader.shared_hits, 1);
    let saved = home.join("saved");
    fs::rename(&dir, &saved).unwrap();
    fs::write(root.join("last"), b"do not touch").unwrap();
    fs::set_permissions(root.join("last"), fs::Permissions::from_mode(0o600)).unwrap();
    symlink(&root, &dir).unwrap();
    reader.refresh(&root);
    assert_eq!(fs::read(root.join("last")).unwrap(), b"do not touch");
    fs::remove_file(&dir).unwrap();
    fs::rename(saved, &dir).unwrap();
    let prior = fs::read(file()).unwrap();
    fs::write(root.join("b.ts"), "export const b = 1;").unwrap();
    assert_eq!(prepare()["deferred"], true);
    assert_eq!(fs::read(file()).unwrap(), prior);
    drop(reader);
    assert_eq!(prepare()["written"], 1);
    let snapshot = file();
    let bytes = fs::read(&snapshot).unwrap();
    let mut forged = bytes[..96].to_vec();
    let mut rows: Vec<Row> = serde_json::from_slice(&bytes[96..]).unwrap();
    for row in &mut rows {
        row.2.names = Box::default()
    }
    serde_json::to_writer(&mut forged, &rows).unwrap();
    assert_ne!(bytes, forged);
    fs::write(&snapshot, forged).unwrap();
    assert!(load().pin.is_none());
    fs::write(dir.join("pending"), b"killed").unwrap();
    assert_eq!(prepare()["written"], 2);
    assert!(!dir.join("pending").exists());
    assert_eq!(load().records.len(), 2);
    let key = home.join(".astrograph-auth/v1");
    fs::remove_file(&key).unwrap();
    assert!(load().pin.is_none());
    assert_eq!(prepare()["written"], 2);
    let other = home.join("other");
    fs::rename(&key, &other).unwrap();
    symlink(home.join("missing"), &key).unwrap();
    assert_eq!(prepare()["written"], 0);
    assert!(key.is_symlink());
    fs::remove_file(&key).unwrap();
    symlink(&other, &key).unwrap();
    assert!(load().pin.is_none());
    assert_eq!(prepare()["written"], 0);
    fs::remove_file(&key).unwrap();
    fs::hard_link(&other, &key).unwrap();
    assert!(load().pin.is_none());
    fs::remove_file(&other).unwrap();
    fs::set_permissions(&key, fs::Permissions::from_mode(0o644)).unwrap();
    assert!(load().pin.is_none());
    fs::set_permissions(&key, fs::Permissions::from_mode(0o600)).unwrap();
    let first = load();
    assert_eq!(first.records.len(), 2);
    assert_eq!(repository_inventory::reset(&root)["status"], "reset");
    assert_eq!(prepare()["written"], 2);
    let second = load();
    assert_eq!(second.records.len(), 2);
    assert_eq!(repository_inventory::reset(&root)["status"], "reset");
    drop(first);
    // A pinned obsolete generation cannot force out the sibling's shared slot.
    assert_eq!(prepare()["deferred"], true);
    drop(second);
    assert_eq!(prepare()["evicted"], true);
    assert_eq!(load().records.len(), 2);
    let id = repository_inventory::capture(&root).unwrap();
    let generation = repository_inventory::generation_for(&id).unwrap();
    assert_eq!(repository_inventory::reset(&root)["status"], "reset");
    assert!(
        id.publish(generation, || panic!("obsolete publisher reached rename"))
            .is_none()
    );
    // Saturation should preserve the existing hot set and admit a bounded subset.
    for i in 0..110 {
        let name = format!("n{i}{}", "x".repeat(970));
        fs::write(
            root.join(format!("more{i}.ts")),
            format!("import {{ {name} }} from './provider'; {name}();"),
        )
        .unwrap();
    }
    let pressure = prepare();
    assert_eq!(pressure["deferred"], true);
    let count = pressure["written"].as_u64().unwrap();
    assert!(count > 0 && count < 112);
    assert_eq!(pressure["unprepared"], 112 - count);
    assert_eq!(prepare()["reused"], count);
    assert_eq!(load().records.len(), count as usize);
    for i in 0..2 {
        assert!(dir.join(i.to_string()).metadata().unwrap().len() <= LIMIT as u64);
    }
    fs::write(dir.join("pending"), b"owned by checkout").unwrap();
    let captured = repository_inventory::capture(&dir).unwrap();
    assert!(Store::new(&dir, &captured, Generation::default(), true).is_none());
    assert_eq!(fs::read(dir.join("pending")).unwrap(), b"owned by checkout");
}
