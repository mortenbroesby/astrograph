(class_declaration name: (identifier) @name) @definition.class
(class_declaration
  name: (identifier) @owner
  body: (declaration_list
    (method_declaration name: (identifier) @name) @definition.method))
