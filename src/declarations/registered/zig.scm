; Schema checks compiled once by the lazy provider. Production extraction uses
; the resolved traversal rules in zig.rs, not a second capture pass.
(function_declaration name: (identifier) @name) @definition.function
(variable_declaration (identifier) @name
  (expression (type_expression [
    (struct_declaration)
    (enum_declaration)
    (union_declaration)
  ]))) @definition.container
