; Compiled schema checks; extraction uses the shared walker and rust.rs.
(function_item name: (identifier) @name) @definition.function
(struct_item name: (type_identifier) @name) @definition.struct
(enum_item name: (type_identifier) @name) @definition.enum
(impl_item type: [(type_identifier) (generic_type type: (type_identifier))] @owner
  body: (declaration_list))
(impl_item trait: (_) type: (_) body: (declaration_list))
