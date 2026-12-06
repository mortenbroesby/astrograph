(function_definition name: (identifier) @name) @definition.function
(class_definition name: (identifier) @name) @definition.class
(class_definition
  name: (identifier) @owner
  body: (block [
    (function_definition name: (identifier) @name) @definition.method
    (decorated_definition
      definition: (function_definition name: (identifier) @name) @definition.method)
  ]))
