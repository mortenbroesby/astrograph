mod mcp_client;

use serde_json::{Value, json};
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::path::Path;
use std::process::{Command, Stdio};

fn search(
    root: &Path,
    cache: Option<&Path>,
    name: &str,
    mode: &str,
) -> Result<(Value, String), Box<dyn std::error::Error>> {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_astrograph"));
    cmd.env_remove("ASTROGRAPH_CACHE_DIR");
    cmd.env(
        "ASTROGRAPH_NO_CACHE",
        if cache.is_some() { "0" } else { "1" },
    );
    if let Some(cache) = cache {
        cmd.env("ASTROGRAPH_CACHE_DIR", cache);
    }
    let mut child = cmd
        .args(["serve", "--root"])
        .arg(root)
        .env("ASTROGRAPH_INDEX_STATS", "1")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    let mut input = child.stdin.take().ok_or("missing stdin")?;
    let mut output = BufReader::new(child.stdout.take().ok_or("missing stdout")?);
    mcp_client::initialize(&mut input, &mut output)?;
    writeln!(
        input,
        "{}",
        json!({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_code","arguments":{"mode":mode,"query":name}}})
    )?;
    let mut line = String::new();
    output.read_line(&mut line)?;
    drop(input);
    let out = child.wait_with_output()?;
    assert!(out.status.success());
    Ok((serde_json::from_str(&line)?, String::from_utf8(out.stderr)?))
}

fn prepare(root: &Path, cache: &Path) -> Result<Value, Box<dyn std::error::Error>> {
    let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["prepare-index", "--root"])
        .arg(root)
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", cache)
        .output()?;
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    Ok(serde_json::from_slice(&output.stdout)?)
}

fn reset(root: &Path, cache: &Path, enabled: bool) -> Result<Value, Box<dyn std::error::Error>> {
    let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["reset-index", "--root"])
        .arg(root)
        .env("ASTROGRAPH_NO_CACHE", if enabled { "0" } else { "1" })
        .env("ASTROGRAPH_CACHE_DIR", cache)
        .output()?;
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    Ok(serde_json::from_slice(&output.stdout)?)
}

#[test]
fn resets_one_prepared_checkout_scope() -> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!("astrograph-reset-test-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    fs::write(
        root.join("app.ts"),
        "export function price() { return 2; }\n",
    )?;
    assert_eq!(prepare(&root, &cache)?["status"], "complete");

    let result = reset(&root, &cache, true)?;
    assert_eq!(result["status"], "reset");
    assert_eq!(result["root"], root.canonicalize()?.to_str().unwrap());
    assert_eq!(reset(&root, &cache, false)?["status"], "unavailable");
    assert_eq!(
        reset(&tmp.join("missing"), &cache, true)?["status"],
        "unavailable"
    );
    let generation = result["generation"].as_i64().unwrap();
    assert_eq!(prepare(&root, &cache)?["written"], 1);

    fs::rename(&root, tmp.join("old"))?;
    fs::create_dir(&root)?;
    fs::write(
        root.join("app.ts"),
        "export function replacement() { return 5; }\n",
    )?;
    assert_eq!(reset(&root, &cache, true)?["status"], "stale");
    let replacement = prepare(&root, &cache)?;
    assert_eq!(replacement["inventory"], "recorded");
    assert_eq!(replacement["written"], 1);

    fs::rename(&root, tmp.join("replacement"))?;
    fs::rename(tmp.join("old"), &root)?;
    assert_eq!(prepare(&root, &cache)?["inventory"], "recorded");
    let restored = reset(&root, &cache, true)?;
    assert_eq!(restored["generation"], generation + 1);
    let rebuilt = prepare(&root, &cache)?;
    assert_eq!(rebuilt["written"], 1);
    assert_eq!(rebuilt["reused"], 0);

    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn resets_isolate_generations_and_keep_the_sibling_warm() -> Result<(), Box<dyn std::error::Error>>
{
    let tmp =
        std::env::temp_dir().join(format!("astrograph-reset-siblings-{}", std::process::id()));
    let left = tmp.join("left");
    let right = tmp.join("right");
    let cache = tmp.join("cache");
    fs::create_dir_all(&left)?;
    fs::create_dir_all(&right)?;
    fs::create_dir(&cache)?;
    for root in [&left, &right] {
        fs::write(
            root.join("app.ts"),
            "export function price() { return 2; }\n",
        )?;
        fs::write(root.join("shared.ts"), "export const receipt = 1;\n")?;
        assert_eq!(prepare(root, &cache)?["status"], "complete");
    }
    fs::write(
        left.join("app.ts"),
        "export function price() { return 3; }\n",
    )?;
    assert_eq!(reset(&left, &cache, true)?["status"], "reset");

    let (_, sibling_stats) = search(&right, Some(&cache), "price", "declarations")?;
    assert!(
        sibling_stats.contains("parsed=0 reused=2"),
        "{sibling_stats}"
    );
    let (target, target_stats) = search(&left, Some(&cache), "price", "declarations")?;
    assert!(target_stats.contains("parsed=2 reused=0"), "{target_stats}");
    assert!(
        target["result"]["content"][0]["text"]
            .as_str()
            .unwrap()
            .contains("return 3")
    );

    let registry = cache.join("inventory-v1.sqlite3");
    let saved = cache.join("inventory.backup");
    let declarations = cache.join("declarations-v1.sqlite3");
    fs::rename(&registry, &saved)?;
    fs::write(&registry, b"unreadable registry")?;
    let before = fs::read(&declarations)?;
    let (live, stats) = search(&left, Some(&cache), "price", "declarations")?;
    assert!(stats.contains("parsed=2 reused=0"), "{stats}");
    assert!(
        live["result"]["content"][0]["text"]
            .as_str()
            .unwrap()
            .contains("return 3")
    );
    assert_eq!(fs::read(&declarations)?, before);
    fs::remove_file(&registry)?;
    fs::rename(&saved, &registry)?;

    assert_eq!(reset(&right, &cache, true)?["status"], "reset");
    let independently_rebuilt = prepare(&right, &cache)?;
    assert_eq!(independently_rebuilt["written"], 2);
    assert_eq!(independently_rebuilt["reused"], 0);

    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[cfg(unix)]
#[test]
fn shared_cache_reuses_source_without_registerable_git_metadata()
-> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!(
        "astrograph-reset-unregistered-{}",
        std::process::id()
    ));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::write(
        root.join("app.ts"),
        "export function price() { return 2; }\n",
    )?;
    std::os::unix::fs::symlink(".git", root.join(".git"))?;
    let prepared = prepare(&root, &cache)?;
    assert_eq!(prepared["status"], "complete");
    assert_eq!(prepared["written"], 1);
    assert_eq!(prepared["inventory"], "unavailable");
    assert!(!cache.join("inventory-v1.sqlite3").exists());
    assert_eq!(reset(&root, &cache, true)?["status"], "unavailable");

    let (_, first_lexical) = search(&root, Some(&cache), "price", "lexical")?;
    assert!(first_lexical.contains("reused=0"), "{first_lexical}");
    for mode in ["lexical", "declarations"] {
        let (_, warm) = search(&root, Some(&cache), "price", mode)?;
        assert!(warm.contains("reused=1"), "{warm}");
    }
    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn lists_a_prepared_checkout_after_a_fresh_process() -> Result<(), Box<dyn std::error::Error>> {
    let tmp =
        std::env::temp_dir().join(format!("astrograph-inventory-test-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    fs::write(
        root.join("app.ts"),
        "export function price() { return 2; }\n",
    )?;

    let empty = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared"])
        .current_dir(&tmp)
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    assert!(empty.status.success());
    let empty: Value = serde_json::from_slice(&empty.stdout)?;
    assert_eq!(empty["status"], "complete");
    assert_eq!(empty["roots"], json!([]));
    assert_eq!(fs::read_dir(&cache)?.count(), 0);

    let prepared = prepare(&root, &cache)?;
    assert_eq!(prepared["status"], "complete");
    let fresh = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared"])
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    assert!(fresh.status.success());
    let fresh: Value = serde_json::from_slice(&fresh.stdout)?;
    assert_eq!(
        fresh["roots"][0]["relationships"],
        prepared["relationships"]
    );
    fs::write(root.join("another.ts"), "export const total = 5;\n")?;
    let small = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared", "--max-result-bytes", "320"])
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    assert!(small.status.success());
    assert!(small.stdout.trim_ascii_end().len() <= 320);
    let small: Value = serde_json::from_slice(&small.stdout)?;
    assert_eq!(small["roots"], json!([]));
    assert_eq!(small["omitted_at_least"], 1);
    let listed = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared", "--max-result-bytes", "512"])
        .current_dir(&tmp)
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    assert!(
        listed.status.success(),
        "{}",
        String::from_utf8_lossy(&listed.stderr)
    );
    assert!(listed.stdout.trim_ascii_end().len() <= 512);
    let listed: Value = serde_json::from_slice(&listed.stdout)?;
    assert_eq!(listed["status"], "complete");
    assert_eq!(listed["roots"][0]["selectable"], true);
    assert_eq!(
        listed["roots"][0]["root"],
        root.canonicalize()?.to_str().unwrap()
    );

    let alias = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared-local-checkouts"])
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    assert!(alias.status.success());
    assert_eq!(
        serde_json::from_slice::<Value>(&alias.stdout)?["roots"]
            .as_array()
            .unwrap()
            .len(),
        1
    );

    fs::remove_dir_all(&root)?;
    let missing = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared", "--root"])
        .arg(&root)
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    assert!(
        missing.status.success(),
        "{}",
        String::from_utf8_lossy(&missing.stderr)
    );
    let missing: Value = serde_json::from_slice(&missing.stdout)?;
    assert_eq!(missing["roots"][0]["status"], "unavailable");
    assert!(missing["roots"][0]["relationships"].is_null());

    fs::create_dir(&root)?;
    fs::write(root.join("replacement.ts"), "export const novel = 1;\n")?;
    let unavailable = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared"])
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    let unavailable: Value = serde_json::from_slice(&unavailable.stdout)?;
    assert_eq!(unavailable["roots"][0]["status"], "unavailable");
    assert_eq!(unavailable["roots"][0]["selectable"], false);

    let disabled = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared"])
        .env("ASTROGRAPH_NO_CACHE", "1")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    let disabled: Value = serde_json::from_slice(&disabled.stdout)?;
    assert_eq!(disabled["status"], "unavailable");
    assert_eq!(disabled["reason"], "cache disabled");

    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn relationship_receipts_are_isolated_and_fail_closed() -> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!("astrograph-receipts-{}", std::process::id()));
    let left = tmp.join("left");
    let right = tmp.join("right");
    let cache = tmp.join("cache");
    fs::create_dir_all(&left)?;
    fs::create_dir_all(&right)?;
    fs::create_dir(&cache)?;
    fs::write(left.join("a.ts"), "export const a = 1;\n")?;
    fs::write(right.join("b.ts"), "export const b = 2;\n")?;
    let first = prepare(&left, &cache)?;
    let second = prepare(&right, &cache)?;
    let list = || -> Result<Value, Box<dyn std::error::Error>> {
        let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .arg("list-prepared")
            .env("ASTROGRAPH_NO_CACHE", "0")
            .env("ASTROGRAPH_CACHE_DIR", &cache)
            .output()?;
        assert!(output.status.success());
        Ok(serde_json::from_slice(&output.stdout)?)
    };
    let listed = list()?;
    assert_eq!(listed["roots"][0]["relationships"], first["relationships"]);
    assert_eq!(listed["roots"][1]["relationships"], second["relationships"]);
    let db = rusqlite::Connection::open(cache.join("inventory-v1.sqlite3"))?;
    for damaged in [
        json!({"status":"complete","reused":-1,"written":0,"unprepared":0,"deferred":false,"evicted":false}).to_string(),
        json!({"status":"complete","reused":0,"written":0,"unprepared":1,"deferred":false,"evicted":false}).to_string(),
        json!({"status":"partial","reused":4000,"written":1000,"unprepared":0,"deferred":false,"evicted":false}).to_string(),
        "x".repeat(4096),
        json!(["complete",0,0,0,false,false]).to_string(),
        r#"{"status":"unavailable","status":"complete","reused":0,"written":0,"unprepared":0,"deferred":false,"evicted":false}"#.to_owned(),
    ] {
        db.execute(
            "UPDATE relationship_receipts SET receipt = ? WHERE root = ?",
            rusqlite::params![damaged, left.canonicalize()?.to_str().unwrap()],
        )?;
        let listed = list()?;
        assert!(listed["roots"][0]["relationships"].is_null());
        assert_eq!(listed["roots"][1]["relationships"], second["relationships"]);
    }
    prepare(&left, &cache)?;
    fs::rename(&left, tmp.join("old-left"))?;
    fs::create_dir(&left)?;
    let replaced = list()?;
    assert_eq!(replaced["roots"][0]["selectable"], false);
    assert!(replaced["roots"][0]["relationships"].is_null());
    assert_eq!(reset(&right, &cache, true)?["status"], "reset");
    assert!(list()?["roots"][1]["relationships"].is_null());
    drop(db);
    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn explicit_preparation_warms_a_fresh_declaration_lookup() -> Result<(), Box<dyn std::error::Error>>
{
    let tmp = std::env::temp_dir().join(format!("astrograph-prepare-test-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    fs::write(
        root.join("handler.ts"),
        "export function plan_invoice() { return 'typescript'; }\n",
    )?;
    fs::write(
        root.join("invoice.py"),
        "def plan_invoice():\n    return 'python'\n",
    )?;

    let result = prepare(&root, &cache)?;
    assert_eq!(result["status"], "complete");
    assert_eq!(result["source_coverage"], "complete");
    assert_eq!(result["reused"], 0);
    assert_eq!(result["written"], 2);
    assert_eq!(result["unprepared"], 0);
    let (_, stats) = search(&root, Some(&cache), "plan_invoice", "declarations")?;
    assert!(stats.contains("parsed=0 reused=2"), "{stats}");

    let cli = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["search", "plan_invoice", "--mode", "declarations", "--root"])
        .arg(&root)
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .env("ASTROGRAPH_INDEX_STATS", "1")
        .output()?;
    assert!(cli.status.success());
    assert!(String::from_utf8_lossy(&cli.stderr).contains("parsed=0 reused=2"));

    fs::write(root.join("incomplete.py"), "def plan_invoice(\n")?;
    let (_, stats) = search(&root, Some(&cache), "plan_invoice", "declarations")?;
    assert!(stats.contains("parsed=1 reused=2"), "{stats}");
    let result = prepare(&root, &cache)?;
    assert_eq!(result["status"], "partial");
    assert_eq!(result["reused"], 2);
    assert_eq!(result["written"], 0);
    assert_eq!(result["unprepared"], 1);
    let listed = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["list-prepared"])
        .env("ASTROGRAPH_NO_CACHE", "0")
        .env("ASTROGRAPH_CACHE_DIR", &cache)
        .output()?;
    let listed: Value = serde_json::from_slice(&listed.stdout)?;
    assert_eq!(listed["roots"][0]["status"], "partial");

    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn fresh_server_reuses_current_declarations() -> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!("astrograph-cache-test-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root).unwrap();
    fs::create_dir(&cache).unwrap();
    fs::write(
        root.join("app.ts"),
        "function one() {}\nfunction two() {}\n",
    )
    .unwrap();
    fs::write(root.join("bad.ts"), "function (").unwrap();
    let baseline = search(&root, None, "two", "declarations")?.0;
    assert!(
        baseline["result"]["content"][0]["text"]
            .as_str()
            .unwrap()
            .contains("function two")
    );
    assert_eq!(
        baseline["result"]["structuredContent"]["source_coverage"],
        "partial"
    );
    assert!(
        search(&root, Some(&cache), "one", "declarations")?
            .1
            .contains("parsed=2 reused=0")
    );
    let (warm, stats) = search(&root, Some(&cache), "two", "declarations")?;
    assert_eq!(warm, baseline);
    assert!(stats.contains("parsed=0 reused=2"), "{stats}");
    let unavailable = root.join("app.ts");
    assert_eq!(
        search(&root, Some(&unavailable), "two", "declarations")?.0,
        baseline
    );
    let db = rusqlite::Connection::open(cache.join("declarations-v1.sqlite3")).unwrap();
    db.execute("UPDATE declarations SET payload=x'ff'", [])
        .unwrap();
    let (repaired, stats) = search(&root, Some(&cache), "two", "declarations")?;
    assert_eq!(repaired, baseline);
    assert!(stats.contains("parsed=2 reused=0"));
    db.execute_batch("DROP TABLE declarations; CREATE TABLE declarations(old_format BLOB);")
        .unwrap();
    let (fallback, stats) = search(&root, Some(&cache), "two", "declarations")?;
    assert_eq!(fallback, baseline);
    assert!(stats.contains("parsed=2 reused=0"));
    drop(db);
    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn fresh_server_reuses_python_declarations_for_exact_and_ranked_searches()
-> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!(
        "astrograph-python-cache-test-{}",
        std::process::id()
    ));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    fs::write(
        root.join("invoice.py"),
        "class Exporter:\n    def build_invoice(self):\n        return \"python\"\n",
    )?;

    for (query, mode) in [
        ("build_invoice", "declarations"),
        ("build invoice", "symbols"),
    ] {
        let query_cache = cache.join(query.replace(' ', "-"));
        fs::create_dir(&query_cache)?;
        let (baseline, _) = search(&root, None, query, mode)?;
        let (cold, cold_stats) = search(&root, Some(&query_cache), query, mode)?;
        assert!(
            cold_stats.contains("parsed=1 reused=0"),
            "{query}: {cold_stats}"
        );
        assert_eq!(cold, baseline);
        let (warm, warm_stats) = search(&root, Some(&query_cache), query, mode)?;
        assert!(
            warm_stats.contains("parsed=0 reused=1"),
            "{query}: {warm_stats}"
        );
        assert_eq!(warm, baseline);
        assert_eq!(
            warm["result"]["structuredContent"]["source_coverage"],
            "complete"
        );
    }

    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn declaration_cache_respects_module_and_definition_modes() -> Result<(), Box<dyn std::error::Error>>
{
    let tmp = std::env::temp_dir().join(format!("astrograph-module-cache-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    // The identical content is valid in a CommonJS wrapper and invalid in an ES module.
    let source = "function candidate() {}\nreturn;\n";
    for file in ["common.CTS", "module.mts"] {
        fs::write(root.join(file), source)?;
    }
    fs::write(root.join("api.D.TS"), "export const candidate: number;")?;
    fs::write(root.join("app.ts"), "export const candidate: number;")?;
    let baseline = search(&root, None, "candidate", "declarations")?.0;
    let hits = &baseline["result"]["structuredContent"]["hits"];
    let paths = hits
        .as_array()
        .unwrap()
        .iter()
        .map(|h| h["path"].as_str().unwrap())
        .collect::<Vec<_>>();
    assert_eq!(paths, ["api.D.TS", "common.CTS"]);
    // Warm without a name hit, exercising the deferred parser in the index worker.
    search(&root, Some(&cache), "absent", "declarations")?;
    let (warm, stats) = search(&root, Some(&cache), "candidate", "declarations")?;
    assert_eq!(warm, baseline);
    assert!(stats.contains("parsed=0 reused=4"), "{stats}");
    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn lexical_statistics_follow_live_membership_across_restarts()
-> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!("astrograph-lexical-test-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    fs::write(root.join("first.cs"), "class PriceService {}")?;
    fs::write(root.join("price.ts"), "export const amount = 1")?;
    for (phase, expected) in [
        ("cold", "scanned=2 reused=0"),
        ("restart", "scanned=0 reused=2"),
        ("edit", "scanned=1 reused=1"),
        ("delete", "scanned=0 reused=1"),
    ] {
        if phase == "edit" {
            fs::write(root.join("first.cs"), "class MoneyService {}")?;
        }
        if phase == "delete" {
            fs::remove_file(root.join("price.ts"))?;
        }
        let baseline = search(&root, None, "price", "lexical")?.0;
        let (actual, stats) = search(&root, Some(&cache), "price", "lexical")?;
        assert_eq!(actual, baseline);
        assert!(stats.contains(expected), "{phase}: {stats}");
    }
    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[cfg(unix)]
#[test]
fn undelivered_response_does_not_create_index() -> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!("astrograph-failed-flush-{}", std::process::id()));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    fs::create_dir_all(&root)?;
    fs::create_dir(&cache)?;
    fs::write(root.join("price.ts"), "class Price {}")?;
    for mode in ["lexical", "declarations", "selections"] {
        let mut server = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .args(["serve", "--root"])
            .arg(&root)
            .env("ASTROGRAPH_CACHE_DIR", &cache)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()?;
        let mut input = server.stdin.take().ok_or("missing stdin")?;
        let mut output = BufReader::new(server.stdout.take().ok_or("missing stdout")?);
        mcp_client::initialize(&mut input, &mut output)?;
        drop(output);
        writeln!(
            input,
            "{}",
            json!({
                "jsonrpc":"2.0","id":1,"method":"tools/call",
                "params":{"name":"search_code","arguments":{"query":"Price","mode":mode}}
            })
        )?;
        drop(input);
        assert!(!server.wait()?.success());
        assert!(fs::read_dir(&cache)?.next().is_none());
    }
    search(&root, Some(&cache), "Price", "declarations")?;
    assert!(cache.join("declarations-v1.sqlite3").is_file());
    search(&root, Some(&cache), "Price", "lexical")?;
    assert!(cache.join("lexical-v1.sqlite3").is_file());
    fs::remove_dir_all(tmp)?;
    Ok(())
}

#[test]
fn prepared_csharp_records_preserve_exact_and_ranked_owners()
-> Result<(), Box<dyn std::error::Error>> {
    let tmp = std::env::temp_dir().join(format!(
        "astrograph-csharp-projection-cache-{}",
        std::process::id()
    ));
    let root = tmp.join("repo");
    let cache = tmp.join("cache");
    let mut builder = fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder.create(&tmp)?;
    fs::create_dir(&root)?;
    fs::write(
        root.join("labels.cs"),
        "// 梨\r\nclass First { void read() {} void read(int value) {} }\r\nclass Second { void read() {} }\r\n",
    )?;
    let prepared = prepare(&root, &cache)?;
    assert_eq!(prepared["status"], "complete");
    for (query, mode) in [("read", "declarations"), ("rea", "symbols")] {
        let (baseline, _) = search(&root, None, query, mode)?;
        let (warm, stats) = search(&root, Some(&cache), query, mode)?;
        assert!(stats.contains("parsed=0 reused=1"), "{stats}");
        assert_eq!(warm, baseline);
        let result = &warm["result"]["structuredContent"];
        assert_eq!(result["source_coverage"], "complete");
        let owners = result["hits"]
            .as_array()
            .ok_or("missing hits")?
            .iter()
            .map(|hit| hit["parent"].as_str().ok_or("missing owner"))
            .collect::<Result<Vec<_>, _>>()?;
        assert_eq!(owners, ["First", "First", "Second"]);
    }
    fs::remove_dir_all(tmp)?;
    Ok(())
}
