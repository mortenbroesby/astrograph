use oxc_ast::AstKind;
use oxc_span::{GetSpan, SourceType};
fn main() {
    let source = std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    let arena = oxc_allocator::Allocator::default();
    let parse = oxc_parser::Parser::new(&arena, &source, SourceType::cjs()).parse();
    assert!(parse.errors.is_empty());
    let analysis = oxc_semantic::SemanticBuilder::new().build(&parse.program);
    assert!(analysis.errors.is_empty());
    let semantic = analysis.semantic;
    let nodes = semantic.nodes();
    let target = nodes
        .iter()
        .find_map(|node| match node.kind() {
            AstKind::Function(f) => {
                f.id.as_ref()
                    .filter(|id| id.name == "stringify")
                    .and_then(|id| id.symbol_id.get())
            }
            _ => None,
        })
        .unwrap();
    for node in nodes.iter() {
        let AstKind::IdentifierReference(id) = node.kind() else {
            continue;
        };
        let AstKind::CallExpression(call) = nodes.parent_kind(node.id()) else {
            continue;
        };
        if call.callee.span() == id.span
            && semantic
                .scoping()
                .get_reference(id.reference_id.get().unwrap())
                .symbol_id()
                == Some(target)
        {
            println!(
                "{}",
                1 + source[..id.span.start as usize]
                    .bytes()
                    .filter(|b| *b == b'\n')
                    .count()
            );
        }
    }
}
