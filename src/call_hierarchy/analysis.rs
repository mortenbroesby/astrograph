use super::exclusions::{Probe, Session};
use super::reexports::Hops;
use super::structure::{Demand, Facts};
use super::{
    Caller, Edge, File, Function, Reference, ScanBudget, Target, import_path, source_extension,
};
use crate::source_range::ByteSpan;
use crate::{
    declarations::{self, Dialect},
    local_import::{
        self,
        use_site::{
            BindingIndex, assignment_target, identifier_name, nodes, pattern_leaves,
            wrapped_expression,
        },
    },
};
use std::{
    collections::{HashMap, HashSet},
    path::{Path, PathBuf},
    rc::Rc,
};
use tree_sitter::Node;

fn span(node: Node<'_>) -> ByteSpan {
    ByteSpan::new(node.start_byte() as u32, node.end_byte() as u32)
}

pub(super) fn token(node: Node<'_>, kind: &str) -> bool {
    node.children(&mut node.walk())
        .any(|child| !child.is_named() && child.kind() == kind)
}

fn kind(node: Node<'_>, expected: &str) -> bool {
    node.child_by_field_name("kind")
        .is_some_and(|kind| kind.kind() == expected)
}

pub(super) fn dynamic_scope(node: Node<'_>, source: &str) -> bool {
    if node.kind() == "with_statement" {
        return true;
    }
    if node.kind() != "call_expression" {
        return false;
    }
    let Some(mut callee) = node.child_by_field_name("function") else {
        return false;
    };
    while let Some(inner) = wrapped_expression(callee) {
        callee = inner;
    }
    callee.kind() == "identifier"
        && source
            .get(callee.byte_range())
            .and_then(identifier_name)
            .as_deref()
            == Some("eval")
}

fn has_directive(scope: Node<'_>, source: &str) -> bool {
    scope
        .named_children(&mut scope.walk())
        .filter(|child| !child.is_extra())
        .map_while(|statement| {
            (statement.kind() == "expression_statement")
                .then(|| statement.named_child(0))
                .flatten()
                .filter(|expression| expression.kind() == "string")
        })
        .any(|directive| {
            matches!(
                source.get(directive.byte_range()),
                Some("\"use strict\"" | "'use strict'")
            )
        })
}

// A sloppy function's simple parameters can share a mutable binding with a
// hoisted declaration of the same name through the mapped arguments object.
fn has_mapped_parameter(
    node: Node<'_>,
    strict: bool,
    name: &str,
    source: &str,
    index: &BindingIndex<'_, '_>,
    budget: &mut ScanBudget,
) -> Result<bool, &'static str> {
    if strict {
        return Ok(false);
    }
    let Some(body) = node
        .parent()
        .filter(|body| body.kind() == "statement_block")
    else {
        return Ok(false);
    };
    let Some(parent) = body.parent().filter(|parent| {
        matches!(
            parent.kind(),
            "function_declaration"
                | "function_expression"
                | "generator_function_declaration"
                | "generator_function"
        ) && parent.child_by_field_name("body") == Some(body)
    }) else {
        return Ok(false);
    };
    let Some(params) = parent.child_by_field_name("parameters") else {
        return Ok(false);
    };
    let mut matched = false;
    for param in params
        .named_children(&mut params.walk())
        .filter(|param| !param.is_extra())
    {
        budget.visit(1)?;
        let binding = if param.kind() == "required_parameter"
            && param.child_by_field_name("value").is_none()
        {
            param.child_by_field_name("pattern").unwrap_or(param)
        } else {
            param
        };
        if binding.kind() != "identifier" {
            return Ok(false);
        }
        matched |= index.name(binding).as_deref() == Some(name);
    }
    if !matched {
        return Ok(false);
    }
    for node in std::iter::successors(Some(body), Node::parent) {
        budget.visit(1)?;
        if matches!(node.kind(), "class_body" | "method_definition")
            || (node.kind() == "statement_block"
                && node
                    .parent()
                    .is_some_and(local_import::use_site::function_scope)
                && has_directive(node, source))
        {
            return Ok(false);
        }
    }
    Ok(true)
}

fn writes(
    tree_nodes: &[Node<'_>],
    index: &BindingIndex<'_, '_>,
    budget: &mut ScanBudget,
) -> Result<HashSet<usize>, &'static str> {
    let mut written = HashSet::new();
    for &node in tree_nodes {
        let initialized_var = match node.kind() {
            "variable_declarator"
                if node
                    .parent()
                    .is_some_and(|p| p.kind() == "variable_declaration")
                    && node.child_by_field_name("value").is_some() =>
            {
                node.child_by_field_name("name")
            }
            "for_in_statement" if kind(node, "var") => node.child_by_field_name("left"),
            _ => None,
        };
        let Some(mut target) = initialized_var.or_else(|| assignment_target(node)) else {
            continue;
        };
        while let Some(inner) = wrapped_expression(target) {
            target = inner;
        }
        for id in pattern_leaves(target) {
            let Some(name) = index.name(id) else { continue };
            budget.visit(1)?;
            let owner = if initialized_var.is_some() {
                index.declared_as(node, &name)
            } else {
                index.at(id, &name, || budget.visit(1))?
            };
            if let Some(owner) = owner {
                written.insert(owner.id());
            }
        }
    }
    Ok(written)
}

#[derive(Clone, Copy, PartialEq)]
pub(super) enum ImportMode {
    Live,
    // These are candidates only. Validate importer configuration before traversal.
    Impact,
    Snapshot,
}

struct SourceFile<'a> {
    root: &'a Path,
    path: &'a Path,
    eligible: &'a [PathBuf],
    source: &'a str,
    reference_name: Option<&'a str>,
    hops: Option<&'a Hops>,
    imports: ImportMode,
    consulted_resolution: bool,
}

struct ImportBindings<'a, 'tree, 'src> {
    index: &'a BindingIndex<'tree, 'src>,
    written: &'a HashSet<usize>,
    bindings: &'a mut HashMap<usize, Rc<Target>>,
}

fn add_import(
    node: Node<'_>,
    file: &mut SourceFile<'_>,
    output: Option<ImportBindings<'_, '_, '_>>,
    budget: &mut ScanBudget,
) -> Result<bool, &'static str> {
    if token(node, "type") {
        return Ok(true);
    }
    let Some(specifier) = node
        .child_by_field_name("source")
        .and_then(|token| file.source.get(token.byte_range()))
        .and_then(declarations::module_specifier)
    else {
        return Ok(true);
    };
    let workspace_import =
        budget.follow_packages && local_import::supported_package_subpath(&specifier);
    if !(specifier.starts_with("./") || specifier.starts_with("../") || workspace_import) {
        return Ok(true);
    }
    let named: Vec<_> = nodes(node)
        .filter(|child| child.kind() == "import_specifier" && !token(*child, "type"))
        .collect();
    // A named import of another exported name cannot identify the selected
    // declaration. Keep unrelated imports from using its configuration budget.
    // Workspace lookups already ignore imports without named values. For
    // relative imports, keep unsupported forms on the existing validation path.
    let selected = file.reference_name.or(budget.incoming_name.as_deref());
    let unrelated = selected.is_some_and(|selected| {
        named.iter().all(|binding| {
            binding
                .child_by_field_name("name")
                .filter(|name| workspace_import || name.kind() == "identifier")
                .and_then(|name| file.source.get(name.byte_range()).and_then(identifier_name))
                .map_or(workspace_import, |name| {
                    name != selected
                        && (workspace_import
                            || !file
                                .hops
                                .is_some_and(|hops| hops.candidate(file.path, &specifier, &name)))
                })
        })
    });
    // Relative hierarchy candidates still count toward directory and edge
    // limits. A different exported name cannot be published for this query,
    // so only matching candidates need an importer configuration decision.
    if unrelated && (workspace_import || (file.reference_name.is_some() && !named.is_empty())) {
        return Ok(true);
    }
    if named.is_empty() {
        return Ok(false);
    }
    // A configuration or resolver decision depends on more than these bytes.
    file.consulted_resolution = true;
    let mut snapshot_package = None;
    let (destination, package) = if file.imports == ImportMode::Snapshot {
        // Resolve package placement only if the selected entry calls this binding.
        let destination = if workspace_import {
            snapshot_package = Some(Rc::from(specifier.as_ref()));
            file.path.to_owned()
        } else {
            let Some(destination) = local_import::target_path(file.path, &specifier)
                .filter(|path| source_extension(path))
            else {
                return Ok(false);
            };
            destination
        };
        (destination, None)
    } else {
        if !unrelated
            && file.imports != ImportMode::Impact
            && !budget.config_allows(file.root, file.path)?
        {
            return Ok(false);
        }
        if workspace_import
            && (budget.package_imports == super::PACKAGE_IMPORT_LIMIT
                || budget
                    .impact_package_cutoff
                    .as_ref()
                    .is_some_and(|(path, offset)| {
                        (file.path, node.start_byte()) >= (path.as_path(), *offset)
                    }))
        {
            // Impact can still verify relative edges when workspace lookup is capped.
            if file.imports == ImportMode::Impact {
                return Ok(false);
            }
            return Err("caller analysis exceeds 64 local package imports");
        }
        budget.visit(file.eligible.len())?;
        if workspace_import {
            budget.package_imports += 1;
        }
        let Some((destination, unique, package)) =
            import_path(file.root, file.path, &specifier, file.eligible)
        else {
            return Ok(false);
        };
        if unique && !budget.unique_import(file.root, &destination)? {
            return Ok(false);
        }
        if let Some(package) = &package {
            budget.visit(package.manifest_source.len())?;
        }
        (destination, package)
    };
    let Some(ImportBindings {
        index,
        written,
        bindings,
    }) = output
    else {
        return Ok(true);
    };
    let destination: Rc<Path> = Rc::from(destination);
    for binding in named {
        let Some(original) = binding
            .child_by_field_name("name")
            .filter(|name| name.kind() == "identifier")
        else {
            continue;
        };
        let Some(name) = index.name(original).filter(|name| name.len() <= 1024) else {
            continue;
        };
        if !written.contains(&binding.id()) {
            let hop = file
                .hops
                .and_then(|hops| hops.get(&destination, &name))
                .filter(|hop| {
                    package.is_none()
                        && hop.path.as_ref() != file.path
                        && hop.module.as_ref() != file.path
                });
            bindings.insert(
                binding.id(),
                Rc::new(Target {
                    reexport: hop.map(|h| (Rc::clone(&h.module), h.span)),
                    path: Rc::clone(hop.map_or(&destination, |h| &h.path)),
                    name: hop.map_or_else(|| name.into_owned(), |h| h.name.clone()),
                    via_import: true,
                    top_level: false,
                    declaration: None,
                    import: Some(span(node)),
                    package: package.clone(),
                    snapshot_package: snapshot_package.clone(),
                }),
            );
        }
    }
    Ok(true)
}

fn reference_token(node: Node<'_>, index: &BindingIndex<'_, '_>) -> bool {
    matches!(
        node.kind(),
        "identifier" | "shorthand_property_identifier" | "shorthand_property_identifier_pattern"
    ) && !index.is_declaration(node)
        && node.parent().is_some_and(|parent| {
            if parent.kind() == "export_specifier" {
                // A re-export names a binding in the other module. Only the
                // original name in a local export can be a lexical read.
                return parent.child_by_field_name("name") == Some(node)
                    && parent
                        .parent()
                        .and_then(|clause| clause.parent())
                        .is_some_and(|stmt| stmt.child_by_field_name("source").is_none());
            }
            !matches!(
                parent.kind(),
                "import_specifier"
                    | "import_clause"
                    | "namespace_import"
                    | "jsx_opening_element"
                    | "jsx_closing_element"
                    | "jsx_self_closing_element"
            )
        })
}

fn propagate_aliases(
    tree_nodes: &[Node<'_>],
    index: &BindingIndex<'_, '_>,
    written: &HashSet<usize>,
    bindings: &mut HashMap<usize, Rc<Target>>,
    budget: &mut ScanBudget,
) -> Result<(), &'static str> {
    let mut aliases = Vec::new();
    for &node in tree_nodes {
        if node.kind() != "variable_declarator" || written.contains(&node.id()) {
            continue;
        }
        if node
            .parent()
            .is_none_or(|parent| parent.kind() != "lexical_declaration" || !kind(parent, "const"))
        {
            continue;
        }
        let Some(local) = node
            .child_by_field_name("name")
            .filter(|name| name.kind() == "identifier")
        else {
            continue;
        };
        let Some(value) = node
            .child_by_field_name("value")
            .filter(|value| value.kind() == "identifier")
        else {
            continue;
        };
        let (Some(local_name), Some(value_name)) = (index.name(local), index.name(value)) else {
            continue;
        };
        if index.declared_as(node, &local_name) != Some(node) {
            continue;
        }
        if let Some(owner) = index.at(value, &value_name, || budget.visit(1))? {
            aliases.push((node.id(), owner.id()));
        }
    }
    for _ in 0..32 {
        budget.visit(tree_nodes.len())?;
        let before = bindings.len();
        for &(alias, owner) in &aliases {
            if let Some(target) = bindings.get(&owner).cloned() {
                bindings.insert(alias, target);
            }
        }
        if bindings.len() == before {
            break;
        }
    }
    Ok(())
}

enum Boundary {
    Named(Caller),
    Anonymous(ByteSpan),
}

fn caller(
    call: Node<'_>,
    source: &str,
    index: &BindingIndex<'_, '_>,
    budget: &mut ScanBudget,
) -> Result<Option<Boundary>, &'static str> {
    for node in std::iter::successors(call.parent(), Node::parent) {
        budget.visit(1)?;
        match node.kind() {
            "public_field_definition" | "field_definition"
                if !token(node, "static")
                    && node
                        .child_by_field_name("value")
                        .is_some_and(|value| value.byte_range().contains(&call.start_byte())) =>
            {
                return Ok(None);
            }
            "method_definition" => {
                if node.child_by_field_name("name").is_none_or(|name| {
                    name.kind() != "computed_property_name"
                        || !name.byte_range().contains(&call.start_byte())
                }) {
                    return Ok(None);
                }
            }
            "function_declaration"
            | "function_expression"
            | "generator_function_declaration"
            | "generator_function"
            | "arrow_function" => {
                let name = node
                    .child_by_field_name("name")
                    .and_then(|name| index.name(name))
                    .or_else(|| {
                        let parent = node.parent()?;
                        let binding = match parent.kind() {
                            "variable_declarator" => parent.child_by_field_name("name")?,
                            "assignment_expression" if node.kind() != "arrow_function" => {
                                parent.child_by_field_name("left")?
                            }
                            _ => return None,
                        };
                        source.get(binding.byte_range()).map(Into::into)
                    });
                return Ok(Some(match name {
                    Some(name) => Boundary::Named(Caller {
                        name: name.into_owned(),
                        span: span(node),
                    }),
                    None => Boundary::Anonymous(span(node)),
                }));
            }
            _ => {}
        }
    }
    Ok(None)
}

fn top_level_function(node: Node<'_>) -> bool {
    matches!(
        node.kind(),
        "function_declaration" | "generator_function_declaration"
    ) && node.parent().is_some_and(|parent| {
        parent.kind() == "program"
            || (parent.kind() == "export_statement"
                && parent
                    .parent()
                    .is_some_and(|outer| outer.kind() == "program"))
    })
}

fn call_role(call: Node<'_>) -> &'static str {
    let Some(parent) = call.parent() else {
        return "unsupported";
    };
    let Some(block) = parent
        .parent()
        .filter(|node| node.kind() == "statement_block")
    else {
        return "unsupported";
    };
    let Some(function) = block.parent().filter(|node| {
        matches!(
            node.kind(),
            "function_declaration" | "generator_function_declaration"
        )
    }) else {
        return "unsupported";
    };
    if !top_level_function(function) || parent.named_child(0) != Some(call) {
        return "unsupported";
    }
    match parent.kind() {
        "return_statement" => "return",
        "expression_statement" => "statement",
        _ => "unsupported",
    }
}

pub(super) fn analyze_snapshot(
    root: &Path,
    path: &Path,
    source: String,
) -> Result<Option<File>, &'static str> {
    let mut budget = ScanBudget::new();
    budget.follow_packages = true;
    analyze_snapshot_with_budget(root, path, source, &mut budget)
}

pub(super) fn analyze_snapshot_with_budget(
    root: &Path,
    path: &Path,
    source: String,
    budget: &mut ScanBudget,
) -> Result<Option<File>, &'static str> {
    let result = analyze(
        root,
        path,
        &[],
        source,
        budget,
        Demand::Calls,
        ImportMode::Snapshot,
    )?;
    match budget.stopped {
        Some(reason) => Err(reason),
        None => Ok(result),
    }
}

pub(super) fn analyze(
    root: &Path,
    path: &Path,
    paths: &[PathBuf],
    source: String,
    budget: &mut ScanBudget,
    demand: Demand<'_>,
    imports: ImportMode,
) -> Result<Option<File>, &'static str> {
    scan(
        root,
        path,
        paths,
        (source, None),
        budget,
        (demand, imports),
        None,
    )
}

pub(super) fn scan(
    root: &Path,
    path: &Path,
    paths: &[PathBuf],
    (source, checked): (String, Option<tree_sitter::Tree>),
    budget: &mut ScanBudget,
    (demand, imports): (Demand<'_>, ImportMode),
    session: Option<&mut Session>,
) -> Result<Option<File>, &'static str> {
    let reference_selection = match demand {
        Demand::References(path, name, hops) => Some((path, name, hops)),
        _ => None,
    };
    let Some(dialect) = Dialect::from_path(path) else {
        return Ok(None);
    };
    let admission = match (session, reference_selection) {
        (Some(cache), Some((target, name, hops)))
            if target != path && hops.is_empty() && imports == ImportMode::Live =>
        {
            match cache.probe(dialect, &source, name, budget) {
                Probe::Hit(unresolved_imports) => {
                    return Ok(Some(File {
                        deferred: false,
                        source,
                        functions: Vec::new(),
                        edges: Vec::new(),
                        references: Vec::new(),
                        unresolved_imports,
                    }));
                }
                Probe::Miss(slot) => Some(slot),
                Probe::Bypass => None,
            }
        }
        _ => None,
    };
    let Some(tree) = checked.or_else(|| declarations::parse_javascript(&source, dialect)) else {
        return Ok(None);
    };
    let root_node = tree.root_node();
    let tree_nodes: Vec<_> = nodes(root_node)
        .filter(|node| node.is_named() && !node.is_extra())
        .collect();
    budget.visit(tree_nodes.len())?;
    let mut facts = Facts::default();
    for &node in &tree_nodes {
        if !facts.observe(node, &source) {
            return Ok(None);
        }
    }
    let conflicts =
        if (reference_selection.is_some() || imports == ImportMode::Impact) && facts.exports {
            super::reexports::conflicts(root_node, &source)
        } else {
            HashSet::new()
        };
    let mut unresolved_imports = usize::from(!conflicts.is_empty());
    let mut source_file = SourceFile {
        consulted_resolution: false,
        root,
        path,
        eligible: paths,
        source: &source,
        reference_name: reference_selection.map(|(_, name, _)| name),
        hops: reference_selection.map(|(_, _, hops)| hops),
        imports,
    };
    // Keep conflict and import accounting even when there can be no result.
    if !root_node.has_error() && !facts.needs_bindings(demand, path) {
        if facts.imports {
            budget.visit(tree_nodes.len())?;
            for &node in &tree_nodes {
                if node.kind() == "import_statement"
                    && !add_import(node, &mut source_file, None, budget)?
                {
                    unresolved_imports += 1;
                }
            }
        }
        if let Some(slot) = admission
            && !source_file.consulted_resolution
        {
            slot.finish(budget, unresolved_imports, &source, &tree_nodes);
        }
        return Ok(Some(File {
            deferred: false,
            source,
            functions: Vec::new(),
            edges: Vec::new(),
            references: Vec::new(),
            unresolved_imports,
        }));
    }
    let file_path: Rc<Path> = Rc::from(path);
    let index = BindingIndex::new(&tree_nodes, &source);
    budget.visit(tree_nodes.len())?;
    let written = writes(&tree_nodes, &index, budget)?;
    let module = dialect.is_module()
        || (!dialect.is_commonjs()
            && root_node
                .named_children(&mut root_node.walk())
                .any(|node| matches!(node.kind(), "import_statement" | "export_statement")));
    let strict = module || has_directive(root_node, &source);
    let mut bindings = HashMap::new();
    let mut functions = Vec::new();
    budget.visit(tree_nodes.len())?;
    for &node in &tree_nodes {
        if matches!(
            node.kind(),
            "function_declaration"
                | "function_expression"
                | "generator_function_declaration"
                | "generator_function"
        ) && let (Some(id), Some(_)) = (
            node.child_by_field_name("name"),
            node.child_by_field_name("body"),
        ) && let Some(raw) = source.get(id.byte_range())
            && let Some(name) = index.name(id)
        {
            let supported = index.declared_as(node, &name) == Some(node)
                && (reference_selection.is_some()
                    || (!written.contains(&node.id())
                        && !has_mapped_parameter(node, strict, &name, &source, &index, budget)?));
            let exported = supported
                && !conflicts.contains(name.as_ref())
                && node.parent().is_some_and(|parent| {
                    parent.kind() == "export_statement"
                        && !token(parent, "default")
                        && parent.parent() == Some(root_node)
                });
            if supported && name.len() <= 1024 {
                bindings.insert(
                    node.id(),
                    Rc::new(Target {
                        reexport: None,
                        path: Rc::clone(&file_path),
                        name: name.to_string(),
                        via_import: false,
                        top_level: top_level_function(node),
                        declaration: Some(span(node)),
                        import: None,
                        package: None,
                        snapshot_package: None,
                    }),
                );
            }
            functions.push(Function {
                spelling: span(id),
                decoded_name: (name.as_ref() != raw && name.len() <= 1024)
                    .then(|| name.into_owned()),
                span: span(node),
                exported,
                supported,
                top_level: top_level_function(node),
            });
        }
        if node.kind() == "import_statement"
            && !add_import(
                node,
                &mut source_file,
                Some(ImportBindings {
                    index: &index,
                    written: &written,
                    bindings: &mut bindings,
                }),
                budget,
            )?
        {
            unresolved_imports += 1;
        }
    }

    let mut references = Vec::new();
    let mut edges = Vec::new();
    if let Some((selected_path, selection_name, _)) = reference_selection {
        let selected_name = if path == selected_path {
            functions
                .iter()
                .find(|f| f.has_name(&source, selection_name))
                .and_then(|f| f.decoded_name.as_deref())
                .unwrap_or(selection_name)
        } else {
            selection_name
        };
        if bindings
            .values()
            .any(|target| target.path.as_ref() == selected_path && target.name == selected_name)
        {
            budget.visit(tree_nodes.len())?;
            for &node in &tree_nodes {
                if !reference_token(node, &index) {
                    continue;
                }
                let Some(name) = index.name(node) else {
                    continue;
                };
                let owner = match index.at(node, &name, || budget.visit(1)) {
                    Ok(owner) => owner,
                    Err(reason) => {
                        budget.stopped = Some(reason);
                        break;
                    }
                };
                let Some(target) = owner.and_then(|owner| bindings.get(&owner.id())) else {
                    continue;
                };
                if target.path.as_ref() != selected_path || target.name != selected_name {
                    continue;
                }
                if let Err(reason) = budget.retain_edge("") {
                    budget.stopped = Some(reason);
                    break;
                }
                references.push(Reference {
                    site: span(node),
                    target: Rc::clone(target),
                });
            }
        }
        references.sort_by_key(|reference| reference.site.start);
    } else if !matches!(demand, Demand::Destination) {
        budget.stopped = propagate_aliases(&tree_nodes, &index, &written, &mut bindings, budget)
            .and_then(|()| budget.visit(tree_nodes.len()))
            .err();
        for &node in &tree_nodes {
            if budget.stopped.is_some() {
                break;
            }
            if node.kind() != "call_expression"
                || node
                    .child_by_field_name("arguments")
                    .is_none_or(|args| args.kind() != "arguments")
                || node
                    .child_by_field_name("function")
                    .is_some_and(|callee| callee.kind() == "import")
            {
                continue;
            }
            let target = if let Some(callee) = node
                .child_by_field_name("function")
                .filter(|callee| callee.kind() == "identifier")
                && let Some(name) = index.name(callee)
            {
                match index.at(callee, &name, || budget.visit(1)) {
                    Ok(owner) => owner.and_then(|owner| bindings.get(&owner.id())),
                    Err(reason) => {
                        budget.stopped = Some(reason);
                        break;
                    }
                }
            } else {
                None
            };
            if target.is_none() && !matches!(demand, Demand::Calls) {
                continue;
            }
            let result = caller(node, &source, &index, budget).and_then(|found| {
                if let Some(Boundary::Named(caller)) = found {
                    budget.retain_edge(&caller.name)?;
                    edges.push(Edge {
                        caller,
                        call: span(node),
                        role: call_role(node),
                        target: target.map(Rc::clone),
                    });
                } else if let Some(Boundary::Anonymous(boundary)) = found
                    && let Some(target) = target
                    && (matches!(demand, Demand::Callers { .. }) || imports == ImportMode::Impact)
                {
                    if budget.callbacks.sites.len() >= budget.edges {
                        budget.callbacks.omitted = true;
                        return Ok(());
                    }
                    budget.callbacks.sites.push(super::callbacks::Site {
                        importer: Rc::clone(&file_path),
                        boundary,
                        call: span(node),
                        target: Rc::clone(target),
                    });
                }
                Ok(())
            });
            if let Err(reason) = result {
                budget.stopped = Some(reason);
                break;
            }
        }
    }
    if let Some(slot) = admission
        && !root_node.has_error()
        && !source_file.consulted_resolution
        && references.is_empty()
    {
        slot.finish(budget, unresolved_imports, &source, &tree_nodes);
    }
    Ok(Some(File {
        deferred: false,
        source,
        functions,
        edges,
        references,
        unresolved_imports,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn impact_import_accounting_has_an_exact_visit_bound() {
        let path = Path::new("unused.ts");
        let paths = [path.to_owned()];
        let source = "import { absent } from './missing'; export function value() { return 42; }";
        let tree =
            declarations::parse_javascript(source, Dialect::from_path(path).unwrap()).unwrap();
        let count = nodes(tree.root_node())
            .filter(|n| n.is_named() && !n.is_extra())
            .count();
        let analyze_at = |visits| {
            let mut budget = ScanBudget {
                visits: Some(visits),
                ..ScanBudget::new()
            };
            analyze(
                Path::new("."),
                path,
                &paths,
                source.into(),
                &mut budget,
                Demand::Imports,
                ImportMode::Impact,
            )
        };
        let limit = 2 * count + paths.len();
        let file = analyze_at(limit).unwrap().unwrap();
        assert_eq!(file.unresolved_imports, 1);
        assert!(file.edges.is_empty() && file.functions.is_empty());
        assert!(matches!(
            analyze_at(limit - 1),
            Err("caller analysis exceeds AST visit budget")
        ));
    }
}
