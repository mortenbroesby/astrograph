## Context

On Intel macOS a short process yielded 2 voluntary switches, 21 involuntary switches, 432 minor faults and zero major faults. That was a capability check. The original release comparison and equal-binary control leave elapsed-time variation unexplained. [Evidence on #238](https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7256967629)

## Decisions

Reuse the existing wait4 result on Darwin and compatible hosts. Keep operating-system units as counts and preserve the same waited PID and lifetime boundaries as CPU and RSS. A disabled collector, absent field or historical record has unknown counters. Present observed zero distinctly. Old report summaries, positive grades and deliberate failures must replay exactly. Use an explicit version or capability discriminator for the added fields. Do not let a new counter change an old verdict.

Before collecting, pin a same-binary declaration workload and the host observation protocol. Use four or more balanced pairs with both collectors enabled. The experiment tests whether slower observations coincide with additional involuntary switches and similar CPU. Specify the interval used to identify the slower observation and any CPU comparison rule before scoring. Retain raw pairs and account for ties, missing fields, reversals and failed source grades. Interpret counters as process-lifetime values. No observation here assigns a switch to an individual request, infers disk bytes from faults, or establishes a causal scheduler delay.

## Verification

Replay each historical v1 report and the new study twice. Verify one actual child through the native collector, and exercise disabled collection, observed zero and an impossible counter. Keep elapsed time out of shared CI gates. A null counter cannot be imputed from adjacent trials. If host measurements do not support the hypothesis, record the negative outcome.
