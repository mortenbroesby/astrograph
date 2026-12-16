use crate::{declarations, file_outline, local_import, response, search, selection, source_range};
use rmcp::{ErrorData, RoleServer, ServerHandler, ServiceExt, model::*, service::RequestContext};
use serde_json::{Value, json};
use std::{
    io,
    path::{Path, PathBuf},
    sync::{Arc, Mutex},
};

#[derive(Default)]
struct Session {
    references: crate::call_hierarchy::exclusions::Session,
    methods: crate::compiler_references::MethodSession,
    impact: crate::call_hierarchy::verified_call_path::call_impact::Session,
    store: selection::Store,
    warmup: search::Warmup,
    stdio_error: Option<io::Error>,
}

fn invalid(message: &'static str) -> ErrorData {
    ErrorData::invalid_params(message, None)
}

// Source-derived continuation arguments must obey the same public limits as
// incoming calls. Count Unicode characters, as the tool schemas do.
pub(crate) fn valid_source_argument(value: &str) -> bool {
    !value.is_empty() && value.chars().count() <= 512
}

fn compile_include(args: &Value) -> Result<Option<globset::GlobMatcher>, ErrorData> {
    args.get("include")
        .map(|value| {
            let pattern = value
                .as_str()
                .filter(|s| valid_source_argument(s))
                .ok_or_else(|| invalid("include must be a glob of 1 to 512 characters"))?;
            search::compile_include(pattern).map_err(|_| invalid("invalid include glob"))
        })
        .transpose()
}

impl Session {
    fn call(&mut self, root: &Path, name: &str, args: &Value) -> Result<Value, ErrorData> {
        let Session { store, warmup, .. } = self;
        Ok(match name {
            "find_call_impact" => {
                crate::call_hierarchy::verified_call_path::call_impact::lookup_with_session(
                    root,
                    args,
                    true,
                    crate::index::enabled().then_some(&mut self.impact),
                )
                .map_err(|message| ErrorData::invalid_params(message, None))?
            }
            "compare_change_impact" => crate::change_impact::lookup(root, args, true)
                .map_err(|message| ErrorData::invalid_params(message, None))?,
            "trace_call_path" => {
                crate::call_hierarchy::verified_call_path::lookup(root, args, true)
                    .map_err(|message| ErrorData::invalid_params(message, None))?
            }
            "compare_call_chain" => crate::call_hierarchy::changes::lookup(root, args, true)
                .map_err(|message| ErrorData::invalid_params(message, None))?,
            "compare_changed_symbols" => crate::changed_symbols::lookup(root, args, true)
                .map_err(|message| ErrorData::invalid_params(message, None))?,
            "find_references" => crate::semantic_references::lookup_with_session(
                root,
                args,
                true,
                crate::index::enabled().then_some(&mut self.references),
                crate::index::enabled().then_some(&mut self.methods),
            )
            .map_err(|message| ErrorData::invalid_params(message, None))?,
            "find_module_importers" => crate::module_importers::lookup(root, args, true)
                .map_err(|message| ErrorData::invalid_params(message, None))?,
            "get_call_hierarchy" => {
                let mut value = crate::call_hierarchy::lookup(root, args)
                    .map_err(|message| ErrorData::invalid_params(message, None))?;
                let render =
                    |value: &Value| json!({"content":[{"type":"text","text":value.to_string()}]});
                let mut result = render(&value);
                // Include escaping and the content envelope in the hierarchy limit.
                if result.to_string().len() > 1024 * 1024 {
                    if crate::call_hierarchy::omit_callee_selections(&mut value) {
                        result = render(&value);
                    }
                    if result.to_string().len() > 1024 * 1024 {
                        return Err(invalid("hierarchy JSON result exceeds 1 MiB"));
                    }
                }
                result
            }
            "follow_import" => {
                let Some(path) = args["path"].as_str().filter(|s| valid_source_argument(s)) else {
                    return Err(invalid("expected import path"));
                };
                let Some(name) = args["name"].as_str().filter(|s| valid_source_argument(s)) else {
                    return Err(invalid("expected local import name"));
                };
                let budget = match args.get("max_result_bytes") {
                    None => None,
                    Some(v) => match v.as_u64().and_then(|n| u32::try_from(n).ok()) {
                        Some(n @ response::MIN_RESULT_BYTES..) => Some(n),
                        _ => return Err(invalid("invalid max_result_bytes")),
                    },
                };
                let use_line = args
                    .get("use_line")
                    .map(|v| {
                        v.as_u64()
                            .and_then(|n| usize::try_from(n).ok())
                            .filter(|n| *n > 0)
                            .ok_or_else(|| invalid("use_line requires a positive source line"))
                    })
                    .transpose()?;
                match local_import::follow_at(root, Path::new(path), name, use_line) {
                    Ok(value) => response::evidence_result(value, budget),
                    Err(e) => response::discovery_error(&e, budget),
                }
            }
            "outline_file" | "outline_directory" => {
                let path = args["path"]
                    .as_str()
                    .filter(|s| valid_source_argument(s) && !s.trim().is_empty())
                    .ok_or_else(|| invalid("expected source path"))?;
                let view = match args.get("view").map(Value::as_str) {
                    None | Some(Some("declarations")) => file_outline::DirectoryView::Declarations,
                    Some(Some("layout")) if name == "outline_directory" => {
                        file_outline::DirectoryView::Layout
                    }
                    _ => return Err(invalid("invalid outline view")),
                };
                let limit = args
                    .get("limit")
                    .map(|v| {
                        v.as_u64()
                            .and_then(|n| usize::try_from(n).ok())
                            .filter(|&n| (1..=file_outline::MAX_LIMIT).contains(&n))
                            .ok_or_else(|| invalid("invalid outline limit"))
                    })
                    .transpose()?
                    .unwrap_or(file_outline::DEFAULT_LIMIT);
                let budget = args
                    .get("max_result_bytes")
                    .map(|v| {
                        v.as_u64()
                            .and_then(|n| u32::try_from(n).ok())
                            .filter(|&n| n >= response::MIN_RESULT_BYTES)
                            .ok_or_else(|| invalid("invalid max_result_bytes"))
                    })
                    .transpose()?;
                let result = if name == "outline_directory" {
                    file_outline::outline_directory(
                        root,
                        Path::new(path),
                        limit,
                        budget,
                        true,
                        view,
                    )
                } else {
                    file_outline::outline(root, Path::new(path), limit, budget, true)
                };
                response::outline_result(result, budget, true)
            }
            "find_declaration" => {
                let path = args["path"]
                    .as_str()
                    .filter(|s| valid_source_argument(s))
                    .ok_or_else(|| invalid("expected source path"))?;
                let name = args["name"]
                    .as_str()
                    .filter(|s| valid_source_argument(s) && !s.trim().is_empty())
                    .ok_or_else(|| invalid("expected declared name"))?;
                let budget = args
                    .get("max_result_bytes")
                    .map(|v| {
                        v.as_u64()
                            .and_then(|n| u32::try_from(n).ok())
                            .filter(|&n| n >= response::MIN_RESULT_BYTES)
                            .ok_or_else(|| invalid("invalid max_result_bytes"))
                    })
                    .transpose()?;
                response::declaration_result(
                    declarations::lookup(root, Path::new(path), name),
                    budget,
                    true,
                )
            }
            "read_source" => {
                let path = args["path"]
                    .as_str()
                    .filter(|s| valid_source_argument(s))
                    .ok_or_else(|| invalid("expected source path"))?;
                let line = |key| {
                    args[key]
                        .as_u64()
                        .and_then(|n| usize::try_from(n).ok())
                        .ok_or_else(|| invalid("source lines must be positive integers"))
                };
                let budget = args
                    .get("max_result_bytes")
                    .map(|v| {
                        v.as_u64()
                            .and_then(|n| u32::try_from(n).ok())
                            .filter(|&n| n >= response::MIN_RESULT_BYTES)
                            .ok_or_else(|| invalid("invalid max_result_bytes"))
                    })
                    .transpose()?;
                let include = compile_include(args)?;
                let value = source_range::read(
                    root,
                    Path::new(path),
                    line("start_line")?,
                    line("end_line")?,
                    include.as_ref(),
                    |value| {
                        response::fits(
                            &json!({"content":[{"type":"text","text":value.to_string()}]}),
                            budget,
                        )
                    },
                );
                response::evidence_result(value, budget)
            }
            "read_selected" => {
                let Some(handle) = args["handle"].as_str() else {
                    return Err(invalid("expected a selection handle"));
                };
                let value = match store.read(root, handle) {
                    Ok(selection::Read::Stale) => json!({"status":"stale"}),
                    Ok(selection::Read::Current(hit)) => json!({"status":"current","path":hit.path,
                    "start_line":hit.first,"end_line":hit.last,"start_byte":hit.bytes.start,
                    "end_byte":hit.bytes.end,"excerpt":hit.text}),
                    Err(e) => return Ok(response::discovery_error(&e, None)),
                };
                json!({"content":[{"type":"text","text":value.to_string()}]})
            }
            "search_code" => {
                let Some(query) = args["query"]
                    .as_str()
                    .filter(|q| !q.trim().is_empty() && q.chars().count() <= 512)
                else {
                    return Err(invalid("Expected a nonempty query up to 512 characters"));
                };
                let format = match args.get("format") {
                    None => response::Format::Json,
                    Some(value) if value == "json" => response::Format::Json,
                    Some(value) if value == "compact" => response::Format::Compact,
                    Some(value) if value == "auto" => response::Format::Auto,
                    _ => return Err(invalid("format must be json, compact or auto")),
                };
                let limit = match args.get("limit") {
                    None => 5,
                    Some(n) => match n.as_u64() {
                        Some(i @ 1..=10) => i as usize,
                        Some(11..)
                            if args["mode"] == "occurrences"
                                && crate::control_source::enabled() =>
                        {
                            return Err(invalid(
                                "limit must be an integer from 1 to 10; retry search_code with limit=10 and all other arguments unchanged",
                            ));
                        }
                        _ => return Err(invalid("limit must be an integer from 1 to 10")),
                    },
                };
                let max_result_bytes = match args.get("max_result_bytes") {
                    None => None,
                    Some(value) => match value.as_u64().and_then(|n| u32::try_from(n).ok()) {
                        Some(n @ response::MIN_RESULT_BYTES..) => Some(n),
                        _ => {
                            return Err(invalid(
                                "max_result_bytes must be an integer from 320 to 4294967295",
                            ));
                        }
                    },
                };
                let include = compile_include(args)?;
                if args.get("path").is_some() && args["mode"] != "occurrences" {
                    return Err(invalid("path is only supported in occurrences mode"));
                }
                let result = match args.get("mode") {
                    Some(mode) if mode == "occurrences" => {
                        let Some(path) = args
                            .get("path")
                            .and_then(Value::as_str)
                            .filter(|p| valid_source_argument(p))
                        else {
                            return Err(invalid("occurrences requires a checkout-relative path"));
                        };
                        if include.is_some() || query.contains(['\r', '\n']) {
                            return Err(invalid(
                                "occurrences requires a single-line literal and no include glob",
                            ));
                        }
                        search::occurrences(root, query, Path::new(path), limit)
                    }
                    None => search::search(root, query, limit, include.as_ref(), warmup),
                    Some(mode) if mode == "lexical" => {
                        search::search(root, query, limit, include.as_ref(), warmup)
                    }
                    Some(mode)
                        if mode == "declarations" || mode == "selections" || mode == "symbols" =>
                    {
                        declarations::search(
                            root,
                            query,
                            limit,
                            include.as_ref(),
                            match mode.as_str() {
                                Some("symbols") => declarations::SearchMode::Ranked,
                                Some("selections") => declarations::SearchMode::Selections,
                                _ => declarations::SearchMode::Exact,
                            },
                            warmup,
                        )
                    }
                    _ => {
                        return Err(invalid(
                            "mode must be lexical, declarations, symbols, selections or occurrences",
                        ));
                    }
                };
                match result {
                    Ok(result) => {
                        let continuations = if crate::control_source::enabled() {
                            result
                                .hits
                                .iter()
                                .map(|hit| {
                                    crate::control_source::actions(
                                        root,
                                        hit,
                                        args["mode"] == "occurrences",
                                    )
                                })
                                .collect()
                        } else {
                            Vec::new()
                        };
                        let retry = (crate::control_source::enabled()
                            && response::filtered_complete_miss(&result, include.is_some()))
                        .then(|| crate::control_source::retry(args));
                        if crate::control_source::enabled() {
                            response::continued_search_result(
                                result,
                                max_result_bytes,
                                store,
                                format,
                                include.is_some(),
                                &continuations,
                                retry.as_ref(),
                            )
                        } else {
                            response::search_result(
                                result,
                                max_result_bytes,
                                store,
                                format,
                                include.is_some(),
                            )
                        }
                    }
                    Err(e) => response::discovery_error(&e, max_result_bytes),
                }
            }
            _ => return Err(invalid("Unknown tool")),
        })
    }
}

struct Adapter {
    root: PathBuf,
    session: Arc<Mutex<Session>>,
    tools: Vec<Tool>,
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
        Ok(ListToolsResult::with_all_items(self.tools.clone()))
    }
    async fn on_custom_request(
        &self,
        request: CustomRequest,
        _: RequestContext<RoleServer>,
    ) -> Result<CustomResult, ErrorData> {
        // The SDK routes requests that fail the typed tools/call schema here.
        if request.method == "tools/call" {
            return Err(invalid("expected a tool name and an arguments object"));
        }
        Err(ErrorData::new(
            ErrorCode::METHOD_NOT_FOUND,
            "Unknown method",
            None,
        ))
    }

    async fn call_tool(
        &self,
        request: CallToolRequestParams,
        _: RequestContext<RoleServer>,
    ) -> Result<CallToolResponse, ErrorData> {
        let args = Value::Object(request.arguments.unwrap_or_default());
        let mut session = self
            .session
            .lock()
            .map_err(|_| ErrorData::internal_error("session unavailable", None))?;
        let result = session.call(&self.root, &request.name, &args)?;
        let result = serde_json::from_value(result)
            .map_err(|e| ErrorData::internal_error(e.to_string(), None))?;
        Ok(CallToolResponse::Complete(result))
    }
}

pub(crate) fn serve(root: &Path) -> io::Result<()> {
    if !root.is_absolute() || !root.is_dir() {
        return Err(io::Error::other("expected an absolute checkout directory"));
    }
    let root = root.canonicalize()?;
    let session = Arc::new(Mutex::new(Session::default()));
    let adapter = Adapter {
        root: root.clone(),
        tools: serde_json::from_str(include_str!("tools.json"))?,
        session: Arc::clone(&session),
    };
    let outcome = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()?
        .block_on(async {
            use rmcp::transport::async_rw::AsyncRwTransport;
            let (input, output) = rmcp::transport::stdio();
            let input = SessionInput {
                inner: input,
                session: Arc::clone(&session),
            };
            let transport = SessionTransport {
                inner: AsyncRwTransport::new(input, output),
                pending: None,
                flushed: None,
                root,
                session: Arc::clone(&session),
            };
            match adapter.serve(transport).await {
                Ok(service) => match service.waiting().await.map_err(io::Error::other)? {
                    rmcp::service::QuitReason::JoinError(e) => Err(io::Error::other(e)),
                    _ => Ok(()),
                },
                Err(rmcp::service::ServerInitializeError::ConnectionClosed(_)) => Ok(()),
                Err(e) => Err(io::Error::other(e)),
            }
        });
    let mut session = session
        .lock()
        .map_err(|_| io::Error::other("session unavailable"))?;
    std::mem::take(&mut session.warmup).finish();
    match session.stdio_error.take() {
        Some(error) => Err(error),
        None => outcome,
    }
}

// The SDK exposes both EOF and a failed read as a closed transport. Preserve
// the underlying I/O error for the CLI exit status and diagnostic.
struct SessionInput {
    inner: tokio::io::Stdin,
    session: Arc<Mutex<Session>>,
}

impl tokio::io::AsyncRead for SessionInput {
    fn poll_read(
        mut self: std::pin::Pin<&mut Self>,
        cx: &mut std::task::Context<'_>,
        buffer: &mut tokio::io::ReadBuf<'_>,
    ) -> std::task::Poll<io::Result<()>> {
        let result = std::pin::Pin::new(&mut self.inner).poll_read(cx, buffer);
        if let std::task::Poll::Ready(Err(error)) = &result {
            self.session
                .lock()
                .map_err(|_| io::Error::other("session unavailable"))?
                .stdio_error = Some(io::Error::new(error.kind(), error.to_string()));
        }
        result
    }
}

use rmcp::transport::Transport;
use tokio::sync::oneshot;

// The cache batch and selection store belong to one sequential stdio session.
// Admit the next request only after the SDK flushes this one's response. This
// also lets a client send its requests and immediately close the input pipe.

struct SessionTransport<T> {
    inner: T,
    pending: Option<(RequestId, oneshot::Sender<()>)>,
    flushed: Option<oneshot::Receiver<()>>,
    root: PathBuf,
    session: Arc<Mutex<Session>>,
}

impl<T: Transport<RoleServer, Error = io::Error>> Transport<RoleServer> for SessionTransport<T> {
    type Error = io::Error;
    fn send(
        &mut self,
        message: ServerJsonRpcMessage,
    ) -> impl Future<Output = io::Result<()>> + Send + 'static {
        let reply_id = match &message {
            ServerJsonRpcMessage::Response(reply) => Some(&reply.id),
            ServerJsonRpcMessage::Error(reply) => reply.id.as_ref(),
            _ => None,
        };
        let pending = self.pending.take_if(|(id, _)| Some(&*id) == reply_id);
        let sent = self.inner.send(message);
        let session = Arc::clone(&self.session);
        let root = self.root.clone();
        async move {
            let result = sent.await;
            let mut session = session
                .lock()
                .map_err(|_| io::Error::other("session unavailable"))?;
            match &result {
                Ok(()) if pending.is_some() => session.warmup.after_flush(&root),
                Err(error) => {
                    session.stdio_error = Some(io::Error::new(error.kind(), error.to_string()))
                }
                _ => {}
            }
            if let Some((_, flushed)) = pending {
                let _ = flushed.send(());
            }
            result
        }
    }
    async fn receive(&mut self) -> Option<ClientJsonRpcMessage> {
        if let Some(flushed) = self.flushed.as_mut() {
            flushed.await.ok()?;
            self.flushed = None;
            if self.session.lock().ok()?.stdio_error.is_some() {
                return None;
            }
        }
        let message = self.inner.receive().await?;
        if let ClientJsonRpcMessage::Request(request) = &message {
            let (send, receive) = oneshot::channel();
            self.pending = Some((request.id.clone(), send));
            self.flushed = Some(receive);
        }
        Some(message)
    }
    async fn close(&mut self) -> io::Result<()> {
        self.inner.close().await
    }
}
