#[path = "../../../src/declarations.rs"]
mod declarations;
#[path = "../../../src/index.rs"]
mod index;
#[path = "../../../src/local_import.rs"]
mod local_import;
#[path = "../../../src/response.rs"]
mod response;
#[path = "../../../src/search.rs"]
mod search;
#[path = "../../../src/selection.rs"]
mod selection;
#[path = "../../../src/walker.rs"]
mod walker;

use rmcp::{
    ErrorData, RoleServer, ServerHandler, ServiceExt, handler::server::common::schema_for_type,
    model::*, service::RequestContext,
};
use schemars::JsonSchema;
use serde::{Deserialize, de::DeserializeOwned};
use serde_json::{Value, json};
use std::{
    path::{Path, PathBuf},
    sync::{Arc, Mutex},
};

#[derive(Default, Deserialize, serde::Serialize, JsonSchema)]
#[serde(rename_all = "lowercase")]
enum Mode {
    #[default]
    Lexical,
    Declarations,
    Selections,
    Occurrences,
}
#[derive(Default, Deserialize, serde::Serialize, JsonSchema)]
#[serde(rename_all = "lowercase")]
enum Format {
    #[default]
    Json,
    Compact,
    Auto,
}

#[derive(Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
struct Search {
    #[schemars(length(min = 1, max = 512))]
    query: String,
    #[schemars(length(min = 1, max = 512))]
    path: Option<String>,
    #[schemars(length(min = 1, max = 512))]
    include: Option<String>,
    #[serde(default)]
    mode: Mode,
    #[serde(default)]
    format: Format,
    #[serde(default = "default_limit")]
    #[schemars(range(min = 1, max = 10))]
    limit: u32,
    #[schemars(range(min = 320, max = 4294967295u32))]
    max_result_bytes: Option<u32>,
}
fn default_limit() -> u32 {
    5
}
#[derive(Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
struct Import {
    #[schemars(length(min = 1, max = 512))]
    path: String,
    #[schemars(length(min = 1, max = 512))]
    name: String,
    #[schemars(range(min = 320, max = 4294967295u32))]
    max_result_bytes: Option<u32>,
}
#[derive(Deserialize, JsonSchema)]
#[serde(deny_unknown_fields)]
struct Read {
    handle: String,
}
fn invalid(message: impl Into<String>) -> ErrorData {
    ErrorData::invalid_params(message.into(), None)
}
fn bounded(text: &str) -> bool {
    !text.is_empty() && text.chars().count() <= 512
}
fn check_budget(b: Option<u32>) -> Result<(), ErrorData> {
    if b.is_some_and(|n| n < response::MIN_RESULT_BYTES) {
        return Err(invalid("invalid max_result_bytes"));
    }
    Ok(())
}
#[derive(Default)]
struct Session {
    store: selection::Store,
    warmup: search::Warmup,
}
impl Session {
    fn search(&mut self, root: &Path, a: Search) -> Result<Value, ErrorData> {
        if !bounded(&a.query) || a.query.trim().is_empty() {
            return Err(invalid("Expected a nonempty query up to 512 characters"));
        }
        if !(1..=10).contains(&a.limit) {
            return Err(invalid("limit must be an integer from 1 to 10"));
        }
        check_budget(a.max_result_bytes)?;
        if a.path.is_some() && !matches!(a.mode, Mode::Occurrences) {
            return Err(invalid("path is only supported in occurrences mode"));
        }
        let include = a
            .include
            .as_deref()
            .map(|s| {
                if !bounded(s) {
                    return Err(invalid("include must be a glob of 1 to 512 characters"));
                }
                globset::GlobBuilder::new(s)
                    .literal_separator(true)
                    .build()
                    .map(|g| g.compile_matcher())
                    .map_err(|_| invalid("invalid include glob"))
            })
            .transpose()?;
        let query = &a.query;
        let limit = a.limit as usize;
        let r = match a.mode {
            Mode::Occurrences => {
                let path = a
                    .path
                    .as_deref()
                    .filter(|p| bounded(p))
                    .ok_or_else(|| invalid("occurrences requires a checkout-relative path"))?;
                if include.is_some() || query.contains(['\r', '\n']) {
                    return Err(invalid(
                        "occurrences requires a single-line literal and no include glob",
                    ));
                }
                search::occurrences(root, query, Path::new(path), limit)
            }
            Mode::Lexical => search::search(root, query, limit, include.as_ref(), &mut self.warmup),
            Mode::Declarations | Mode::Selections => declarations::search(
                root,
                query,
                limit,
                include.as_ref(),
                matches!(a.mode, Mode::Selections),
                &mut self.warmup,
            ),
        };
        let format = match a.format {
            Format::Json => response::Format::Json,
            Format::Compact => response::Format::Compact,
            Format::Auto => response::Format::Auto,
        };
        Ok(match r {
            Ok(h) => response::search_result(h, a.max_result_bytes, &mut self.store, format),
            Err(e) => response::discovery_error(&e, a.max_result_bytes),
        })
    }
    fn read(&self, root: &Path, a: Read) -> Value {
        let value = match self.store.read(root, &a.handle) {
            Ok(selection::Read::Stale) => json!({"status":"stale"}),
            Ok(selection::Read::Current(h)) => {
                json!({"status":"current","path":h.path,"start_line":h.first,"end_line":h.last,"start_byte":h.bytes.start,"end_byte":h.bytes.end,"excerpt":h.text})
            }
            Err(e) => return response::discovery_error(&e, None),
        };
        json!({"content":[{"type":"text","text":value.to_string()}]})
    }
}
fn follow(root: &Path, a: Import) -> Result<Value, ErrorData> {
    if !bounded(&a.path) {
        return Err(invalid("expected import path"));
    }
    if !bounded(&a.name) {
        return Err(invalid("expected local import name"));
    }
    check_budget(a.max_result_bytes)?;
    Ok(
        match local_import::follow(root, Path::new(&a.path), &a.name) {
            Ok(v) => response::import_result(v, a.max_result_bytes),
            Err(e) => response::discovery_error(&e, a.max_result_bytes),
        },
    )
}
struct Adapter {
    root: PathBuf,
    state: Arc<Mutex<Session>>,
}
fn decode<T: DeserializeOwned>(arguments: Option<JsonObject>) -> Result<T, ErrorData> {
    serde_json::from_value(Value::Object(arguments.unwrap_or_default()))
        .map_err(|e| invalid(e.to_string()))
}
fn tool<T: JsonSchema + 'static>(
    name: &'static str,
    description: &'static str,
    idempotent: bool,
) -> Tool {
    Tool::new(name, description, schema_for_type::<T>()).with_annotations(
        ToolAnnotations::new()
            .read_only(true)
            .destructive(false)
            .idempotent(idempotent)
            .open_world(false),
    )
}
impl ServerHandler for Adapter {
    fn supported_protocol_versions(&self) -> std::borrow::Cow<'static, [ProtocolVersion]> {
        std::borrow::Cow::Borrowed(ProtocolVersion::known_up_to(&ProtocolVersion::V_2025_11_25))
    }
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_protocol_version(ProtocolVersion::V_2025_11_25)
            .with_server_info(Implementation::new("astrograph", env!("CARGO_PKG_VERSION")))
    }
    async fn list_tools(
        &self,
        _: Option<PaginatedRequestParams>,
        _: RequestContext<RoleServer>,
    ) -> Result<ListToolsResult, ErrorData> {
        Ok(ListToolsResult::with_all_items(vec![
            tool::<Search>(
                "search_code",
                "Search source code in this checkout by keywords or identifiers. Returns ranked excerpts with relative paths, inclusive line numbers and half-open UTF-8 byte offsets.",
                false,
            ),
            tool::<Import>(
                "follow_import",
                "After finding an import in a TS/TSX file, follow its local name (the alias when present) to a directly exported declaration in a relative module. Returns exact source at both ends or an unresolved reason.",
                false,
            ),
            tool::<Read>(
                "read_selected",
                "Read a declaration selected in this session. Returns current source or stale after an edit.",
                true,
            ),
        ]))
    }
    async fn call_tool(
        &self,
        r: CallToolRequestParams,
        _: RequestContext<RoleServer>,
    ) -> Result<CallToolResponse, ErrorData> {
        let mut state = self
            .state
            .lock()
            .map_err(|_| ErrorData::internal_error("session unavailable", None))?;
        let v = match r.name.as_ref() {
            "search_code" => state.search(&self.root, decode(r.arguments)?)?,
            "follow_import" => follow(&self.root, decode(r.arguments)?)?,
            "read_selected" => state.read(&self.root, decode(r.arguments)?),
            _ => return Err(invalid("Unknown tool")),
        };
        let result: CallToolResult = serde_json::from_value(v)
            .map_err(|e| ErrorData::internal_error(e.to_string(), None))?;
        state.warmup.after_flush(&self.root);
        Ok(CallToolResponse::Complete(result))
    }
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let [cmd, flag, path] = args.as_slice() else {
        return Err("expected serve --root PATH".into());
    };
    let root = Path::new(path);
    if cmd != "serve" || flag != "--root" || !root.is_absolute() || !root.is_dir() {
        return Err("expected serve --root ABSOLUTE_DIRECTORY".into());
    }
    let state = Arc::new(Mutex::new(Session::default()));
    let adapter = Adapter {
        root: root.canonicalize()?,
        state: state.clone(),
    };
    let outcome = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()?
        .block_on(async {
            adapter
                .serve(rmcp::transport::stdio())
                .await?
                .waiting()
                .await?;
            Ok::<(), Box<dyn std::error::Error>>(())
        });
    let mut session = state.lock().map_err(|_| "session unavailable")?;
    std::mem::take(&mut session.warmup).finish();
    outcome
}
