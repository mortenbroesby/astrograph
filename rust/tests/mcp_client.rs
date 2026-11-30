use std::io::{BufRead, Result, Write};

pub fn initialize(input: &mut impl Write, output: &mut impl BufRead) -> Result<()> {
    let request = serde_json::json!({
        "jsonrpc": "2.0", "id": "init", "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "astrograph-check", "version": "1"}}
    });
    writeln!(input, "{request}")?;
    input.flush()?;
    let mut line = String::new();
    output.read_line(&mut line)?;
    let reply: serde_json::Value = serde_json::from_str(&line)?;
    assert_eq!(reply["id"], "init");
    assert_eq!(reply["result"]["protocolVersion"], "2025-06-18");
    writeln!(
        input,
        r#"{{"jsonrpc":"2.0","method":"notifications/initialized"}}"#
    )?;
    input.flush()
}
