# Verify the named import used by a TypeScript call or JSX expression

## Supported source proof

Read one importer at the current checkout bytes through the registered checked TypeScript or TSX grammar. Identify exactly one named value import and one same-named plain identifier on the selected line. The identifier must be the callee of an ordinary call with arguments or the direct value of a JSX expression. A simple optional or generic identifier call can qualify. A property call, a tagged template and a callee wrapped by an expression do not establish this proof.

When checking whether another value binding can intervene, compare the selected identifier with binding positions from the pinned grammar. Treat property names, object keys, labels and type-only syntax as separate from runtime binding positions. Use the grammar and source together for contextual resource declarations and escaped names.

| Binding family | Evidence required |
| --- | --- |
| Parameters, catch bindings, single-parameter arrows | Check binding patterns and their function, method or catch scope. Evaluate parameter decorators and computed method keys in their own outer context. |
| Lexical locals, resource declarations and loop bindings | Check the containing block, switch body or loop. Destructuring follows the bound names, even before a later lexical declaration runs. |
| Hoisted `var` bindings | Check the function body or module scope, including a declaration in a nested block. Body declarations do not bind parameter initializers. |
| Named declarations, expressions and import forms | Separate outer declarations from names scoped to their own function or class expression. Check competing import bindings and value namespaces. |
| Ambiguous or unsupported binding contexts | Withhold the import relationship for merged namespace roots, enum initializers, dynamic scope, escaped or unclassifiable binding patterns, or multiple plausible uses. An unsupported or invalid parse produces the existing source diagnostic. |

## Independent evidence

Keep the four original and retargeted demo routes in [the pinned binding trial](../../../../benchmarks/declaration-trial/oxc-bindings.md). Check paths, source bytes, byte ranges and lines. Test direct and JSX controls with independent source labels for a same-named sibling, unrelated property, parameters, nested destructuring, block locals, hoisted `var` and catch bindings. Preserve the controls for computed method keys, parameter decorators, resources and reopened namespaces.

Challenge the source proof beyond the shipped fixtures. Verify both positive and negative outcomes on an additional grammar family, and include at least two unsupported cases from different families. Examples include escaped local names, a call inside an enum initializer, an unsupported loop resource declaration, or a call through a wrapper. Check the classification from the pinned grammar and the exact behavior through the public tool. A concrete false verified link, or a declaration family within the stated support boundary that the implementation demonstrably misses, fails acceptance. The evidence applies to this source proof and its checks.

In two linked checkouts with both servers running, verify a same-size import retarget on the edited checkout and the original source on the untouched checkout. Add a same-size edit that introduces a same-named parameter, restore the modification time and check that the formerly verified link disappears. Reopening the returned source must use the current checkout bytes. Keep destination eligibility, malformed input diagnostics, return/member behavior and frozen public protocol checks.
