## Context

The comparator capture retains original command streams, SigMap context files and bounded source reads. The existing grader authenticates the transcript, source blobs, workflow order and oracle spans. Both accepted capture files predate this contract. Neither contains a provider interaction.

## Decision

Use 512, 2,048 and 8,192 portable tokens plus an unlimited reference. Freeze exact payload selection and ordering before calculating any curve. Use the existing pinned tiktoken o200k_base identity and ordinary-text encoding. Define a whole-response delivery boundary: charge every selected response in order and credit newly established labels only after the complete response fits. Include duplicate responses in cost. A zero-byte response costs zero portable content tokens. Keep stderr, setup output, failures, arguments and any unavailable measurements explicit in the boundary description; do not label reconstructed content a real agent transcript. Preserve misses in the task denominator.

Reuse the original replay to validate raw evidence and attribute distinct labels at each response. Verify the full-budget recovered labels agree with the original grader. An evaluator should be able to determine which complete response first establishes a fact and whether a subsequent response repeats it. Preserve the original captures and oracles bit-for-bit. Avoid paid runs, a new tokenizer, product changes and a new comparison between separately timed runs.

## Reversal criteria

A cheaper curve with worse source coverage, or a curve which drops a failed event, is insufficient evidence for changing retrieval behavior. Reject reports when the tokenizer identity, capture, ordering or source spans cannot be authenticated. Repeat under an actual agent before drawing conclusions about tokens per grounded answer.
