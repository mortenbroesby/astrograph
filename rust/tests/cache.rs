use serde_json::{Value, json};
use std::fs;
use std::io::Write;
use std::path::Path;
use std::process::{Command, Stdio};

fn search(root: &Path, cache: Option<&Path>, name: &str) -> (Value, String) {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_astrograph"));
    cmd.env_remove("ASTROGRAPH_CACHE_DIR");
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
        .spawn()
        .unwrap();
    writeln!(child.stdin.take().unwrap(), "{}", json!({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_code","arguments":{"mode":"declarations","query":name}}})).unwrap();
    let out = child.wait_with_output().unwrap();
    assert!(out.status.success());
    (
        serde_json::from_slice(&out.stdout).unwrap(),
        String::from_utf8(out.stderr).unwrap(),
    )
}

#[test]
fn fresh_server_reuses_current_declarations() {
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
    let baseline = search(&root, None, "two").0;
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
        search(&root, Some(&cache), "one")
            .1
            .contains("parsed=2 reused=0")
    );
    let (warm, stats) = search(&root, Some(&cache), "two");
    assert_eq!(warm, baseline);
    assert!(stats.contains("parsed=0 reused=2"), "{stats}");
    let unavailable = root.join("app.ts");
    assert_eq!(search(&root, Some(&unavailable), "two").0, baseline);
    let db = rusqlite::Connection::open(cache.join("declarations-v1.sqlite3")).unwrap();
    db.execute("UPDATE declarations SET payload=x'ff'", [])
        .unwrap();
    let (repaired, stats) = search(&root, Some(&cache), "two");
    assert_eq!(repaired, baseline);
    assert!(stats.contains("parsed=2 reused=0"));
    db.execute_batch("DROP TABLE declarations; CREATE TABLE declarations(old_format BLOB);")
        .unwrap();
    let (fallback, stats) = search(&root, Some(&cache), "two");
    assert_eq!(fallback, baseline);
    assert!(stats.contains("parsed=2 reused=0"));
    drop(db);
    fs::remove_dir_all(tmp).unwrap();
}
