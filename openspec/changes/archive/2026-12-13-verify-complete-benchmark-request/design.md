# Design

## Context

The [stopped trial](../../../../benchmarks/zustand-heldout/focused-tool-offer/results.md) verified the combined tool offer and examined the wrapper after dispatch. The older checks accepted a matching question with altered developer content or text appended after the environment frame. The preflight needs evidence from the first request at the client transport boundary and from effective conditions outside that request.

## Goals / Non-Goals

Prove one bounded Codex CLI configuration with a disposable source fixture and a gated reservation path exercised only with disposable state. Establish a precondition for future scored launchers to adopt. Keep later agent responses, grounded grading and cross-client coverage in their own contracts.

## Decisions

1. **Freeze the expected inputs independently.** Use the existing benchmark freeze and native capture conventions. Review and pin the expected complete first-request envelope, stock client build and resolved runtime, tool schema placement, source checkout revision and byte manifest, permissions, budgets and treatment before capturing the validating run. Derive the expectation from the selected inputs and documented client behavior, or independently inspect and approve a separate reference capture before validation. A validating run must never supply or update its own expectation. Record the expectation identity and reviewer provenance.
2. **Capture where the client sends the request.** The coordinator runs the local capture and sandbox probes on the host because the implementation worker has no network access. The worker supplies the capture command and offline tests. Start a fresh stock Codex CLI using the ordinary arm configuration with a local-only model transport and credential-free fixture. Receive its actual first inference request on loopback and terminate before inference or tool execution. Keep the transport substitution explicit and limited to the endpoint and any required empty authentication setting. Require an effective configuration and bounded read-only isolation probe under the intended permissions. The assigned fixture must be readable, and a distinct sibling fixture and forbidden writes must be denied. Preserve the client sandbox while probing. A failure to establish effective isolation makes the preflight fail.
3. **Verify the complete envelope and effective launch.** Check all request fields and preserve the order, role, content and placement of input frames. Include the top-level instructions and schemas, schemas in additional tool frames and nested host tool definitions. Check runtime facts outside the wire request against the effective launch too. Allow only explicitly frozen substitutions for known transport or fixture-local values. Unknown request shapes and missing observations fail closed. Verify current source identity by checkout revision and content digest so an in-place edit is detectable with an unchanged Git head.
4. **Gate at reservation and bind the evidence.** Verify the receipt against the frozen slot and effective launch immediately before the first reservation, using the same launch descriptor and reservation boundary. A future scoring adapter must establish equivalence to the observed launch at that boundary, allowing the frozen loopback transport substitution. Demonstrate the gate with disposable state and do not route historical launchers through it. Keep raw captures local and use synthetic, shareable fixtures and a content-free verdict for independent replay.

## Risks / Trade-offs

- Client changes can alter the request shape or inject ambient instructions. Reject unexplained differences. A permissive environment prefix match or name-only tool inventory would admit the observed failure modes.
- A capture can pass while ordinary sandbox operations fail. Pair the capture with observed source access and denied sibling/write probes under the same effective permission profile. Preserve a clear failure if the platform cannot enforce it.
- A retained positive response can become stale. Bind it to the independently frozen expectation, slot and effective inputs, and challenge the reservation gate with changed inputs and missing or forged receipts.
