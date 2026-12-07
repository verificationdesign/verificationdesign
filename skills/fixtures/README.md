# Script fixtures

These fixtures exercise deterministic record validation, failure routing and rendering.
They do not establish the truth of agent judgments or replace blind host tests.

- `design-sound`: two applied cards, complete 20-card coverage, no unknowns, and rejections including one for absent applicability.
- `design-applicability-violation`: the explicitly declared cost exclusion rejects Comparator and a `design-contradiction` assumption records the conflicting workflow text; five negatives isolate exclusion, absent applicability, unknown exclusion, missing condition and reordered condition failures.
- `design-resolved`: Comparator applied; Executable Analog undecided at spec stage, with a later build resolution and four resolution negatives.
- `audit-known-defect`: one self-review defect under principle 2, routed via the failure map.
- `audit-requirement-conflict`: a self-approval requirement conflicts with principle 2; a separate missing receipt writer violates a stated acceptance criterion.
- `audit-missing-evidence`: unavailable deployed behavior stays insufficient-evidence; a sound claim without evidence fails.

Each directory contains a small raw artifact, a filled record and expected markdown.
Negative records have a sibling expected JSON file with `exit_code` and exact `rules`.
The checker validates all six positive records, compares all rendered bytes (routed and unrouted) and checks all thirty-four negatives.

Version 1.1.0 also covers assumptions, priority, measurements, unavailable sources,
instantiation, six audit statuses and unfilled scaffold rejection. Individual READMEs
name each new positive field and negative boundary.

Version 1.2.0 adds post-plan resolution and a referenced measurement to the undecided
Executable Analog in design-resolved, plus four resolution negatives
for an applied card, invalid date, unknown measurement id and extra key.

Version 1.3.0 adds `related_cards` on the audit-known-defect defect (Blind Oracle judged
applicable among four candidates), one negative for a related card outside the failure
map, and `kind` on every fixture measurement.

Design records require a `plan` with design prose and numbered checks serving applied patterns; four design-sound negatives cover a missing plan, an unserved applied card, a cited non-applied card, and a requirement id gap.

2026-09-27, with v1.6.1: `audit-requirement-conflict` adds a positive conflict and a requirement-basis defect, byte-compared routed and unrouted rendering, and two empty-evidence negatives. Two additional negatives reject one-demand conflict evidence and requirement-basis evidence without a location. This is script coverage; blind host tests on the new artifact have not run.
