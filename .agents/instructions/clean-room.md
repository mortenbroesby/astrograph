# Clean-room development

## What can I look at?

**Study the product from the outside.** For example, give an installed
tool a repository you wrote, edit a method and ask for it again. You can
check the returned bytes against your file. If the tool returns the old
method, you have evidence of a stale answer. You still don't know why.

| Use | Leave out |
| --- | --- |
| Published specifications, public documentation, papers and permitted conformance cases | Another implementation's source, private tests, bundled files and internal data |
| Your own or permitted inputs, documented commands and visible results | Reading the other tool's index, tracing its process, inspecting traffic or decompiling it |
| Your own account of what happened, with enough detail to repeat it | Copied interfaces, code, assets, raw captures and guesses presented as findings |

This is the default for independent implementation. It applies through the
shell, editor and other agents too. The rule cannot restrict their permissions.
Give each session only the access it needs. If a step would require looking
inside the other product, leave that question open and record why. If you
already saw excluded material, keep it out of the handoff and use a fresh
implementation session with only the permitted evidence.

The boundary applies to the product under study. You can inspect Astrograph
and the authorized test checkout. Permission to index a checkout locally
doesn't grant permission to publish its source, excerpts, caches or transcripts.

## What do I pass on?

For proprietary products, use [separate observer and implementer sessions](#observing-a-proprietary-product) from the start.
Record the question, product version, permitted inputs, action, result and
remaining unknowns in the existing task. Link the public reference and a
reproducible check. Write the requirement in the developer's words. Keep
the raw evidence private and exclude secrets and personal data. Use the
[definition of done](../../specs/implementation/benchmarks.md#when-is-a-behavior-verified)
to decide which claims the evidence supports.

For example, “In the [Parcel check](../../benchmarks/comparators/parcel-refresh.md),
jCodeMunch 1.108.501 returned the previous body after incremental indexing
when we made a same-size edit and restored the timestamp. For Astrograph, require the current
body or an explicit refusal. The cause is unknown.” A refusal protects the
developer from stale evidence but leaves the retrieval unfinished.

## Implementing behavior

Cite the edition and relevant sections of your public sources in the design or PR so a reviewer can reproduce the decision. Keep remembered proprietary internals out of the design. Write original code, labels, translations, examples and visuals. Choose or draw assets independently of reference screenshots.

Continue to evaluate established libraries as dependencies under the repository’s normal dependency review. In clean-room work, keep GPL, LGPL and AGPL implementation source outside the research and implementation inputs. A separately invoked tool can generate an eligible fixture or check output. Keep that tool outside the linked or distributed product for this workflow.

## Observing a proprietary product

Use separate observer and implementer sessions. The observer runs the product with generated or contributor-owned inputs and describes user actions and visible results. Limit any necessary capture to the app window with those inputs. Keep accounts, recent files, personal documents and the rest of the desktop out of view. Leave the installation, bundled resources, process memory and network traffic uninspected. Tracing, debugging and decompilation are outside the observer role.

Keep captures and raw observation notes in private, untracked storage. Pass the implementer a sanitized behavior specification. The implementer works from that specification and public sources without operating the proprietary app or reading its installation. Seek a specific owner decision before comparing numerical measurements of proprietary outputs or fitting implementation parameters to those outputs. This applies to that kind of reverse engineering. Ordinary measurements of Astrograph itself follow the benchmark protocol.

## Assets, fixtures and evidence

Prefer a tiny original fixture that reproduces the behavior. For generated material, keep the generator and identify its inputs. For a contributor-made file, establish ownership, permission for its intended use, and the origin of embedded material. A licensed human contributor may run a script that drives a proprietary app to make a fixture they own. Reserve that script for the contributor. For upstream material, use the original publisher, pin the revision or release, and check the license and attribution requirements. Apply the same checks to fonts, screenshots, demo media, embedded bytes and data fetched at build time. Proprietary samples, presets, templates, stock media and traced or recolored copies are unsuitable, including as placeholders.

Record provenance in the same change, next to the fixture or in the existing corpus manifest or attribution record. Identify the path, creator or generator, original source and version, license or permission, and any transformation. Preserve required license texts and notices. For fetched files record a digest or immutable Git object identity and verify it on retrieval. When use is permitted but redistribution is restricted, commit the manifest and arrange authorized local retrieval. A public URL or a hash alone does not establish permission.

For example, a linked-worktree benchmark may record the upstream commit, paths and blob IDs while keeping the source checkout local. Separately check what its expected excerpts, test logs and PR attachments would disclose. Use generated or permitted material in public screenshots and recordings, and check filenames and metadata for personal information.

If origin or permission is unclear, leave the material out, substitute an original example, or ask the owner about the specific intended use. If material already landed, identify the affected fixture and derived outputs and correct them together. Handle sensitive content privately.

The outside-only boundary follows [Craft Anything’s clean-room description](https://github.com/storytold/craft-anything/blob/d7eb8884efb6ffda552cbd171697ef12753a65de/README.md#clean-room-or-deep). Astrograph has no switch to include internal material in an independent implementation. The provenance rules are adapted from [Craft’s clean-room standard](https://github.com/storytold/craft-contrib/blob/0f2dcc3308931aaeaf4869521ffaed69f1a2a051/standards/clean-room.md).
