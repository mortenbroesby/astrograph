# Astrograph

## Vision

Give coding agents a reliable way to navigate a local codebase. An agent should be able to ask where a symbol is defined and read the exact source behind the answer. The code stays on the developer’s machine.

## Rust reimplementation

1. **Find one function.** Start with named TypeScript functions. Given a name, a Rust executable returns each matching file, location, and source excerpt.
2. **Prove the agent workflow.** Connect the executable to Codex over MCP. Check its answers against the files, including duplicate names and source containing Unicode.
3. **Try it on a real repository.** Run the same lookup on Astrograph’s original implementation. Use what we learn to choose the next capability and how to distribute the executable.

The [original TypeScript implementation](https://github.com/mortenbroesby/astrograph/tree/main) is available for reference.

See the [specifications](specs/README.md) for the proposed lookup contract and architectural decisions.
