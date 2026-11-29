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
    let init = request("initialize", json!({"protocolVersion":"2025-06-18"}))?;
    assert_eq!(init["result"]["protocolVersion"], "2025-06-18");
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
    use std::io::Write;
    use std::process::Stdio;
    let mut child = Command::new(env!("CARGO_BIN_EXE_astrograph"))
        .args(["serve", "--root"])
        .arg(root)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    writeln!(
        child.stdin.take().ok_or("stdin")?,
        "{}",
        json!({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"follow_import","arguments":{"path":path,"name":name,"max_result_bytes":4096}}})
    )?;
    let output = child.wait_with_output()?;
    assert!(output.status.success());
    let response: Value = serde_json::from_slice(&output.stdout)?;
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
