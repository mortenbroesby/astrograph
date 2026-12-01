# Read-only controller diagnostics

These inputs apply to the diagnostics slice of [engineering coordination](specs/engineering-coordination/spec.md#requirement-read-only-controller-guidance).

A selection diagnosis uses the same approval, dependency, outcome and conflict rules as the trusted selector. It can identify an eligible task, give the specific blocker for an ineligible task, and report the blocking owner and candidate or base when available. Integrated and abandoned tasks remain distinguishable. A snapshot is advisory and does not reserve anything.

A resume diagnosis accepts the current or explicitly identified claim and reports why it is waiting, what evidence is missing, and who can take the next valid action. It distinguishes a live attempt, an interrupted or unknown process, and an exhausted role budget. For a merged PR it suggests integration only when the exact candidate, existing verifier receipt and CI evidence meet the trusted integration checks. A moved or wrong candidate, unavailable remote data, or mismatched review must remain visible. An action requiring owner authorization continues to require that authorization.

The diagnostic operation leaves claims, attempts, Git refs and worktree contents and remote PRs untouched. In a clone with no claim registry it must not create one. Exercise the decisions through disposable positive and negative replays and compare them with trusted action checks under the same evidence. Record any simulated operator interventions and verifier launches in the change checklist.
