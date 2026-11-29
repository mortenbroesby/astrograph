# Clean-room development

Use this guide when learning behavior for an independent implementation, selecting benchmark inputs, or adding material to tests, releases or documentation. A developer may use Astrograph on their own checkout. Permission to index that checkout locally is separate from permission to publish its source, excerpts, cached results or transcripts.

## Implementing behavior

Work from published specifications, conformance suites, public documentation, papers and independently written descriptions of observable behavior. Cite the edition and relevant sections in the design or PR so a reviewer can reproduce the decision. For an independent implementation, keep other implementations’ source and remembered proprietary internals out of the design. Write original code, labels, translations, examples and visuals. Choose or draw assets independently of reference screenshots.

Continue to evaluate established libraries as dependencies under the repository’s normal dependency review. In clean-room work, keep GPL, LGPL and AGPL implementation source outside the research and implementation inputs. A separately invoked tool can generate an eligible fixture or check output. Keep that tool outside the linked or distributed product for this workflow.

## Observing a proprietary product

Use separate observer and implementer sessions. The observer runs the product with generated or contributor-owned inputs and describes user actions and visible results. Limit any necessary capture to the app window with those inputs. Keep accounts, recent files, personal documents and the rest of the desktop out of view. Leave the installation, bundled resources, process memory and network traffic uninspected. Tracing, debugging and decompilation are outside the observer role.

Keep captures and raw observation notes in private, untracked storage. Pass the implementer a sanitized behavior specification. The implementer works from that specification and public sources without operating the proprietary app or reading its installation. Seek a specific owner decision before comparing numerical measurements of proprietary outputs or fitting implementation parameters to those outputs. This applies to that kind of reverse engineering. Ordinary measurements of Astrograph itself follow the benchmark protocol.

## Assets, fixtures and evidence

Prefer a tiny original fixture that reproduces the behavior. For generated material, keep the generator and identify its inputs. For a contributor-made file, establish ownership, permission for its intended use, and the origin of embedded material. A licensed human contributor may run a script that drives a proprietary app to make a fixture they own. Reserve that script for the contributor. For upstream material, use the original publisher, pin the revision or release, and check the license and attribution requirements. Apply the same checks to fonts, screenshots, demo media, embedded bytes and data fetched at build time. Proprietary samples, presets, templates, stock media and traced or recolored copies are unsuitable, including as placeholders.

Record provenance in the same change, next to the fixture or in the existing corpus manifest or attribution record. Identify the path, creator or generator, original source and version, license or permission, and any transformation. Preserve required license texts and notices. For fetched files record a digest or immutable Git object identity and verify it on retrieval. When use is permitted but redistribution is restricted, commit the manifest and arrange authorized local retrieval. A public URL or a hash alone does not establish permission.

For example, a linked-worktree benchmark may record the upstream commit, paths and blob IDs while keeping the source checkout local. Separately check what its expected excerpts, test logs and PR attachments would disclose. Use generated or permitted material in public screenshots and recordings, and check filenames and metadata for personal information.

If origin or permission is unclear, leave the material out, substitute an original example, or ask the owner about the specific intended use. If material already landed, identify the affected fixture and derived outputs and correct them together. Handle sensitive content privately.

Adapted for Astrograph from [Craft’s clean-room standard](https://github.com/storytold/craft-contrib/blob/0f2dcc3308931aaeaf4869521ffaed69f1a2a051/standards/clean-room.md).
