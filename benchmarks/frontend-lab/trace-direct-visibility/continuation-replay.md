# Shell continuation audit

The frozen assessor correctly required shell tools in the first provider request. Its later shell check also required the client to repeat those definitions on each follow-up request. The live captures show that Codex supplies the initial inventory and then links requests containing tool outputs to the preceding provider response. Those continuations carry no tool declarations.

The original freeze, programs, prompts, launch plans, captures, and grading criteria are retained. The separate `continuation_replay.py` entry point authenticates each inherited response ID against the immediately preceding response in the same trace. It permits an otherwise declaration-free shell request containing only tool outputs. The original validation still applies to initial requests, explicit tool declarations, and every available-arm request. In particular, discovery and Astrograph declarations in shell remain failures. No scored sessions were repeated. The replay was prepared while no answer grades were available.

Use the same arguments as `assess.py assess` with `continuation_replay.py` to replay the recorded protocol. The frozen assessor's uncorrected transport findings are also retained for traceability. The qualification criteria and quality judgments are identical across the two audit entry points.
