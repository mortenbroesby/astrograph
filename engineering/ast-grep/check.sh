#!/bin/sh
set -eu

if [ "$(ast-grep --version)" != 'ast-grep 0.51.4' ]; then
    echo 'Expected ast-grep 0.51.4. See engineering/ast-grep/README.md.' >&2
    exit 1
fi
config=engineering/ast-grep/sgconfig.yml
ast-grep test -c "$config" --skip-snapshot-tests
ast-grep scan -c "$config" src/direct_cli.rs engineering/ast-grep/fixtures/exception.rs
