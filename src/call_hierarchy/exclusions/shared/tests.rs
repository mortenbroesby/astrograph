use super::*;
use std::fs;
use std::os::unix::fs::{PermissionsExt, symlink};

#[test]
fn destination_excludes_other_pins_until_drop() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        fs::create_dir(&root).unwrap();
        fs::write(root.join("a.ts"), "export const a = 1;").unwrap();
        assert_eq!(
            crate::prepare_index::run(&root).unwrap()["relationships"]["written"],
            1
        );
        let captured = repository_inventory::capture(&root).unwrap();
        let store = Store::new(&root, &captured, Generation::default(), false).unwrap();
        assert!(store.destination(Some(0)).is_none());
        let destination = store.destination(Some(1)).unwrap();
        assert_eq!(destination.index, 1);
        assert!(!destination.replaced);
        assert!(store.load(1).is_none());
        assert!(store.destination(Some(1)).is_none());
        drop(destination);
        assert!(store.load(1).is_some());
        assert!(store.destination(Some(1)).is_some());
    });
}

#[test]
fn reset_reclaims_inactive_seed_before_expansion() {
    crate::test_cache::isolated(|home| {
        let root = home.join("seed");
        let sibling = home.join("expanded");
        for path in [&root, &sibling] {
            fs::create_dir(path).unwrap();
            fs::write(path.join("a.ts"), "export const a = 1;").unwrap();
        }
        let prepare =
            |path: &Path| crate::prepare_index::run(path).unwrap()["relationships"].clone();
        assert_eq!(prepare(&root)["written"], 1);
        let mut reader = Session::default();
        reader.refresh(&root);
        fs::write(sibling.join("b.ts"), "export const b = 2;").unwrap();
        assert_eq!(prepare(&sibling)["written"], 1);
        let dir = home.join("cache/references-v1");
        let expanded = fs::read(dir.join("0")).unwrap();
        reader.refresh(&root); // Last touch favors the smaller view.
        drop(reader);
        assert_eq!(repository_inventory::reset(&root)["status"], "reset");
        let (generation, captured) = repository_inventory::generation_with_root(&root);
        let store = Store::new(&root, &captured.unwrap(), generation.unwrap(), false).unwrap();
        // An unauthenticated header must not protect the expansion. Check both
        // recency hints before asking the real writer to reclaim the seed.
        let mut damaged = expanded.clone();
        damaged[0] ^= 1;
        fs::write(dir.join("0"), damaged).unwrap();
        Store::touch(&store.dir, 0);
        assert_eq!(store.destination(None).unwrap().index, 0);
        fs::write(dir.join("0"), &expanded).unwrap();
        assert_eq!(store.destination(None).unwrap().index, 1);
        Store::touch(&store.dir, 1);
        let seed_pin = store.pin_reader(1).unwrap();
        assert_eq!(store.destination(None).unwrap().index, 0);
        let expanded_pin = store.pin_reader(0).unwrap();
        assert!(store.destination(None).is_none());
        drop(seed_pin);
        assert_eq!(store.destination(None).unwrap().index, 1);
        drop(expanded_pin);
        assert_eq!(prepare(&root)["evicted"], true);
        assert_eq!(fs::read(dir.join("0")).unwrap(), expanded);
        assert_eq!(prepare(&sibling)["reused"], 2);
    });
}

#[test]
fn pinned_snapshot_expands_into_vacant_slot() {
    crate::test_cache::isolated(|home| {
        let root = home.join("seed");
        let sibling = home.join("expanded");
        for path in [&root, &sibling] {
            fs::create_dir(path).unwrap();
            fs::write(path.join("a.ts"), "export const a = 1;").unwrap();
        }
        let prepare =
            |path: &Path| crate::prepare_index::run(path).unwrap()["relationships"].clone();
        assert_eq!(prepare(&root)["written"], 1);
        let load = |path: &Path| {
            let mut reader = Session::default();
            reader.refresh(path);
            reader
        };
        let mut reader = load(&root);
        let dir = home.join("cache/references-v1");
        let snapshots = || SLOTS.map(|name| fs::read(dir.join(name.to_str().unwrap())).ok());
        let seed = snapshots();
        assert_eq!(seed.iter().flatten().count(), 1);
        fs::write(sibling.join("a.ts"), "export const a = 2;").unwrap();
        assert_eq!(prepare(&sibling)["deferred"], true);
        assert_eq!(snapshots(), seed);
        fs::write(sibling.join("a.ts"), "export const a = 1;").unwrap();
        fs::write(sibling.join("b.ts"), "export const b = 2;").unwrap();
        assert_eq!(prepare(&sibling)["written"], 1);
        reader.refresh(&root);
        assert_eq!(reader.records.len(), 1);
        let fresh = load(&sibling);
        assert_eq!(fresh.records.len(), 2);
        let expanded = snapshots();
        let pin = reader.pin.as_ref().unwrap().index as usize;
        assert_eq!(expanded[pin], seed[pin]);
        assert_eq!(prepare(&sibling)["reused"], 2);
        fs::write(sibling.join("b.ts"), "export const b = 3;").unwrap();
        assert_eq!(prepare(&sibling)["deferred"], true);
        assert_eq!(snapshots(), expanded);
        drop(fresh);
        assert_eq!(prepare(&sibling)["written"], 1);
        assert_eq!(snapshots()[pin], seed[pin]);
        assert_eq!(prepare(&sibling)["reused"], 2);
    });
}

#[test]
fn pinned_snapshot_expands_divergent_sibling() {
    crate::test_cache::isolated(|home| {
        let root = home.join("seed");
        let sibling = home.join("expanded");
        let original = "import { x } from './east'; export const a = x;";
        let changed = "import { x } from './west'; export const a = x;";
        for path in [&root, &sibling] {
            fs::create_dir(path).unwrap();
            fs::write(path.join("a.ts"), original).unwrap();
            fs::write(path.join("shared.ts"), "export const shared = 1;").unwrap();
        }
        let prepare =
            |path: &Path| crate::prepare_index::run(path).unwrap()["relationships"].clone();
        assert_eq!(prepare(&root)["written"], 2);
        let load = |path: &Path| {
            let mut reader = Session::default();
            reader.refresh(path);
            reader
        };
        let mut reader = load(&root);
        let dir = home.join("cache/references-v1");
        let snapshots = || SLOTS.map(|name| fs::read(dir.join(name.to_str().unwrap())).ok());
        let seed = snapshots();
        let importer = sibling.join("a.ts");
        let stamp = importer.metadata().unwrap().modified().unwrap();
        let edit = |source: &str| {
            fs::write(&importer, source).unwrap();
            fs::File::open(&importer)
                .unwrap()
                .set_modified(stamp)
                .unwrap();
            assert_eq!(importer.metadata().unwrap().modified().unwrap(), stamp);
        };
        edit(changed);
        fs::write(sibling.join("copy.ts"), changed).unwrap();
        // An overlapping replacement without growth and a larger disjoint set
        // must not consume the spare slot.
        assert_eq!(prepare(&sibling)["deferred"], true);
        fs::write(sibling.join("shared.ts"), "export const other = 1;").unwrap();
        fs::write(sibling.join("b.ts"), "export const b = 2;").unwrap();
        assert_eq!(prepare(&sibling)["deferred"], true);
        assert_eq!(snapshots(), seed);
        fs::write(sibling.join("shared.ts"), "export const shared = 1;").unwrap();
        assert_eq!(prepare(&sibling)["written"], 2);
        reader.refresh(&root);
        assert_eq!(reader.records.len(), 2);
        let fresh = load(&sibling);
        assert_eq!(fresh.records.len(), 4);
        assert!(
            reader
                .import_records
                .values()
                .any(|items| !items.is_empty())
        );
        assert!(
            reader
                .import_records
                .keys()
                .all(|key| fresh.import_records.contains_key(key))
        );
        let expanded = snapshots();
        let pin = reader.pin.as_ref().unwrap().index as usize;
        assert_eq!(expanded[pin], seed[pin]);
        assert_eq!(prepare(&sibling)["reused"], 3);
        fs::remove_file(sibling.join("copy.ts")).unwrap();
        edit(original);
        assert_eq!(prepare(&sibling)["reused"], 3);
        edit(changed);
        fs::write(sibling.join("b.ts"), "export const b = 3;").unwrap();
        assert_eq!(prepare(&sibling)["deferred"], true);
        assert_eq!(snapshots(), expanded);
        drop(fresh);
        assert_eq!(prepare(&sibling)["written"], 1);
        assert_eq!(snapshots()[pin], seed[pin]);
        assert_eq!(prepare(&sibling)["reused"], 3);
    });
}

#[test]
fn shared_snapshot_recovery() {
    crate::test_cache::isolated(|home| {
        use crate::prepare_index::run;
        let root = home.join("checkout");
        fs::create_dir(&root).unwrap();
        let src = "// λ\nimport type { T } from './types'; import { alpha as alias, type U } from './provider'; import { beta } from './other'; alias();";
        fs::write(root.join("a.ts"), src).unwrap();
        fs::write(root.join("b.ts"), src).unwrap();
        let prepare = || run(&root).unwrap()["relationships"].clone();
        let syntax = Dialect::from_path(Path::new("a.ts")).unwrap();
        let mut late = Session::default();
        late.refresh(&root);
        assert!(late.pin.is_none());
        let mut budget = ScanBudget::new();
        let private = "import { local } from './checkout'; local();";
        for text in [src, private] {
            let tree = crate::declarations::parse_javascript(text, syntax).unwrap();
            let nodes: Vec<_> = crate::local_import::use_site::nodes(tree.root_node()).collect();
            let super::super::Probe::Miss(slot) = late.probe(syntax, text, "missing", &mut budget)
            else {
                panic!("expected private miss");
            };
            slot.finish(&budget, 0, text, &nodes);
            late.import_spans(syntax, text).unwrap();
        }
        let mut growing = Session::default();
        growing.refresh(&root);
        growing.import_spans(syntax, private).unwrap();
        let mut limited = Session::default();
        limited.refresh(&root);
        limited.import_spans(syntax, private).unwrap();
        limited.bytes = MAX_PAYLOAD - 1;
        limited.import_bytes = super::super::MAX_IMPORT_BYTES - 1;
        let local_bytes = late.bytes;
        let local_import_bytes = late.import_bytes;
        assert_eq!(prepare()["written"], 1);
        // A transient writer lock must not erase the private view or suppress a retry.
        let captured = repository_inventory::capture(&root).unwrap();
        let store = Store::new(&root, &captured, Generation::default(), false).unwrap();
        let writer = store.destination(Some(1)).unwrap();
        late.refresh(&root);
        assert!(late.pin.is_none());
        assert_eq!(late.records.len(), 2);
        drop(writer);
        late.refresh(&root);
        assert_eq!(late.records.len(), 2);
        assert_eq!(late.bytes, local_bytes);
        assert_eq!(late.import_bytes, local_import_bytes);
        assert!(matches!(
            late.probe(syntax, src, "missing", &mut budget),
            super::super::Probe::Hit(_)
        ));
        assert_eq!(
            late.shared_hits, 0,
            "private hit must not be credited as shared"
        );
        late.import_spans(syntax, private).unwrap();
        assert_eq!(late.import_span_hits(), 1);
        limited.refresh(&root);
        assert!(limited.records.is_empty());
        assert_eq!(limited.import_records.len(), 1);
        assert_eq!(limited.bytes, MAX_PAYLOAD - 1);
        assert_eq!(limited.import_bytes, super::super::MAX_IMPORT_BYTES - 1);
        growing.refresh(&root);
        assert!(matches!(
            growing.probe(syntax, src, "missing", &mut budget),
            super::super::Probe::Hit(_)
        ));
        assert_eq!(growing.shared_hits, 1);
        for text in [src, private] {
            growing.import_spans(syntax, text).unwrap();
        }
        assert_eq!(growing.import_span_hits(), 2);
        assert_eq!(growing.import_bytes, local_import_bytes);
        assert!(growing.pin.is_some());
        let load = || {
            let mut session = Session::default();
            session.refresh(&root);
            session
        };
        let mut reader = load();
        let spans = reader.import_spans(syntax, src).unwrap();
        assert_eq!(reader.import_span_hits(), 1);
        let live = crate::call_hierarchy::reexports::collect_import_spans(syntax, src).unwrap();
        assert_eq!(spans.len(), 2);
        assert_eq!(spans.len(), live.len());
        for (prepared, current) in spans.iter().zip(live.iter()) {
            assert_eq!(
                (prepared.source.start, prepared.source.end, prepared.visits),
                (current.source.start, current.source.end, current.visits)
            );
            let fields = |item: &super::super::ImportStatement| {
                item.names
                    .iter()
                    .map(|(visit, span)| (*visit, span.start, span.end))
                    .collect::<Vec<_>>()
            };
            assert_eq!(fields(prepared), fields(current));
        }
        assert_eq!(spans[0].names[0].1.source_text(src), "alpha");
        let changed = src.replace("alpha", "bravo");
        assert_eq!(
            reader.import_spans(syntax, &changed).unwrap()[0].names[0]
                .1
                .source_text(&changed),
            "bravo"
        );
        assert_eq!(reader.import_span_hits(), 1);
        let sources = std::collections::BTreeMap::from([
            (PathBuf::from("a.ts"), src.to_owned()),
            (
                PathBuf::from("barrel.ts"),
                "export { alpha } from './provider';".to_owned(),
            ),
        ]);
        for visits in 0..=spans[0].visits + 1 {
            let run = |session: Option<&mut Session>| {
                let mut budget = ScanBudget {
                    visits: Some(visits),
                    ..ScanBudget::new()
                };
                let (_, reason) = reexports::Hops::references(
                    &root,
                    &sources,
                    Path::new("provider.ts"),
                    "alpha",
                    &mut budget,
                    session,
                );
                (reason, budget.visits, budget.config_by_directory)
            };
            let before = reader.import_span_hits();
            let actual = run(Some(&mut reader));
            assert_eq!(actual, run(None));
            assert_eq!(reader.import_span_hits(), before + 1);
            assert_eq!(actual.0.is_some(), visits < spans[0].visits);
        }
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
        assert_eq!(prepare()["deferred"], true);
        drop(growing);
        // Duplicate-only and capacity-limited readers did not adopt anything.
        // They cannot prevent a sibling from publishing a useful change.
        assert_eq!(prepare()["written"], 1);
        assert!(late.pin.is_none() && limited.pin.is_none());
        late.refresh(&root);
        assert!(late.pin.is_some());
        assert!(matches!(
            late.probe(syntax, "export const b = 1;", "missing", &mut budget),
            super::super::Probe::Hit(_)
        ));
        assert_eq!(late.shared_hits, 1);
        drop(late);
        drop(limited);
        let snapshot = file();
        let bytes = fs::read(&snapshot).unwrap();
        let mut forged = bytes[..96].to_vec();
        let mut rows: Vec<Row> = serde_json::from_slice(&bytes[96..]).unwrap();
        let (generation, checkout) = repository_inventory::generation_with_root(&root);
        let store = Store::new(&root, &checkout.unwrap(), generation.unwrap(), false).unwrap();
        // A producer error may give a malformed span valid authentication.
        for bad_visit in [false, true] {
            let mut damaged: Vec<Row> = serde_json::from_slice(&bytes[96..]).unwrap();
            let data = damaged
                .iter_mut()
                .find_map(|r| match &mut r.3 {
                    Some(Offsets::Ready(v)) => Some(v),
                    _ => None,
                })
                .unwrap();
            if bad_visit {
                data[0].3[0].0 = 0;
            } else {
                data[0].1 = u32::MAX;
            }
            let mut signed = bytes[..96].to_vec();
            serde_json::to_writer(&mut signed, &damaged).unwrap();
            let tag = blake3::keyed_hash(&store.key, &signed[32..]);
            signed[..32].copy_from_slice(tag.as_bytes());
            fs::write(&snapshot, signed).unwrap();
            let mut fresh = load();
            let repaired = fresh.import_spans(syntax, src).unwrap();
            assert_eq!(fresh.import_span_hits(), 0);
            assert_eq!(repaired[0].names[0].1.source_text(src), "alpha");
        }
        fs::write(&snapshot, &bytes).unwrap();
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
        let mut stale = first;
        stale.refresh(&root);
        assert!(stale.import_records.is_empty());
        assert!(stale.import_spans(syntax, src).is_some());
        assert_eq!(stale.import_span_hits(), 0);
        drop(stale);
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
        let snapshots =
            || [0, 1].map(|i| blake3::hash(&fs::read(dir.join(i.to_string())).unwrap()));
        let saturated = snapshots();
        assert_eq!(prepare()["reused"], count);
        assert_eq!(snapshots(), saturated);
        let pressured = load();
        assert_eq!(pressured.records.len(), count as usize);
        assert!(pressured.import_records.len() < count as usize - 1);
        // Keep one cached exclusion whose offsets did not fit. No new
        // exclusion is available to trigger publication after shrinking.
        let mut survivor = None;
        for i in 0..110 {
            let path = root.join(format!("more{i}.ts"));
            let source = fs::read_to_string(&path).unwrap();
            let key = (syntax.key_bytes(), blake3::hash(source.as_bytes()));
            if survivor.is_none()
                && pressured.records.contains_key(&key)
                && !pressured.import_records.contains_key(&key)
            {
                survivor = Some(source);
            } else {
                fs::remove_file(path).unwrap();
            }
        }
        let source = survivor.unwrap();
        let before = snapshots();
        assert_eq!(prepare()["deferred"], true);
        assert_eq!(snapshots(), before);
        drop(pressured);
        let repaired = prepare();
        assert_eq!(repaired["written"], 0);
        assert_eq!(repaired["deferred"], false);
        let after = snapshots();
        assert_ne!(before, after);
        let mut fresh = load();
        let actual = fresh.import_spans(syntax, &source).unwrap();
        assert_eq!(fresh.import_span_hits(), 1);
        let live = reexports::collect_import_spans(syntax, &source).unwrap();
        assert_eq!(
            actual.iter().map(pack).collect::<Vec<_>>(),
            live.iter().map(pack).collect::<Vec<_>>()
        );
        drop(fresh);
        assert_eq!(prepare()["deferred"], false);
        assert_eq!(snapshots(), after);
        for i in 0..2 {
            assert!(dir.join(i.to_string()).metadata().unwrap().len() <= LIMIT as u64);
        }
        fs::write(dir.join("pending"), b"owned by checkout").unwrap();
        let captured = repository_inventory::capture(&dir).unwrap();
        assert!(Store::new(&dir, &captured, Generation::default(), true).is_none());
        assert_eq!(fs::read(dir.join("pending")).unwrap(), b"owned by checkout");
        fs::remove_dir_all(&dir).unwrap();
        memory_pressure_recovery(home, syntax).unwrap();
        cross_checkout_import_spans(home).unwrap();
    });
}

fn memory_pressure_recovery(
    home: &Path,
    syntax: Dialect,
) -> Result<(), Box<dyn std::error::Error>> {
    // Even the last file has an eligible record. The aggregate memory
    // budget runs out before the on-disk admission pass sees it.
    let root = home.join("many-imports");
    fs::create_dir(&root)?;
    let statements = "import './dep';\n".repeat(450);
    let paths = (0..30)
        .map(|i| {
            let path = root.join(format!("many{i:02}.ts"));
            fs::write(&path, format!("// {i}\n{statements}"))?;
            Ok(path)
        })
        .collect::<std::io::Result<Vec<_>>>()?;
    let prepare = || crate::prepare_index::run(&root).map(|v| v["relationships"].clone());
    assert_eq!(prepare()?["written"], paths.len());
    let mut snapshot = Session::default();
    snapshot.refresh(&root);
    for path in &paths {
        let key = (syntax.key_bytes(), blake3::hash(&fs::read(path)?));
        assert!(snapshot.import_records.contains_key(&key) || snapshot.missing.contains_key(&key));
    }
    drop(snapshot);
    let (last, remove) = paths.split_last().ok_or("no files")?;
    let source = fs::read_to_string(last)?;
    for path in remove {
        fs::remove_file(path)?;
    }
    let result = prepare()?;
    assert_eq!(result["reused"], 1);
    assert_eq!(result["deferred"], false);
    let mut reader = Session::default();
    reader.refresh(&root);
    assert_eq!(
        reader
            .import_spans(syntax, &source)
            .ok_or("no imports")?
            .len(),
        450
    );
    assert_eq!(reader.import_span_hits(), 1);
    Ok(())
}

fn cross_checkout_import_spans(home: &Path) -> Result<(), Box<dyn std::error::Error>> {
    use crate::call_hierarchy::lookup_mode_with_budget;
    use serde_json::json;

    let a = home.join("span-a");
    let b = home.join("span-b");
    let source = "// λ prefix\nimport type { T } from './types'; import { alpha as direct } from './core'; import { forwarded as alias } from './barrel'; direct(); alias();";
    let sibling = "// unchanged sibling\nimport { alpha as sibling } from './core'; sibling();";
    for root in [&a, &b] {
        fs::create_dir(root)?;
        fs::write(root.join("core.ts"), "export function alpha() {}\n")?;
        fs::write(
            root.join("barrel.ts"),
            "export { alpha as forwarded } from './core';\n",
        )?;
        fs::write(root.join("read.ts"), source)?;
        fs::write(root.join("sibling.ts"), sibling)?;
    }
    assert!(
        crate::prepare_index::run(&a)?["relationships"]["written"]
            .as_u64()
            .unwrap_or_default()
            > 0
    );
    let mut reader = Session::default();
    reader.refresh(&b);
    let syntax = Dialect::from_path(Path::new("read.ts")).ok_or("TypeScript dialect")?;
    assert_eq!(reader.import_span_hits(), 0);
    let spans = reader.import_spans(syntax, source).ok_or("import spans")?;
    assert_eq!(
        reader.import_span_hits(),
        1,
        "fresh B must hydrate A's prepared spans"
    );
    let live = reexports::collect_import_spans(syntax, source).ok_or("import spans")?;
    assert_eq!(
        spans.iter().map(pack).collect::<Vec<_>>(),
        live.iter().map(pack).collect::<Vec<_>>()
    );
    let start = source.find("'./core'").ok_or("module")?;
    assert_eq!(
        (spans[0].source.start as usize, spans[0].source.end as usize),
        (start, start + "'./core'".len())
    );
    let name = source.find("alpha").ok_or("import")?;
    assert_eq!(
        (
            spans[0].names[0].1.start as usize,
            spans[0].names[0].1.end as usize
        ),
        (name, name + "alpha".len())
    );
    let compare = |reader: &mut Session, text: &str, expected_hits| -> Result<(), &'static str> {
        let spans = reader.import_spans(syntax, text).ok_or("cached spans")?;
        let live = reexports::collect_import_spans(syntax, text).ok_or("live spans")?;
        assert_eq!(
            spans.iter().map(pack).collect::<Vec<_>>(),
            live.iter().map(pack).collect::<Vec<_>>()
        );
        assert_eq!(reader.import_span_hits(), expected_hits);
        Ok(())
    };
    compare(&mut reader, sibling, 2)?;
    let changed = source.replace("direct();", "direct(); direct();");
    fs::write(b.join("read.ts"), &changed)?;
    compare(&mut reader, &changed, 2)?;
    compare(&mut reader, sibling, 3)?;
    fs::write(b.join("read.ts"), source)?;

    let run = |session: Option<&mut Session>, visits| {
        lookup_mode_with_budget(
            &b,
            &json!({"repo": b, "symbol_id": "core.ts::alpha#function"}),
            ScanBudget {
                visits: Some(visits),
                ..ScanBudget::new()
            },
            true,
            session,
        )
    };
    let full = run(None, 4_000_000)?;
    assert!(
        full["reference_count"].as_u64().unwrap_or_default() >= 3,
        "direct, forwarded and sibling references: {full}"
    );
    let mut reached = false;
    let mut earlier_evidence = false;
    for visits in 0..=2000 {
        let expected = run(None, visits);
        let actual = run(Some(&mut reader), visits);
        assert_eq!(actual, expected, "visits={visits}");
        if let Ok(value) = &expected {
            earlier_evidence |=
                value["reference_count"].as_u64().unwrap_or(0) > 0 && value != &full;
        }
        if expected.as_ref() == Ok(&full) {
            reached = true;
            break;
        }
    }
    assert!(
        reached,
        "budget sweep must reach the complete nonempty answer"
    );
    assert!(
        earlier_evidence,
        "exhaustion must retain earlier reference evidence"
    );
    Ok(())
}

#[test]
fn current_facts_take_priority_over_unused_history() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        fs::create_dir(&root).unwrap();
        for i in 0..798 {
            fs::write(
                root.join(format!("f{i:04}.ts")),
                format!("export const f{i} = 1;\n"),
            )
            .unwrap();
        }
        let prepare = || crate::prepare_index::run(&root).unwrap()["relationships"].clone();
        assert_eq!(prepare()["written"], 798);
        for i in 0..600 {
            fs::write(
                root.join(format!("f{i:04}.ts")),
                format!("export const replacement{i} = 2;\n"),
            )
            .unwrap();
        }
        fs::copy(root.join("f0000.ts"), root.join("duplicate.ts")).unwrap();
        let result = prepare();
        assert_eq!(result["reused"], 198);
        assert_eq!(result["written"], 600);
        assert_eq!(result["unprepared"], 0);
        assert_eq!(prepare()["reused"], 798);
    });
}

#[test]
fn current_hits_survive_late_inputs_at_capacity() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        fs::create_dir(&root).unwrap();
        let prepare = || crate::prepare_index::run(&root).unwrap()["relationships"].clone();
        for i in 0..400 {
            fs::write(
                root.join(format!("z{i}.ts")),
                format!("export const z{i} = 1;\n"),
            )
            .unwrap();
        }
        assert_eq!(prepare()["written"], 400);
        for i in 0..MAX_FILES {
            fs::write(
                root.join(format!("a{i:04}.ts")),
                format!("export const a{i} = 2;\n"),
            )
            .unwrap();
        }
        let report = prepare();
        assert_eq!(report["reused"], 400);
        assert_eq!(report["evicted"], false);
        assert_eq!(report["status"], "partial");
        assert_eq!(report["deferred"], true);
        assert_eq!(prepare()["written"], 0);
    });
}

#[test]
fn unsupported_overflow_does_not_hide_the_last_eligible_fact() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        fs::create_dir(&root).unwrap();
        let prepare = || crate::prepare_index::run(&root).unwrap()["relationships"].clone();
        for i in 0..400 {
            fs::write(
                root.join(format!("f{i}.ts")),
                format!("export const f{i} = 1;"),
            )
            .unwrap();
        }
        assert_eq!(prepare()["written"], 400);
        for i in 0..624 {
            fs::write(
                root.join(format!("f{i}.ts")),
                format!("export const f{i} = 2;"),
            )
            .unwrap();
        }
        for i in 0..400 {
            fs::write(
                root.join(format!("u{i}.ts")),
                format!("import {{ 'foo' as foo }} from './dep'; // {i}"),
            )
            .unwrap();
        }
        fs::write(root.join("z.ts"), "export const finalValue = 2;").unwrap();
        let report = prepare();
        assert_eq!(report["written"], 625);
        assert_eq!(report["unprepared"], 400);
        assert_eq!(prepare()["reused"], 625);
    });
}

#[test]
fn staged_offsets_do_not_displace_current_facts() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        fs::create_dir(&root).unwrap();
        let prepare = || crate::prepare_index::run(&root).unwrap()["relationships"].clone();
        for i in 0..798 {
            fs::write(
                root.join(format!("f{i}.ts")),
                format!("export const f{i} = 1;"),
            )
            .unwrap();
        }
        assert_eq!(prepare()["written"], 798);
        for i in 0..798 {
            let path = root.join(format!("f{i}.ts"));
            if i < 226 {
                fs::write(path, format!("export const f{i} = 2;")).unwrap();
            } else {
                fs::remove_file(path).unwrap();
            }
        }
        let imports = "import './dep';\n".repeat(450);
        for i in 0..30 {
            fs::write(root.join(format!("z{i}.ts")), format!("// {i}\n{imports}")).unwrap();
        }
        let report = prepare();
        assert_eq!(report["written"], 256);
        assert_eq!(report["deferred"], true);
        assert_eq!(report["unprepared"], 0);
        assert_eq!(prepare()["reused"], 256);
    });
}

#[test]
fn staged_record_charge_and_newest_offset_displacement() {
    use crate::source_range::ByteSpan;

    let record = Record {
        shared: false,
        names: vec!["quoted\"\\名".into()].into_boxed_slice(),
        visits: 1,
        unresolved: 0,
    };
    let spans = [super::super::ImportStatement {
        source: ByteSpan::new(1, 8),
        visits: 1,
        names: vec![(0, ByteSpan::new(2, 5))].into_boxed_slice(),
    }];
    let keys = [
        (*b"\0\x7f\x80\xff", blake3::hash(b"one")),
        (*b"test", blake3::hash(b"two")),
        (*b"last", blake3::hash(b"three")),
    ];
    let record_len = serde_json::to_vec(&record).unwrap().len();
    let [first, second] = [keys[0], keys[1]].map(|key| encode(key, &record, &spans).unwrap().len());
    let mut short = Overflow::default();
    short.stage(
        keys[0],
        "one.ts".into(),
        &record,
        Some(&spans),
        record_len + first - 1,
    );
    assert_eq!(short.bytes, record_len);
    assert!(short.rows[0].offsets.is_none());
    assert_eq!(short.rows[0].needed, Some(first));

    let limit = 2 * record_len + first + second;
    let mut staged = Overflow::default();
    staged.stage(keys[0], "one.ts".into(), &record, Some(&spans), limit);
    staged.stage(keys[1], "two.ts".into(), &record, Some(&spans), limit);
    assert_eq!(staged.bytes, limit);
    assert!(staged.rows[1].offsets.is_some());
    staged.stage(keys[2], "three.ts".into(), &record, None, limit);
    assert_eq!(staged.bytes, 3 * record_len + first);
    assert_eq!(
        staged.rows[0].offsets.as_ref(),
        Some(&serde_json::to_vec(&[pack(&spans[0])]).unwrap())
    );
    assert!(staged.rows[1].offsets.is_none());
    let old: Vec<_> = (0..3).map(|i| (*b"old!", blake3::hash(&[i]))).collect();
    let mut session = Session::default();
    for key in &old {
        session.records.insert(
            *key,
            Record {
                shared: false,
                names: Box::new([]),
                visits: 1,
                unresolved: 0,
            },
        );
    }
    let mut retry = HashMap::new();
    assert!(staged.admit(
        &mut session,
        &old.into_iter().collect(),
        &HashSet::new(),
        &mut retry
    ));
    assert!(session.import_records.contains_key(&keys[0]));
    assert_eq!(
        session.import_records[&keys[0]]
            .iter()
            .map(pack)
            .collect::<Vec<_>>(),
        spans.iter().map(pack).collect::<Vec<_>>()
    );
    assert_eq!(session.missing.get(&keys[1]), Some(&second));
    assert_eq!(retry.get(&keys[1]), Some(&PathBuf::from("two.ts")));
}

#[test]
fn packed_snapshot_exact_fit_and_one_byte_short() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        fs::create_dir(&root).unwrap();
        crate::prepare_index::run(&root).unwrap();
        let (generation, captured) = repository_inventory::generation_with_root(&root);
        let store = Store::new(&root, &captured.unwrap(), generation.unwrap(), true).unwrap();
        let hit = (*b"test", blake3::hash(b"hit"));
        let addition = (*b"test", blake3::hash(b"addition"));
        let record = || Record {
            shared: false,
            names: Box::new([]),
            visits: 1,
            unresolved: 0,
        };
        let mut session = Session::default();
        session.records.insert(hit, record());
        session.records.insert(addition, record());
        let data = Collected {
            root,
            retry: HashMap::new(),
            session,
            store,
            reused: 1,
            added: 1,
            duplicates: 0,
            slot: None,
            seen: [hit, addition].into_iter().collect(),
            previous: [hit].into_iter().collect(),
            history_dropped: false,
        };
        let row = |key: Key| {
            serde_json::to_vec(&(
                key.0,
                key.1.to_hex().as_str(),
                &data.session.records[&key],
                Option::<usize>::None,
            ))
            .unwrap()
        };
        let hit = row(hit);
        let addition = row(addition);
        // Measure the wire format independently of the packing algorithm.
        let hit_only = 96 + b"[]".len() + hit.len();
        let budget = hit_only + b",".len() + addition.len();
        let exact = pack_snapshot(&data, budget, false).unwrap();
        assert_eq!(exact.rows, [hit.clone(), addition]);
        assert_eq!(exact.written, 1);
        let short = pack_snapshot(&data, budget - 1, false).unwrap();
        assert_eq!(short.rows, [hit]);
        assert_eq!(short.written, 0);
        assert!(pack_snapshot(&data, hit_only - 1, false).is_none());
    });
}

#[test]
fn existing_v1_key_survives_reads_and_preparation() {
    crate::test_cache::isolated(|home| {
        let root = home.join("root");
        let cache = home.join("cache");
        let keys = home.join(".astrograph-auth");
        for path in [&root, &cache, &keys] {
            fs::create_dir(path).unwrap();
            fs::set_permissions(path, fs::Permissions::from_mode(0o700)).unwrap();
        }
        let path = keys.join("v1");
        let bytes = [0x81; 32];
        fs::write(&path, bytes).unwrap();
        fs::set_permissions(&path, fs::Permissions::from_mode(0o600)).unwrap();
        assert_eq!(auth::key(&root, &cache, false), Some(bytes));
        assert_eq!(auth::key(&root, &cache, true), Some(bytes));
        assert_eq!(fs::read(path).unwrap(), bytes);
    });
}

#[test]
fn publication_stays_in_the_opened_directory() {
    crate::test_cache::isolated(|home| {
        let cache = home.join("cache");
        fs::create_dir(&cache).unwrap();
        fs::set_permissions(&cache, fs::Permissions::from_mode(0o700)).unwrap();
        let dir = auth::cache(&cache, true).unwrap();
        let path = cache.join("references-v1");
        let original = cache.join("original");
        fs::rename(&path, &original).unwrap();
        fs::create_dir(&path).unwrap();
        fs::write(path.join("pending"), b"unrelated").unwrap();
        auth::pending(&dir).unwrap().write_all(b"snapshot").unwrap();
        assert!(auth::pending(&dir).is_none());
        auth::commit(&dir, c"0").unwrap();
        assert_eq!(fs::read(original.join("0")).unwrap(), b"snapshot");
        assert_eq!(fs::read(path.join("pending")).unwrap(), b"unrelated");
        assert!(!path.join("0").exists());
    });
}
