## Context

The JS grammar uses field_definition with property. Typed grammars use public_field_definition with name. Both expose value. The existing declaration queries already collect methods and bindings on the checked tree.

## Goals / Non-Goals

Find direct handlers and distinguish duplicate names on all four dialects. Preserve existing JS outline ownership, exact name conventions, partial coverage and stale reads. Avoid evaluating expressions or inferring the type of a factory return.

## Decisions

Capture field candidates in the registered grammar queries. Walk transparent wrappers iteratively to the initializer and accept only direct arrows or function expressions, including generators. Reuse the binding predicate and method projection. Keep class fields distinct from method syntax until classification. The registered Tree-sitter queries and JS adapter already participate in cache identity. Adding another parser or whole-tree scan would repeat that work.

## Risks / Trade-offs

A descendant search can mistake a callback argument for a callable field. Test calls, object values and conditional expressions as exclusions. Use original byte ranges and nearest named class for duplicate handlers. A syntactic method row does not imply prototype dispatch.
