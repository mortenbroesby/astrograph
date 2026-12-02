# Independent answer review

Review the shuffled `answers.json` packets with `source-labels.json` and the matching source fixtures. The packet names the control and source version so you can verify the active implementation. The arm assignments, slot map, launch metadata, tool calls and usage are withheld. Grade the supplied answers before opening any of those records.

For every packet, return the same `id`, `interaction`, `variant`, `answer_sha256`, `source_manifest_sha256` and `criteria_sha256`. Set `blind` and `independent_review` to `true` after reviewing the packet in this setting. Return these four booleans from source inspection.

- `factual_correctness` requires correct material claims. Ignore incidental wording that does not change the traced behavior.
- `active_source` requires the implementation actually imported by the component. An explanation may distinguish the inactive implementation if it identifies the current one correctly.
- `complete` requires every material fact listed for the question. Accept ordinary explanations in the agent's own words. Use the material facts for the named control and source version. Follow the active binding from the control through the state update to the observable result.
- `citation_support` requires current source citations for each material fact. Judge what the cited lines establish. Accept accurate line references using the supported ordinary link or inline coordinate forms.

For each answer with at least one independently supported and cited material fact, supply `claim_byte_ranges`, a list of zero-based, end-exclusive UTF-8 byte intervals in the packet’s verbatim `final_text`. Each interval includes a substantive claim and its own citations. Supply `supporting_claim_indices`, mapping each frozen fact ID to the indices of the claims you verified actually support it. Use exact final prose including its whitespace. A paraphrase or reconstructed reference cannot supply evidence for the original answer. For a failed or incomplete answer, still identify the checked booleans and give a short `reason` describing the first missing or unsupported connection. For a partial answer, retain the ranges and indices for the facts it does establish. Use empty ranges and a blank claim map when the answer supplies no supported facts or is absent.
