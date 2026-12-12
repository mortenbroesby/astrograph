//! Read a single explicitly selected compiler preparation against its full source snapshot.
use crate::{declarations, local_import, search, walker};
use protobuf::Message;
use scip::types::{Document, Index, Occurrence, PositionEncoding, descriptor::Suffix};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    fs,
    io::Read,
    ops::Range,
    path::{Component, Path, PathBuf},
};

const MAX_FILES: usize = 2_000;
const MAX_ENTRIES: usize = 16_000;
const MAX_INPUT_BYTES: u64 = 64 * 1024 * 1024;
const MAX_SCIP_BYTES: u64 = 16 * 1024 * 1024;
const MAX_RECORD_BYTES: u64 = 1024 * 1024;
const MAX_REFERENCES: usize = 1_000;

#[derive(Deserialize)]
struct Preparation {
    version: u32,
    checkout: PathBuf,
    project: String,
    scip: PathBuf,
    artifact_blake3: String,
    build_context: SealedContext,
    producer: String,
    complete: bool,
    #[serde(default)]
    compilation_succeeded: bool,
    source_files: Vec<InputFile>,
    #[serde(default)]
    build_inputs: Vec<InputFile>,
    position_encoding: String,
}

#[derive(Deserialize)]
struct SealedContext {
    image: String,
    network: String,
    mounts: usize,
    privileged: bool,
    workdir: String,
}

impl SealedContext {
    fn supported(&self) -> bool {
        self.image.strip_prefix("sha256:").is_some_and(|digest| {
            digest.len() == 64
                && digest
                    .bytes()
                    .all(|byte| byte.is_ascii_hexdigit() && !byte.is_ascii_uppercase())
        }) && self.network == "none"
            && self.mounts == 0
            && !self.privileged
            && self.workdir.strip_prefix('/').and_then(relative).is_some()
            && self
                .workdir
                .bytes()
                .all(|byte| byte.is_ascii_alphanumeric() || b"/._-".contains(&byte))
    }
}

#[derive(Deserialize)]
struct InputFile {
    path: String,
    blake3: String,
}

pub(crate) fn unavailable(reason: &str) -> Value {
    json!({"status":"unresolved","coverage":"unavailable","references":[],
        "reference_count":0,"references_omitted":false,"reason":reason})
}

pub(crate) fn relative(value: &str) -> Option<&Path> {
    let path = Path::new(value);
    let canonical = !value.is_empty()
        && !value.contains('\\')
        && value
            .split('/')
            .all(|part| !matches!(part, "" | "." | ".." | ".git"))
        && path
            .components()
            .all(|part| matches!(part, Component::Normal(_)));
    canonical.then_some(path)
}

fn bounded(path: &Path, capacity: u64) -> Result<Vec<u8>, &'static str> {
    let metadata = fs::symlink_metadata(path).map_err(|_| "prepared input is unavailable")?;
    if !metadata.is_file() || metadata.len() > capacity {
        return Err("prepared input exceeds limits or is not a regular file");
    }
    let mut options = fs::OpenOptions::new();
    options.read(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK);
    }
    let stream = options
        .open(path)
        .map_err(|_| "cannot open prepared input")?;
    if !stream
        .metadata()
        .map_err(|_| "cannot inspect prepared input")?
        .is_file()
    {
        return Err("prepared input is not a regular file");
    }
    let mut bytes = Vec::new();
    stream
        .take(capacity + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| "cannot read prepared input")?;
    if bytes.len() as u64 > capacity {
        return Err("prepared input exceeds limits");
    }
    Ok(bytes)
}

struct Snapshot {
    sources: BTreeMap<PathBuf, Vec<u8>>,
    stamps: Vec<(PathBuf, fs::Metadata)>,
}

fn stamp(path: &Path) -> Result<fs::Metadata, &'static str> {
    fs::symlink_metadata(path).map_err(|_| "prepared input changed during lookup")
}

fn unchanged(left: &fs::Metadata, right: &fs::Metadata) -> bool {
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        left.dev() == right.dev()
            && left.ino() == right.ino()
            && left.ctime() == right.ctime()
            && left.ctime_nsec() == right.ctime_nsec()
            && left.mtime() == right.mtime()
            && left.mtime_nsec() == right.mtime_nsec()
            && left.len() == right.len()
    }
    #[cfg(not(unix))]
    {
        left.file_type() == right.file_type()
            && left.len() == right.len()
            && left
                .modified()
                .ok()
                .zip(right.modified().ok())
                .is_some_and(|(a, b)| a == b)
            && left
                .created()
                .ok()
                .zip(right.created().ok())
                .is_some_and(|(a, b)| a == b)
    }
}

fn verify_sources(
    root: &Path,
    manifest: &[InputFile],
    external: &[InputFile],
) -> Result<Snapshot, &'static str> {
    let mut listed = BTreeMap::new();
    if manifest.len().saturating_add(external.len()) > MAX_FILES {
        return Err("preparation exceeds source file limit");
    }
    for input in manifest {
        let path = relative(&input.path).ok_or("invalid prepared source path")?;
        if listed.insert(path, &input.blake3).is_some() {
            return Err("duplicate prepared source path");
        }
    }

    let mut sources = BTreeMap::new();
    let mut stamps = vec![(root.to_owned(), stamp(root)?)];
    let mut remaining = MAX_INPUT_BYTES;
    for input in external {
        let path = Path::new(&input.path);
        if !path.is_absolute()
            || path.starts_with(root)
            || path.canonicalize().ok().as_deref() != Some(path)
        {
            return Err("invalid external build input path");
        }
        stamps.push((path.to_owned(), stamp(path)?));
        let bytes = bounded(path, remaining)?;
        remaining -= bytes.len() as u64;
        if blake3::hash(&bytes).to_hex().as_str() != input.blake3 {
            return Err("prepared external build input is stale");
        }
    }
    let entries = ignore::WalkBuilder::new(root)
        .standard_filters(false)
        .filter_entry(|entry| entry.depth() != 1 || entry.file_name() != ".git")
        .build();
    for (n, entry) in entries.enumerate() {
        if n == MAX_ENTRIES {
            return Err("preparation exceeds checkout entry limit");
        }
        let entry = entry.map_err(|_| "cannot inspect prepared checkout")?;
        let kind = entry
            .file_type()
            .ok_or("cannot identify prepared source entry")?;
        if entry.depth() != 0 {
            stamps.push((entry.path().to_owned(), stamp(entry.path())?));
        }
        if kind.is_dir() {
            continue;
        }
        let path = entry
            .path()
            .strip_prefix(root)
            .map_err(|_| "invalid prepared source path")?;
        let expected = listed
            .remove(path)
            .ok_or("prepared source membership is stale")?;
        if !kind.is_file() {
            return Err("prepared source is not a regular file");
        }
        let bytes = bounded(entry.path(), remaining)?;
        remaining -= bytes.len() as u64;
        if blake3::hash(&bytes).to_hex().as_str() != expected {
            return Err("prepared source input is stale");
        }
        if path
            .extension()
            .is_some_and(|ext| ext.eq_ignore_ascii_case("cs"))
        {
            sources.insert(path.to_owned(), bytes);
        }
    }
    if !listed.is_empty() {
        return Err("prepared source membership is stale");
    }
    Ok(Snapshot { sources, stamps })
}

fn column(line: &str, position: usize, encoding: PositionEncoding) -> Option<usize> {
    if encoding == PositionEncoding::UTF8CodeUnitOffsetFromLineStart {
        return line.is_char_boundary(position).then_some(position);
    }
    let mut units = 0;
    for (offset, character) in line.char_indices() {
        if units == position {
            return Some(offset);
        }
        units += if encoding == PositionEncoding::UTF16CodeUnitOffsetFromLineStart {
            character.len_utf16()
        } else {
            1
        };
        if units > position {
            return None;
        }
    }
    (units == position).then_some(line.len())
}

pub(crate) fn occurrence_span(
    occurrence: &Occurrence,
    document: &Document,
    source: &str,
    line_starts: &[usize],
    fallback: PositionEncoding,
) -> Option<(Range<usize>, usize)> {
    let (line, start, end) = if occurrence.has_single_line_range() {
        let row = occurrence.single_line_range();
        (row.line, row.start_character, row.end_character)
    } else {
        let &[line, start, end] = occurrence.range.as_slice() else {
            return None;
        };
        (line, start, end)
    };
    let encoding = document.position_encoding.enum_value().ok()?;
    let encoding = if encoding == PositionEncoding::UnspecifiedPositionEncoding {
        fallback
    } else {
        encoding
    };
    let (line, start, end) = (
        usize::try_from(line).ok()?,
        usize::try_from(start).ok()?,
        usize::try_from(end).ok()?,
    );
    let number = line + 1;
    let base = *line_starts.get(line)?;
    let limit = line_starts.get(line + 1).copied().unwrap_or(source.len());
    if limit - base > search::MAX_EXCERPT {
        return None;
    }
    let text = source.get(base..limit)?;
    let text = text.strip_suffix('\n').unwrap_or(text);
    let line = text.strip_suffix('\r').unwrap_or(text);
    let start = column(line, start, encoding)?;
    let end = column(line, end, encoding)?;
    (start < end).then_some(((base + start)..(base + end), number))
}

pub(crate) fn line_starts(source: &str) -> Vec<usize> {
    std::iter::once(0)
        .chain(
            source
                .bytes()
                .enumerate()
                .filter_map(|(offset, byte)| (byte == b'\n').then_some(offset + 1)),
        )
        .collect()
}

fn reopenable(root: &Path, path: &Path, bytes: &[u8]) -> Option<String> {
    if !walker::eligible_path(root, path) {
        return None;
    }
    search::read_source(root, path).filter(|source| source.as_bytes() == bytes)
}

fn declaration_span(path: &Path, source: &str, name: &str) -> Result<Range<usize>, &'static str> {
    let mut matching = None;
    let mut ambiguous = false;
    declarations::outline(
        source,
        declarations::declaration_source_type(path),
        &mut |candidate, kind, _, span| {
            if kind == "method" && candidate == name {
                ambiguous |= matching.replace(span).is_some();
            }
        },
    )
    .ok_or("cannot verify current C# declaration")?;
    if ambiguous {
        return Err("selected C# declaration is ambiguous");
    }
    matching.ok_or("selected C# declaration is unavailable")
}

pub(crate) const PREPARED_POSITION_ENCODING: PositionEncoding =
    PositionEncoding::UTF16CodeUnitOffsetFromLineStart;

pub(crate) struct PreparedCsharpProject {
    pub(crate) root: PathBuf,
    pub(crate) index: Index,
    pub(crate) project: String,
    pub(crate) image: String,
    pub(crate) compilation_succeeded: bool,
    snapshot: Snapshot,
}

impl PreparedCsharpProject {
    pub(crate) fn source(&self, path: &Path) -> Option<String> {
        reopenable(&self.root, path, self.snapshot.sources.get(path)?)
    }

    pub(crate) fn documents(&self) -> Result<BTreeMap<&Path, &Document>, &'static str> {
        let mut documents = BTreeMap::new();
        for document in &self.index.documents {
            let path = relative(&document.relative_path).ok_or("invalid SCIP document path")?;
            if documents.insert(path, document).is_some() {
                return Err("prepared document membership is incomplete or ambiguous");
            }
        }
        Ok(documents)
    }

    pub(crate) fn confirm_current(&self) -> Result<(), &'static str> {
        for (path, before) in &self.snapshot.stamps {
            if !unchanged(before, &stamp(path)?) {
                return Err("prepared input changed during lookup");
            }
        }
        Ok(())
    }
}

pub(crate) fn open_prepared_project(
    root: &Path,
    preparation_path: &str,
) -> Result<PreparedCsharpProject, &'static str> {
    let root = root
        .canonicalize()
        .map_err(|_| "cannot identify active checkout")?;
    let path = Path::new(preparation_path);
    if !path.is_absolute() {
        return Err("preparation record requires an absolute path");
    }
    let path = path
        .canonicalize()
        .map_err(|_| "preparation record is unavailable")?;
    if path.starts_with(&root) {
        return Err("preparation record must be outside its source snapshot");
    }
    let prep: Preparation = serde_json::from_slice(&bounded(&path, MAX_RECORD_BYTES)?)
        .map_err(|_| "invalid preparation record")?;
    if prep.version != 1 || !prep.complete || !prep.build_context.supported() {
        return Err("preparation context is incomplete or unsupported");
    }
    if prep.checkout != root {
        return Err("preparation checkout does not match active checkout");
    }
    if relative(&prep.project)
        .and_then(Path::extension)
        .is_none_or(|ext| ext != "csproj")
        || !prep
            .source_files
            .iter()
            .any(|entry| entry.path == prep.project)
    {
        return Err("prepared project is not attested by the source snapshot");
    }
    let artifact = path
        .parent()
        .ok_or("invalid preparation path")?
        .join(&prep.scip);
    let artifact = artifact
        .canonicalize()
        .map_err(|_| "prepared SCIP artifact is unavailable")?;
    if artifact.starts_with(&root) {
        return Err("prepared SCIP artifact must be outside its source snapshot");
    }
    let bytes = bounded(&artifact, MAX_SCIP_BYTES)?;
    if blake3::hash(&bytes).to_hex().as_str() != prep.artifact_blake3 {
        return Err("compiler evidence digest mismatch");
    }
    let index = Index::parse_from_bytes(&bytes).map_err(|_| "malformed SCIP evidence")?;
    if prep.producer != "scip-dotnet@0.2.14" || index.metadata.tool_info.name != "scip-dotnet" {
        return Err("unsupported prepared SCIP producer");
    }
    if index.metadata.project_root != format!("file://{}", prep.build_context.workdir) {
        return Err("SCIP root does not match the sealed build context");
    }
    if prep.position_encoding != "utf16" {
        return Err("unsupported prepared SCIP fallback position encoding");
    }
    let snapshot = verify_sources(&root, &prep.source_files, &prep.build_inputs)?;
    Ok(PreparedCsharpProject {
        root,
        index,
        project: prep.project,
        image: prep.build_context.image,
        compilation_succeeded: prep.compilation_succeeded,
        snapshot,
    })
}

pub(crate) fn lookup(root: &Path, symbol: &str, preparation_path: &str) -> Value {
    retrieve(root, symbol, preparation_path).unwrap_or_else(unavailable)
}

fn retrieve(root: &Path, symbol: &str, preparation_path: &str) -> Result<Value, &'static str> {
    let (selected, name) = symbol
        .strip_suffix("#function")
        .and_then(|id| id.split_once("::"))
        .ok_or("invalid C# symbol identifier")?;
    let selected_path = relative(selected).ok_or("invalid C# source path")?;
    if !selected_path
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("cs"))
    {
        return Err("prepared compiler evidence requires a C# source path");
    }
    let prep = open_prepared_project(root, preparation_path)?;
    if !prep.snapshot.sources.contains_key(selected_path) {
        return Err("selected source is not attested");
    }
    let source = prep
        .source(selected_path)
        .ok_or("selected source is not currently reopenable")?;
    let lines = line_starts(&source);
    let declaration = declaration_span(selected_path, &source, name)?;
    let documents = prep.documents()?;
    let document = documents
        .get(selected_path)
        .ok_or("selected declaration is outside prepared project")?;
    let mut definitions = document.occurrences.iter().filter_map(|row| {
        if row.symbol_roles & 1 == 0 {
            return None;
        }
        let parsed = scip::symbol::parse_symbol(&row.symbol).ok()?;
        let last = parsed.descriptors.last()?;
        if last.name != name || last.suffix.enum_value().ok()? != Suffix::Method {
            return None;
        }
        let (span, _) =
            occurrence_span(row, document, &source, &lines, PREPARED_POSITION_ENCODING)?;
        (span.start >= declaration.start
            && span.end <= declaration.end
            && source.get(span.clone()) == Some(name))
        .then_some((row.symbol.as_str(), span))
    });
    let (symbol, span) = definitions
        .next()
        .ok_or("selected declaration has no compiler binding")?;
    if definitions.next().is_some() {
        return Err("selected declaration has multiple compiler bindings");
    }
    let selected_endpoint = local_import::endpoint_range(selected_path, &source, span)
        .ok_or("invalid prepared declaration coordinates")?;
    let mut rows = BTreeMap::new();
    let mut omitted = false;
    for (path, document) in documents {
        if !document.occurrences.iter().any(|row| row.symbol == symbol) {
            continue;
        }
        if path != selected_path
            && document
                .occurrences
                .iter()
                .any(|row| row.symbol == symbol && row.symbol_roles & 1 != 0)
        {
            return Err("compiler symbol is defined in multiple prepared files");
        }
        let Some(source) = prep.source(path) else {
            omitted = true;
            continue;
        };
        let lines = line_starts(&source);
        for row in &document.occurrences {
            if row.symbol != symbol {
                continue;
            }
            if row.symbol_roles & 1 != 0 {
                continue;
            }
            let Some((span, line)) =
                occurrence_span(row, document, &source, &lines, PREPARED_POSITION_ENCODING)
            else {
                omitted = true;
                continue;
            };
            if source.get(span.clone()) != Some(name) {
                omitted = true;
                continue;
            }
            rows.insert((path, span.start, span.end), line);
            if rows.len() > MAX_REFERENCES {
                rows.pop_last();
                omitted = true;
            }
        }
    }
    prep.confirm_current()?;
    let references = rows
        .into_iter()
        .map(|((path, start, end), line)| {
            json!({"kind":"compiler","site":{"path":path,"start_byte":start,"end_byte":end,
            "start_line":line,"end_line":line,"excerpt":name}})
        })
        .collect::<Vec<_>>();
    Ok(
        json!({"status":"resolved","coverage":if omitted || !prep.compilation_succeeded {"partial"} else {"prepared"},
        "preparation":{"project":prep.project,"build_context":prep.image},
        "source":selected_endpoint,"reference_count":references.len(),"references":references,
        "references_omitted":omitted}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use scip::types::{Metadata, ToolInfo};

    fn occurrence(symbol: &str, text: &str, definition: bool) -> Occurrence {
        let byte = text.find("M()").unwrap();
        let column = text[..byte].encode_utf16().count() as i32;
        Occurrence {
            range: vec![0, column, column + 1],
            symbol: symbol.into(),
            symbol_roles: i32::from(definition),
            ..Default::default()
        }
    }

    #[test]
    fn current_compiler_reference_requires_exact_snapshot_and_utf16_bytes() {
        let area = std::env::temp_dir().join(format!(
            "astrograph-compiler-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let root = area.join("checkout");
        fs::create_dir_all(&root).unwrap();
        let root = root.canonicalize().unwrap();
        let long_line = format!(
            "/*{}*/ new Catalog().M();\n",
            " ".repeat(search::MAX_EXCERPT)
        );
        let samples = [
            ("Catalog.cs", "class Catalog { public void M() {} }\r\n"),
            ("Program.cs", "/* 🍐 */ new Catalog().M();\r\n"),
            ("Fixture.csproj", "<Project/>"),
            ("Directory.Build.props", "<Project/>"),
            ("Ignored.cs", "new Catalog().M();\n"),
            ("Long.cs", long_line.as_str()),
            (".ignore", "Ignored.cs\n"),
        ];
        let files = samples
            .iter()
            .map(|(path, source)| {
                fs::write(root.join(path), source).unwrap();
                json!({"path":path,"blake3":blake3::hash(source.as_bytes()).to_hex().as_str()})
            })
            .collect::<Vec<_>>();
        let name = "scip-dotnet nuget . . Catalog#M().";
        let index = Index {
            metadata: protobuf::MessageField::some(Metadata {
                project_root: "file:///work".into(),
                tool_info: protobuf::MessageField::some(ToolInfo {
                    name: "scip-dotnet".into(),
                    ..Default::default()
                }),
                ..Default::default()
            }),
            documents: vec![
                Document {
                    relative_path: "Catalog.cs".into(),
                    occurrences: vec![occurrence(name, samples[0].1, true)],
                    ..Default::default()
                },
                Document {
                    relative_path: "Program.cs".into(),
                    occurrences: vec![occurrence(name, samples[1].1, false)],
                    ..Default::default()
                },
                Document {
                    relative_path: "Ignored.cs".into(),
                    occurrences: vec![occurrence(name, samples[4].1, false)],
                    ..Default::default()
                },
                Document {
                    relative_path: "Long.cs".into(),
                    occurrences: vec![occurrence(name, &long_line, false)],
                    ..Default::default()
                },
                Document {
                    relative_path: "obj/Generated.cs".into(),
                    ..Default::default()
                },
            ],
            ..Default::default()
        };
        let external = root.parent().unwrap().join("project.props");
        fs::write(&external, "<Project/>").unwrap();
        let scip = index.write_to_bytes().unwrap();
        fs::write(area.join("project.scip"), &scip).unwrap();
        let record = json!({"version":1,"checkout":root,"project":"Fixture.csproj",
            "scip":"project.scip","artifact_blake3":blake3::hash(&scip).to_hex().as_str(),
            "complete":true,"compilation_succeeded":true,"producer":"scip-dotnet@0.2.14",
            "build_context":{"image":format!("sha256:{}","1".repeat(64)),"network":"none",
                "mounts":0,"privileged":false,"workdir":"/work"},
            "position_encoding":"utf16","source_files":files,
            "build_inputs":[{"path":external,"blake3":blake3::hash(b"<Project/>").to_hex().as_str()}]});
        let prep = area.join("prepared.json");
        fs::write(&prep, record.to_string()).unwrap();
        let lookup = || super::lookup(&root, "Catalog.cs::M#function", prep.to_str().unwrap());
        let current = lookup();
        let site = &current["references"][0]["site"];
        assert_eq!(site["path"], "Program.cs", "{current}");
        assert_eq!(site["start_byte"], samples[1].1.find("M()").unwrap());
        assert_eq!(site["excerpt"], "M");
        assert_eq!(current["reference_count"], 1);
        assert_eq!(current["coverage"], "partial");
        assert_eq!(current["references_omitted"], true);
        let mut mounted = record.clone();
        mounted["build_context"]["mounts"] = 1.into();
        fs::write(&prep, mounted.to_string()).unwrap();
        assert_eq!(
            lookup()["reason"],
            "preparation context is incomplete or unsupported"
        );
        let mut wrong_root = record.clone();
        wrong_root["build_context"]["workdir"] = "/another-project".into();
        fs::write(&prep, wrong_root.to_string()).unwrap();
        assert_eq!(
            lookup()["reason"],
            "SCIP root does not match the sealed build context"
        );
        fs::write(&prep, record.to_string()).unwrap();
        fs::write(root.join("New.cs"), "").unwrap();
        assert_eq!(lookup()["reason"], "prepared source membership is stale");
        fs::remove_file(root.join("New.cs")).unwrap();
        fs::write(root.join("Directory.Build.props"), "<Project />").unwrap();
        assert_eq!(lookup()["reason"], "prepared source input is stale");
        fs::write(root.join("Directory.Build.props"), "<Project/>").unwrap();
        let before = stamp(&external).unwrap();
        fs::write(&external, "<Project >").unwrap();
        assert!(!unchanged(&before, &stamp(&external).unwrap()));
        assert_eq!(lookup()["reason"], "prepared external build input is stale");
        fs::remove_dir_all(area).unwrap();
    }
}
