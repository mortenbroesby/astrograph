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
