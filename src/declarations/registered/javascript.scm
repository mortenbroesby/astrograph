(function_declaration name: (identifier) @name) @definition.function
(generator_function_declaration name: (identifier) @name) @definition.function
(variable_declarator name: (identifier) @name) @definition.binding
(class_declaration name: (_) @name) @definition.class
(method_definition name: [(property_identifier) (private_property_identifier) (string)] @name) @definition.method
