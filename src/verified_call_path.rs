//! Request-scoped BFS over the hierarchy's exact live binding evidence.
// A child module keeps the analyzer's internal spans and snapshots private.
use super::analysis::{AnalysisOptions, ImportMode};
use super::*;
use std::collections::{BTreeSet, VecDeque};

#[path = "call_impact.rs"]
pub(crate) mod call_impact;

const MAX_DEPTH: usize = 8;
const LIMITS: &[&str] = &[
    "Supported JS/TS named functions, direct identifier calls, immutable aliases, direct relative named imports and verified literal local workspace exports; no runtime execution proof",
    "Shortest verified route, with ties ordered by destination path then call byte offset; maximum depth 8 (default 4)",
    "Shared hierarchy bounds: 512 KiB per file, 2000 eligible files, 16 MiB source, 4 million AST visits, 16384 candidate edges, 1 MiB labels, 16 importer config directories, 32768 import directory entries",
    "At most 256 KiB combined path source evidence; default 16384 serialized result bytes, hard maximum 1 MiB including MCP escaping; incomplete results contain no path",
    "Live source snapshots are reused within one request and rechecked before publication; unsupported resolution is explicit",
];

// Span identity distinguishes lexical declarations; path distinguishes identical
// bytes in peer files and each query owns the active checkout's snapshots.
#[derive(Clone, PartialEq, Eq, PartialOrd, Ord)]
struct Key {
    path: PathBuf,
    start: u32,
    end: u32,
}

struct Query<'a> {
    root: &'a Path,
    paths: Vec<PathBuf>,
    files: BTreeMap<PathBuf, File>,
    unavailable: BTreeSet<PathBuf>,
    budget: ScanBudget,
    bytes: usize,
}

impl Query<'_> {
    fn load(&mut self, path: &Path, imports: ImportMode) {
        if let Some(source) = self.read_snapshot(path) {
            self.analyze_source(path, source, imports);
        }
    }

    fn read_snapshot(&mut self, path: &Path) -> Option<String> {
        if self.files.contains_key(path) || self.unavailable.contains(path) {
            return None;
        }
        if self.budget.stopped.is_some() {
            return None;
        }
        if !self.paths.iter().any(|p| p == path) {
            self.unavailable.insert(path.to_owned());
            return None;
        }
        let Some(source) = search::read_source(self.root, path) else {
            self.unavailable.insert(path.to_owned());
            return None;
        };
        self.bytes += source.len();
        if self.bytes > 16 * 1024 * 1024 {
            self.budget.stopped = Some("path analysis exceeds 16 MiB source budget");
            return None;
        }
        Some(source)
    }

    fn analyze_source(&mut self, path: &Path, source: String, imports: ImportMode) {
        match analysis::analyze(
            self.root,
            path,
            &self.paths,
            source,
            &mut self.budget,
            true,
            AnalysisOptions {
                reference_selection: None,
                imports,
            },
        ) {
            Ok(Some(file)) => {
                self.files.insert(path.to_owned(), file);
            }
            Ok(None) => {
                self.unavailable.insert(path.to_owned());
            }
            Err(reason) => self.budget.stopped = Some(reason),
        }
    }

    fn selection(&mut self, id: &str, imports: ImportMode) -> Result<Option<Key>, String> {
        let (path, name) = id
            .strip_suffix("#function")
            .and_then(|s| s.split_once("::"))
            .ok_or("supported symbol_id: relative/path::name#function")?;
        let path = Path::new(path);
        if path.as_os_str().is_empty()
            || name.is_empty()
            || !path
                .components()
                .all(|c| matches!(c, std::path::Component::Normal(_)))
        {
            return Err("invalid path selection".into());
        }
        self.load(path, imports);
        let Some(file) = self.files.get(path) else {
            return Ok(None);
        };
        let mut matches = file
            .functions
            .iter()
            .filter(|f| f.has_name(&file.source, name));
        match (matches.next(), matches.next()) {
            (Some(f), None) if f.supported => Ok(Some(Key {
                path: path.to_owned(),
                start: f.span.start,
                end: f.span.end,
            })),
            _ => Ok(None),
        }
    }

    fn function(&self, key: &Key) -> &Function {
        // Keys originate only from selected or resolved functions in retained files.
        self.files[&key.path]
            .functions
            .iter()
            .find(|f| f.span.start == key.start && f.span.end == key.end)
            .expect("query key identifies a retained function")
    }

    fn id(&self, key: &Key) -> String {
        let file = &self.files[&key.path];
        let f = self.function(key);
        let name = f
            .decoded_name
            .as_deref()
            .unwrap_or_else(|| f.spelling.source_text(&file.source));
        format!("{}::{name}#function", key.path.display())
    }

    fn endpoint(&self, key: &Key) -> Value {
        local_import::endpoint(
            &key.path,
            &self.files[&key.path].source,
            Span::new(key.start, key.end),
        )
    }

    fn current(&self) -> bool {
        self.files.iter().all(|(path, file)| {
            search::read_source(self.root, path).as_deref() == Some(&file.source)
        })
    }
}

struct Node {
    key: Key,
    depth: usize,
    // Parent node and the edge index in its source file. No copied source per hop.
    parent: Option<(usize, usize)>,
}

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object.keys().any(|k| {
        ![
            "repo",
            "source_symbol_id",
            "target_symbol_id",
            "max_depth",
            "max_result_bytes",
        ]
        .contains(&k.as_str())
    }) {
        return Err("unknown call path argument".into());
    }
    let repo = args["repo"]
        .as_str()
        .filter(|s| s.len() <= 4096)
        .ok_or("expected repo")?;
    if !repository_matches(root, repo) {
        return Err("repo must identify the active checkout".into());
    }
    let id = |key| {
        args[key]
            .as_str()
            .filter(|s| !s.is_empty() && s.len() <= 1024)
            .ok_or("expected endpoint symbol_id")
    };
    let source = id("source_symbol_id")?;
    let target = id("target_symbol_id")?;
    let depth = args
        .get("max_depth")
        .map(|v| {
            v.as_u64()
                .filter(|n| (1..=MAX_DEPTH as u64).contains(n))
                .ok_or("max_depth must be 1–8")
        })
        .transpose()?
        .unwrap_or(4) as usize;
    let bytes = args
        .get("max_result_bytes")
        .map(|v| {
            v.as_u64()
                .and_then(|n| u32::try_from(n).ok())
                .filter(|n| *n >= crate::response::MIN_RESULT_BYTES)
                .ok_or("invalid max_result_bytes")
        })
        .transpose()?
        .unwrap_or(16384)
        .min(1024 * 1024) as usize;
    let mut paths = walker::discover(root).map_err(|e| format!("discover path sources: {e}"))?;
    paths.retain(|p| source_extension(p));
    paths.sort();
    if paths.len() > 2000 {
        return Ok(bound(
            incomplete("path analysis exceeds 2000 eligible files"),
            bytes,
            mcp,
        ));
    }
    let unrepresentable = retain_json_paths(&mut paths);
    let mut budget = ScanBudget::new();
    budget.follow_packages = true;
    let mut query = Query {
        root,
        paths,
        files: BTreeMap::new(),
        unavailable: BTreeSet::new(),
        budget,
        bytes: 0,
    };
    let start = query.selection(source, ImportMode::Live)?;
    let end = query.selection(target, ImportMode::Live)?;
    let mut value = if let (Some(start), Some(end)) = (start, end) {
        trace(&mut query, start, end, depth)
    } else {
        incomplete(
            query
                .budget
                .stopped
                .unwrap_or("endpoint is absent, ambiguous, unsupported or unavailable"),
        )
    };
    if !query.current() {
        value = incomplete("source changed during path lookup; retry");
    }
    if let Some(reason) = query.budget.stopped {
        value = incomplete(reason);
    }
    value["max_depth"] = json!(depth);
    value["limits"] = json!(LIMITS);
    value["skipped_non_utf8_paths"] = json!(unrepresentable);
    Ok(bound(value, bytes, mcp))
}

fn incomplete(reason: &str) -> Value {
    json!({"status":"incomplete", "coverage":"partial", "reason":reason, "path":[], "hop_count":0})
}

fn trace(query: &mut Query<'_>, start: Key, end: Key, max_depth: usize) -> Value {
    let mut seen = BTreeSet::from([start.clone()]);
    let mut nodes = vec![Node {
        key: start,
        depth: 0,
        parent: None,
    }];
    let mut queue = VecDeque::from([0]);
    let mut depth_limited = false;
    let mut unresolved = false;
    while let Some(index) = queue.pop_front() {
        if nodes[index].key == end {
            return evidence(query, &nodes, index);
        }
        let key = nodes[index].key.clone();
        // Retain only shared target metadata while loading new file snapshots.
        let mut edges: Vec<_> = query.files[&key.path]
            .edges
            .iter()
            .enumerate()
            .filter(|(_, edge)| edge.caller.span == Span::new(key.start, key.end))
            .map(|(i, edge)| (i, edge.call.start, edge.target.clone()))
            .collect();
        // Visit candidate destinations in path and call-offset order before
        // loading their source. A found route ends the breadth-first search.
        edges.sort_by(|a, b| {
            (a.2.as_ref().map(|target| target.path.as_ref()), a.1)
                .cmp(&(b.2.as_ref().map(|target| target.path.as_ref()), b.1))
        });
        let at_depth_bound = nodes[index].depth == max_depth;
        for (edge_index, _, target) in edges {
            let Some(target) = target else {
                unresolved = true;
                continue;
            };
            if at_depth_bound && !query.files.contains_key(target.path.as_ref()) {
                // A deeper file cannot supply an in-bound path. Cached targets
                // still let us distinguish a closed cycle from an open frontier.
                depth_limited = true;
                continue;
            }
            query.load(&target.path, ImportMode::Live);
            if let Some(reason) = query.budget.stopped {
                return incomplete(reason);
            }
            let Some(file) = query.files.get(target.path.as_ref()) else {
                unresolved = true;
                continue;
            };
            let mut matches = file.functions.iter().filter(|f| {
                f.supported
                    && if let Some(span) = target.declaration {
                        f.span == span
                    } else {
                        f.exported && f.has_name(&file.source, &target.name)
                    }
            });
            let (Some(function), None) = (matches.next(), matches.next()) else {
                unresolved = true;
                continue;
            };
            let next = Key {
                path: target.path.as_ref().to_owned(),
                start: function.span.start,
                end: function.span.end,
            };
            if seen.contains(&next) {
                continue;
            }
            if at_depth_bound {
                depth_limited = true;
                continue;
            }
            seen.insert(next.clone());
            let next_index = nodes.len();
            nodes.push(Node {
                key: next,
                depth: nodes[index].depth + 1,
                parent: Some((index, edge_index)),
            });
            if nodes[next_index].key == end {
                return evidence(query, &nodes, next_index);
            }
            queue.push_back(next_index);
        }
    }
    if depth_limited {
        incomplete("maximum path depth reached")
    } else if unresolved {
        incomplete("unsupported or unavailable call destinations")
    } else {
        json!({"status":"not_found", "coverage":"supported_subset", "path":[], "hop_count":0})
    }
}

fn evidence(query: &Query<'_>, nodes: &[Node], mut index: usize) -> Value {
    let terminal = &nodes[index].key;
    let origin = &nodes[0].key;
    let mut source_bytes =
        (terminal.end - terminal.start) as usize + (origin.end - origin.start) as usize;
    if source_bytes > 256 * 1024 {
        return incomplete("path source evidence exceeds 256 KiB");
    }
    let destination = query.endpoint(terminal);
    let mut path = Vec::new();
    while let Some((parent, edge_index)) = nodes[index].parent {
        let source = &nodes[parent].key;
        let target = &nodes[index].key;
        let file = &query.files[&source.path];
        let edge = &file.edges[edge_index];
        source_bytes += (source.end - source.start) as usize
            + (target.end - target.start) as usize
            + edge.call.size() as usize;
        if source_bytes > 256 * 1024 {
            return incomplete("path source evidence exceeds 256 KiB");
        }
        let mut row = json!({"source_id":query.id(source), "destination_id":query.id(target),
            "source":query.endpoint(source), "call_site":local_import::endpoint(&source.path, &file.source, edge.call),
            "destination":query.endpoint(target)});
        if let Some(package) = edge
            .target
            .as_ref()
            .and_then(|target| target.package.as_deref())
        {
            if !package.still_current(query.root) {
                return incomplete("package export changed during path lookup");
            }
            source_bytes += package.export_span.size() as usize;
            if source_bytes > 256 * 1024 {
                return incomplete("path source evidence exceeds 256 KiB");
            }
            row["package_export"] = local_import::endpoint(
                &package.manifest,
                &package.manifest_source,
                package.export_span,
            );
        }
        path.push(row);
        index = parent;
    }
    path.reverse();
    json!({"status":"verified", "coverage":"supported_subset", "hop_count":path.len(), "path":path,
        "source":query.endpoint(&nodes[index].key), "destination":destination})
}

fn bound(value: Value, budget: usize, mcp: bool) -> Value {
    let render = |v: Value| {
        if mcp {
            json!({"content":[{"type":"text","text":v.to_string()}]})
        } else {
            v
        }
    };
    let result = render(value);
    if result.to_string().len() <= budget {
        return result;
    }
    let mut value = incomplete("complete path evidence exceeds response budget");
    value["budget_truncated"] = json!(true);
    render(value)
}
