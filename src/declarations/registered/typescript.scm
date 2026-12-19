(class name: (type_identifier) @name) @definition.continued_class
[(function_expression name: (identifier) @name) (generator_function name: (identifier) @name)] @definition.continued_function
(abstract_class_declaration name: (type_identifier) @name) @definition.class
(function_signature name: (identifier) @name) @definition.signature
(interface_declaration name: (type_identifier) @name) @definition.type
(type_alias_declaration name: (type_identifier) @name) @definition.type
(enum_declaration name: (identifier) @name) @definition.type
(method_signature name: [(property_identifier) (private_property_identifier) (string)] @name) @definition.method_signature
(abstract_method_signature name: [(property_identifier) (private_property_identifier) (string)] @name) @definition.abstract_method
(public_field_definition name: (property_identifier) @name value: (_)) @definition.field

; The TypeScript grammar exposes a using statement as an assignment or sequence.
(assignment_expression "using" left: (identifier) @name "=") @definition.using
(sequence_expression
  . [(assignment_expression "using") (await_expression (assignment_expression "using"))]
  (assignment_expression left: (identifier) @name "=") @definition.using)
