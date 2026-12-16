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
    let src = "// λ\nimport type { T } from './types'; import { alpha as alias, type U } from './provider'; import { beta } from './other'; alias();";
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
    assert_eq!(prepare()["written"], 1);
    let snapshot = file();
    let bytes = fs::read(&snapshot).unwrap();
    let mut forged = bytes[..96].to_vec();
    let mut rows: Vec<Row> = serde_json::from_slice(&bytes[96..]).unwrap();
    let (generation, checkout) = repository_inventory::generation_with_root(&root);
    let store = Store::new(&root, &checkout.unwrap(), generation.unwrap(), false).unwrap();
    // A producer error may give a malformed span valid authentication.
    for bad_visit in [false, true] {
        let mut damaged: Vec<Row> = serde_json::from_slice(&bytes[96..]).unwrap();
        let data = damaged.iter_mut().find_map(|r| r.3.as_mut()).unwrap();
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
    assert_eq!(prepare()["reused"], count);
    let pressured = load();
    assert_eq!(pressured.records.len(), count as usize);
    assert!(pressured.import_records.len() < count as usize - 1);
    drop(pressured);
    for i in 0..2 {
        assert!(dir.join(i.to_string()).metadata().unwrap().len() <= LIMIT as u64);
    }
    fs::write(dir.join("pending"), b"owned by checkout").unwrap();
    let captured = repository_inventory::capture(&dir).unwrap();
    assert!(Store::new(&dir, &captured, Generation::default(), true).is_none());
    assert_eq!(fs::read(dir.join("pending")).unwrap(), b"owned by checkout");
    fs::remove_dir_all(&dir).unwrap();
    cross_checkout_import_spans(&home).unwrap();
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
