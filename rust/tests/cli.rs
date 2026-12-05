mod mcp_client;

use std::process::Command;

#[test]
fn prints_package_version() {
    let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .arg("--version")
        .output()
        .unwrap();

    assert!(output.status.success());
    assert_eq!(
        output.stdout,
        concat!("astrograph ", env!("CARGO_PKG_VERSION"), "\n").as_bytes()
    );
    assert!(output.stderr.is_empty());
}

#[test]
fn rejects_missing_unknown_and_extra_arguments() {
    for args in [vec![], vec!["lookup"], vec!["--version", "extra"]] {
        let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .args(args)
            .output()
            .unwrap();

        assert_eq!(output.status.code(), Some(2));
        assert!(output.stdout.is_empty());
        assert_eq!(
            output.stderr,
            b"Usage: astrograph --version | astrograph serve --root ABS\n"
        );
    }
}

#[cfg(unix)]
#[test]
fn distinguishes_input_failure_from_clean_eof() -> std::io::Result<()> {
    use std::{fs::File, process::Stdio};
    let root = std::env::current_dir()?;
    let run = |input: Stdio| {
        Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .args(["serve", "--root"])
            .arg(&root)
            .stdin(input)
            .output()
    };
    let eof = run(Stdio::null())?;
    assert!(eof.status.success());
    assert!(eof.stdout.is_empty() && eof.stderr.is_empty());

    let error = run(File::open(&root)?.into())?;
    assert_eq!(error.status.code(), Some(2));
    assert!(error.stdout.is_empty());
    assert!(!error.stderr.is_empty());
    Ok(())
}

#[test]
fn searches_live_files_through_stdio() -> Result<(), Box<dyn std::error::Error>> {
    use serde_json::{Value, json};
    use std::fs;
    use std::io::{BufRead, BufReader, Write};
    use std::process::Stdio;
    let root = std::env::temp_dir().join(format!("astrograph-cli-{}", std::process::id()));
    fs::create_dir(&root)?;
    fs::create_dir(root.join(".git"))?;
    fs::write(root.join(".gitignore"), "ignored.ts\n")?;
    for name in ["a.tsx", "b.cs", ".hidden.ts", "ignored.ts", "notes.txt"] {
        fs::write(root.join(name), "const priceCalculator = \"🍐\";\r\n")?;
    }
    #[cfg(unix)]
    std::os::unix::fs::symlink(root.join("b.cs"), root.join("alias.ts"))?;
    fs::write(root.join("large.js"), "priceCalculator\n".repeat(40_000))?;
    let mut child = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["serve", "--root"])
        .arg(&root)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let mut input = child.stdin.take().ok_or("missing stdin")?;
    let mut output = BufReader::new(child.stdout.take().ok_or("missing stdout")?);
    mcp_client::initialize(&mut input, &mut output)?;
    let mut request = |method: &str, params: Value| -> Result<Value, Box<dyn std::error::Error>> {
        writeln!(
            input,
            "{}",
            json!({"jsonrpc":"2.0","id":1,"method":method,"params":params})
        )?;
        let mut line = String::new();
        output.read_line(&mut line)?;
        Ok(serde_json::from_str(&line)?)
    };
    assert_eq!(
        request("tools/list", json!({}))?["result"]["tools"][0]["name"],
        "search_code"
    );
    let tools = request("tools/list", json!({}))?;
    assert_eq!(
        tools["result"]["tools"][0]["annotations"],
        json!({
            "readOnlyHint": true, "destructiveHint": false, "openWorldHint": false, "idempotentHint": false
        })
    );
    let malformed = request("tools/call", json!({"name":"search_code","arguments":[]}))?;
    assert_eq!(malformed["error"]["code"], -32602);
    let unknown = request("unknown/method", json!({}))?;
    assert_eq!(unknown["error"]["code"], -32601);

    let invalid_format = request(
        "tools/call",
        json!({"name":"search_code","arguments":{"query":"price calculator","format":"invalid"}}),
    )?;
    assert_eq!(invalid_format["error"]["code"], -32602);
    let params = json!({"name":"search_code","arguments":{"query":"price calculator"}});
    let response = request("tools/call", params.clone())?;
    assert_ne!(response["result"]["isError"], true, "{response}");
    let hits: Vec<Value> = serde_json::from_str(
        response["result"]["content"][0]["text"]
            .as_str()
            .ok_or("missing hits")?,
    )?;
    assert_eq!(hits.len(), 2);
    assert_eq!(
        hits[0],
        json!({"path":"a.tsx","start_line":1,"end_line":1,"start_byte":0,"end_byte":33,"excerpt":"const priceCalculator = \"🍐\";\r\n"})
    );
    fs::write(root.join("a.tsx"), "changed\n")?;
    let next = request("tools/call", params)?;
    let hits: Vec<Value> = serde_json::from_str(
        next["result"]["content"][0]["text"]
            .as_str()
            .ok_or("missing hits")?,
    )?;
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0]["path"], "b.cs");
    let invalid = request(
        "tools/call",
        json!({"name":"search_code","arguments":{"query":"abc","limit":0}}),
    )?;
    assert_eq!(invalid["error"]["code"], -32602);
    drop(input);
    assert!(child.wait()?.success());
    fs::remove_dir_all(root)?;
    Ok(())
}

fn follow_import(
    root: &std::path::Path,
    path: &str,
    name: &str,
) -> Result<serde_json::Value, Box<dyn std::error::Error>> {
    use serde_json::{Value, json};
    use std::io::{BufRead, BufReader, Write};
    use std::process::Stdio;
    let mut child = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["serve", "--root"])
        .arg(root)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let mut input = child.stdin.take().ok_or("stdin")?;
    let mut output = BufReader::new(child.stdout.take().ok_or("stdout")?);
    mcp_client::initialize(&mut input, &mut output)?;
    writeln!(
        input,
        "{}",
        json!({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"follow_import","arguments":{"path":path,"name":name,"max_result_bytes":4096}}})
    )?;
    let mut line = String::new();
    output.read_line(&mut line)?;
    drop(input);
    assert!(child.wait()?.success());
    let response: Value = serde_json::from_str(&line)?;
    let result: Value = serde_json::from_str(
        response["result"]["content"][0]["text"]
            .as_str()
            .ok_or("missing result")?,
    )?;
    Ok(result)
}

#[test]
fn follows_named_import_through_stdio() -> Result<(), Box<dyn std::error::Error>> {
    let root = std::env::temp_dir().join(format!("astrograph-import-{}", std::process::id()));
    std::fs::create_dir_all(&root)?;
    std::fs::create_dir(root.join(".git"))?;
    std::fs::write(
        root.join("view.tsx"),
        "// café\r\nconst s = './right';\r\nimport { target as local } from './right';\r\n",
    )?;
    std::fs::write(
        root.join("right.ts"),
        "// 🍐\r\nexport function target() { return 1; }\r\n",
    )?;
    std::fs::write(
        root.join("wrong.ts"),
        "export function target() { return 0; }\n",
    )?;
    let result = follow_import(&root, "view.tsx", "local")?;
    assert_eq!(result["status"], "resolved");
    assert_eq!(result["kind"], "import");
    for endpoint in [&result["import"], &result["destination"]] {
        let bytes = std::fs::read(root.join(endpoint["path"].as_str().ok_or("path")?))?;
        let start = endpoint["start_byte"].as_u64().ok_or("start")? as usize;
        let end = endpoint["end_byte"].as_u64().ok_or("end")? as usize;
        assert_eq!(
            &bytes[start..end],
            endpoint["excerpt"].as_str().ok_or("excerpt")?.as_bytes()
        );
    }
    assert_eq!(result["destination"]["path"], "right.ts");
    std::fs::remove_dir_all(root)?;
    Ok(())
}

#[test]
fn ignored_module_prevents_confirmation_of_its_same_name_sibling()
-> Result<(), Box<dyn std::error::Error>> {
    let root = std::env::temp_dir().join(format!("astrograph-shadow-{}", std::process::id()));
    std::fs::create_dir_all(root.join(".git"))?;
    std::fs::write(root.join(".gitignore"), "game.ts\n")?;
    std::fs::write(root.join("ui.ts"), "import { target } from './game';")?;
    for module in ["game.ts", "game.tsx"] {
        std::fs::write(root.join(module), "export function target() {}")?;
    }
    let result = follow_import(&root, "ui.ts", "target")?;
    assert_eq!(result["status"], "unresolved");
    assert!(result.get("destination").is_none());
    std::fs::remove_dir_all(root)?;
    Ok(())
}

#[test]
fn declines_ambiguous_paths_and_configured_suffixes() -> Result<(), Box<dyn std::error::Error>> {
    let root = std::env::temp_dir().join(format!("astrograph-resolution-{}", std::process::id()));
    std::fs::create_dir_all(root.join(".git"))?;
    std::fs::create_dir_all(root.join("game"))?;
    std::fs::write(root.join("game.ts"), "export function target() {}")?;
    std::fs::write(root.join("game/index.ts"), "export function target() {}")?;
    std::fs::write(root.join("game.native.ts"), "export function target() {}")?;
    for specifier in ["./game/", "./game/.", "./game/..", "./other/../game"] {
        std::fs::write(
            root.join("ui.ts"),
            format!("import {{ target }} from '{specifier}';"),
        )?;
        let result = follow_import(&root, "ui.ts", "target")?;
        assert_eq!(result["status"], "unresolved", "{specifier}: {result}");
        assert_eq!(result["import"]["path"], "ui.ts");
    }
    std::fs::write(root.join("ui.ts"), "import { target } from './game';")?;
    assert_eq!(
        follow_import(&root, "ui.ts", "target")?["status"],
        "resolved"
    );
    for suffixes in [r#"[".native", ""]"#, r#"[".native"]"#] {
        std::fs::write(
            root.join("tsconfig.json"),
            format!(r#"{{"compilerOptions":{{"moduleSuffixes":{suffixes}}}}}"#),
        )?;
        let direct = follow_import(&root, "ui.ts", "target")?;
        assert_eq!(direct["status"], "unresolved", "{suffixes}: {direct}");
        assert_eq!(direct["import"]["path"], "ui.ts");
        std::fs::write(
            root.join("base.json"),
            format!(r#"{{"compilerOptions":{{"moduleSuffixes":{suffixes}}}}}"#),
        )?;
        std::fs::write(root.join("tsconfig.json"), r#"{"extends":"./base.json"}"#)?;
        let result = follow_import(&root, "ui.ts", "target")?;
        assert_eq!(result["status"], "unresolved", "{suffixes}: {result}");
        assert_eq!(result["import"]["path"], "ui.ts");
    }
    std::fs::write(
        root.join("base.json"),
        r#"{"compilerOptions":{"moduleResolution":"Bundler"}}"#,
    )?;
    assert_eq!(
        follow_import(&root, "ui.ts", "target")?["status"],
        "resolved"
    );
    for base in [
        r#"{"compilerOptions":{"rootDirs":["."]}}"#,
        r#"{"extends":"./base.json"}"#,
        "{// JSONC\n}",
        r#"{"extends":"package/config"}"#,
    ] {
        std::fs::write(root.join("base.json"), base)?;
        assert_eq!(
            follow_import(&root, "ui.ts", "target")?["status"],
            "unresolved",
            "{base}"
        );
    }
    std::fs::remove_dir_all(root)?;
    Ok(())
}

#[test]
fn direct_commands_return_live_bounded_evidence() -> Result<(), Box<dyn std::error::Error>> {
    use serde_json::Value;
    use std::fs;
    let root = std::env::temp_dir().join(format!("astrograph-direct-{}", std::process::id()));
    fs::create_dir_all(root.join(".git"))?;
    let source = "// café\r\nimport { calculate as total } from './math';\r\ntotal();\r\n";
    fs::write(root.join("view.ts"), source)?;
    fs::write(
        root.join("math.ts"),
        "// 🍐\r\nexport function calculate() { return 1; }\r\n",
    )?;
    let run = |args: &[&str]| -> Result<Value, Box<dyn std::error::Error>> {
        let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .current_dir(&root)
            .args(args)
            .output()?;
        assert!(
            output.status.success(),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
        assert!(output.stderr.is_empty());
        Ok(serde_json::from_slice(&output.stdout)?)
    };
    let search = run(&["search", "total", "--limit", "1"])?;
    assert_eq!(search["source_coverage"], "complete");
    assert_eq!(search["hits"].as_array().unwrap().len(), 1);
    assert_eq!(
        run(&["search", "--limit", "2", "total", "--limit", "1"])?,
        search
    );
    let occurrences = run(&["occurrences", "view.ts", "total"])?["hits"].clone();
    for hit in occurrences.as_array().unwrap() {
        let start = hit["start_byte"].as_u64().unwrap() as usize;
        let end = hit["end_byte"].as_u64().unwrap() as usize;
        assert_eq!(
            &source.as_bytes()[start..end],
            hit["excerpt"].as_str().unwrap().as_bytes()
        );
    }
    assert!(!occurrences.as_array().unwrap().is_empty());
    let follow = run(&["follow-import", "view.ts", "total"])?;
    assert_eq!(follow["status"], "resolved");
    for endpoint in [&follow["import"], &follow["destination"]] {
        let bytes = fs::read(root.join(endpoint["path"].as_str().unwrap()))?;
        assert_eq!(
            &bytes[endpoint["start_byte"].as_u64().unwrap() as usize
                ..endpoint["end_byte"].as_u64().unwrap() as usize],
            endpoint["excerpt"].as_str().unwrap().as_bytes()
        );
    }
    assert_eq!(
        run(&["follow-import", "view.ts", "missing"])?["status"],
        "unresolved"
    );
    assert!(
        run(&["search", "never_present_symbol"])?["hits"]
            .as_array()
            .unwrap()
            .is_empty()
    );
    let bounded = run(&["search", "total", "--max-result-bytes", "320"])?;
    assert!(bounded.to_string().len() <= 320);
    fs::write(root.join("view.ts"), "const changed_symbol = 42;\n")?;
    assert!(
        run(&["search", "total"])?["hits"]
            .as_array()
            .unwrap()
            .is_empty()
    );
    assert!(
        !run(&["search", "changed_symbol"])?["hits"]
            .as_array()
            .unwrap()
            .is_empty()
    );
    let literal = run(&["occurrences", "view.ts", "--", "--help"])?;
    assert_eq!(literal["hits"], serde_json::json!([]));
    let elsewhere = root.join("elsewhere");
    fs::create_dir(&elsewhere)?;
    let explicit = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .current_dir(elsewhere)
        .args(["search", "changed_symbol", "--root"])
        .arg(&root)
        .output()?;
    assert!(explicit.status.success());
    let explicit_result: Value = serde_json::from_slice(&explicit.stdout)?;
    assert_eq!(explicit_result["hits"][0]["path"], "view.ts");
    for args in [
        vec!["search", ""],
        vec!["occurrences", "../outside", "x"],
        vec!["search", "x", "--limit", "0"],
        vec!["search", "x", "--limit"],
        vec!["search", "-", "--limit", "1"],
        vec!["search", "-hh"],
        vec!["search", "x", "--limit=1"],
        vec!["search", "x", "--max-result-bytes", "4294967296"],
        vec!["follow-import", "view.ts"],
        vec!["search", "x", "--max-result-bytes", "319"],
    ] {
        let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .current_dir(&root)
            .args(args)
            .output()?;
        assert!(!output.status.success(), "{output:?}");
        assert!(output.stdout.is_empty());
        assert!(!output.stderr.is_empty());
    }
    #[cfg(target_os = "linux")]
    {
        use std::{ffi::OsStr, os::unix::ffi::OsStrExt};

        let checkout = root.join(OsStr::from_bytes(b"checkout-\xff"));
        fs::create_dir(&checkout)?;
        fs::write(checkout.join("known.rs"), "fn unique_needle() {}\n")?;
        let output = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .current_dir(&root)
            .args(["search", "unique_needle", "--root"])
            .arg(&checkout)
            .output()?;
        assert!(output.status.success(), "{output:?}");
        let result: Value = serde_json::from_slice(&output.stdout)?;
        assert_eq!(result["hits"][0]["path"], "known.rs");
    }
    fs::remove_dir_all(root)?;
    Ok(())
}

// The existing hosted cargo test path also runs this compatibility check.
#[test]
fn hosted_cli_matches_frozen_predecessor_argv() -> Result<(), Box<dyn std::error::Error>> {
    if !std::env::var("GITHUB_ACTIONS").is_ok_and(|enabled| enabled == "true") {
        return Ok(());
    }
    let output = Command::new("python3")
        .args([
            "-B",
            "rust/tests/native_cli.py",
            env!("CARGO_BIN_EXE_astrograph"),
        ])
        .current_dir(env!("CARGO_MANIFEST_DIR"))
        .output()?;
    assert!(output.status.success(), "{output:?}");
    std::io::Write::write_all(&mut std::io::stdout().lock(), &output.stdout)?;
    Ok(())
}
