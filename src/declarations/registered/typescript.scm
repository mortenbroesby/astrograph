(abstract_class_declaration name: (type_identifier) @name) @definition.class
(function_signature name: (identifier) @name) @definition.signature
(interface_declaration name: (type_identifier) @name) @definition.type
(type_alias_declaration name: (type_identifier) @name) @definition.type
(enum_declaration name: (identifier) @name) @definition.type
(method_signature name: [(property_identifier) (private_property_identifier) (string)] @name) @definition.method_signature
(abstract_method_signature name: [(property_identifier) (private_property_identifier) (string)] @name) @definition.abstract_method
