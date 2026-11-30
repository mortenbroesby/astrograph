#[path = "../rust/tests/mcp_client.rs"]
mod mcp_client;

use criterion::{Criterion, criterion_group, criterion_main};
use serde_json::{Value, json};
use std::io::{BufRead, BufReader, Write};
use std::path::Path;
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::time::{Duration, Instant};

const QUERY: &[u8] = b"{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"search_code\",\"arguments\":{\"query\":\"price\",\"limit\":1}}}\n";
const SOURCE: &str = include_str!("corpora/tiny/price.ts");

struct Server {
    child: Child,
    input: ChildStdin,
    output: BufReader<ChildStdout>,
}

impl Server {
    fn start(root: &Path) -> Self {
        let mut child = Command::new(env!("CARGO_BIN_EXE_astrograph"))
            .arg("serve")
            .arg("--root")
            .arg(root)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .expect("start benchmark binary");
        let mut server = Self {
            input: child.stdin.take().expect("piped stdin"),
            output: BufReader::new(child.stdout.take().expect("piped stdout")),
            child,
        };
        mcp_client::initialize(&mut server.input, &mut server.output).expect("initialize server");
        server
    }

    fn query(&mut self) -> String {
        self.input.write_all(QUERY).expect("send search request");
        self.input.flush().expect("flush request");
        let mut response = String::new();
        self.output
            .read_line(&mut response)
            .expect("read search response");
        response
    }

    fn stop(mut self) {
        drop(self.input);
        assert!(self.child.wait().expect("wait for server").success());
    }
}

fn check_answer(response: &str) {
    let reply: Value = serde_json::from_str(response).expect("JSON-RPC reply");
    assert_eq!(reply["id"], 1);
    let result = &reply["result"];
    assert_eq!(result["structuredContent"]["source_coverage"], "complete");
    let rows: Value =
        serde_json::from_str(result["content"][0]["text"].as_str().expect("hit array"))
            .expect("serialized hits");
    assert_eq!(
        rows,
        json!([{"path":"price.ts","start_byte":0,"end_byte":SOURCE.len(),
        "start_line":1,"end_line":SOURCE.lines().count(),"excerpt":SOURCE}])
    );
}

fn retrieval(c: &mut Criterion) {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("benchmarks/corpora/tiny");
    let mut server = Server::start(&root);
    let expected = server.query();
    check_answer(&expected);
    c.bench_function("tiny/live-server-search", |b| {
        b.iter_custom(|count| {
            let mut elapsed = Duration::ZERO;
            for _ in 0..count {
                let start = Instant::now();
                let response = server.query();
                elapsed += start.elapsed();
                assert_eq!(response, expected);
            }
            elapsed
        })
    });
    server.stop();
    c.bench_function("tiny/process-start-and-search", |b| {
        b.iter_custom(|count| {
            let mut elapsed = Duration::ZERO;
            for _ in 0..count {
                let start = Instant::now();
                let mut server = Server::start(&root);
                let response = server.query();
                elapsed += start.elapsed();
                server.stop();
                assert_eq!(response, expected);
            }
            elapsed
        })
    });
}

criterion_group!(benches, retrieval);
criterion_main!(benches);
