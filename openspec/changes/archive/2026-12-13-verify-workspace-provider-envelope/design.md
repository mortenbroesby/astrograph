# Design

## Context

[PR #699](https://github.com/mortenbroesby/astrograph/pull/699) preserved an exact failed request and a [field-by-field diagnostic](../../../../benchmarks/workspace-repair/pilot/verify_stop.py). A credential-free local provider named OpenAI reproduced the six message annotations. With WebSocket negotiation and terminal HTTP 400 responses the fallback also included the workspace. Neither probe had MCP attribution. A network-denied native diagnostic ended without a request.

## Goals / Non-Goals

Recover the complete first-request check for the workspace task. Preserve every existing isolation and grading requirement. Leave live dispatch and any claims about agent performance outside this change.

## Decisions

1. Reuse the stock loopback and existing [offer capture](../../../../benchmarks/workspace-repair/agent-offers/host_capture.py). Use fresh disposable paths and an empty home with no credentials. Restrict the model transport to its assigned loopback port as in #695. Verify the exact argv, clean environment, provider, destination, absence of authentication and native-to-wire request match. Reject unexpected providers or destinations. Retain the existing shell and adapter OS restrictions. Retain the native and wire evidence. A failed handshake or timing-dependent checkout field is an observation to validate. No model output is needed for this additional first-request check.
2. Keep the [original normalization](../../../../benchmarks/complete-request-preflight/compare.py) intact. Validate the additional fields before comparing every remaining field. Bind the six role and content-kind lists exactly, permit only the recorded base-instruction exception for time and turn, and check finite times within the run and turn identity on every other message. Check the workspace against the assigned checkout, exact revision and dirty state. Follow the [existing transport checks](../../../../benchmarks/frontend-lab/trace-held-out-controls/qualification_transport.py) without inheriting their five-frame layout.
3. Require the exact retained shell attribution. A custom provider that omits attribution cannot establish a live value. Record expected, observed and unknown fields separately for every arm. Never invent a value for an unobserved treatment. Keep any unsupported transition blocked. Preserve the published pilot matcher and verdict.
4. Reuse the pilot's retained raw request and trace hashes as a positive offline control. Inject wrong values at the comparison boundary so failures exercise the semantic checks even with recomputed transport hashes. Require the existing pilot replay to reject the same historical launch. Publish the exact remaining prerequisite for a fresh roster.

## Risks / Trade-offs

A comparator that drops the metadata wholesale can hide a changed skill, workspace, tool or attribution. Test each independently. First-request metadata can vary with startup timing. Treat absent required evidence as a failed check. Successful offline checks do not establish live parity for other arms.

The endpoint check covers model transport. It cannot prove whole-client network isolation. On the capture Mac a second nested Seatbelt profile refused to start even for `/usr/bin/true` (exit 71). Wrapping the client in another profile would prevent the scoped MCP adapters from starting. Preserve the adapter profiles and record this limit.
