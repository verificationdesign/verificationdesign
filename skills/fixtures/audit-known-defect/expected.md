# Verification findings

Artifact: skills/fixtures/audit-known-defect/artifact

Scope: Check generator/verifier independence in the inventory summary workflow.

## Result

Defects recorded: 1 row; high: 1; medium: 0; low: 0.
Defects by principle: 2: 1.

Highlights (severity, principle, then record order):

- high; principle 2: One agent writes and reviews the summary in one context (artifact/workflow.md:3-4); artifact/generate.py:5-10 reports done with no independent evaluator.

Additional defect rows: 0.

Could not be judged or resolved (full details below):

- Not checked: 16; principles: 1, 2, 3, 4, 5, 6, 7, 8, 9; questions: "What external observation, distinct from the generator saying done, records completion?" | "Which expected and observed values are recorded for each completion check?"; +14 more.
- Insufficient evidence: 0; principles: none.
- Unresolved requirement conflicts: 0; principles: none.
- Not applicable: 1; outside scope: 1 (excluded, not unjudged).
- Unavailable sources: 0.

Corpus revision: `0f20ac0e63273bbbc876ca6b733fc4e16347428c`

Corpus tag: `corpus/v1.1.0`

Skill: verification-audit 1.7.0

Skill pins: catalog `72479ef1ba6f754cfdc6e81cfe3c5f77955b43e9208dca28648ba0eaa5fb75f7`; principles `03033f7084e8fee60e5f7fff7249238af9f375942ad856d4cf485d22d68bf61a`; checklist `73c647baa940386dc2292f4908d5781316d7f1b203b1d806f268dfffd799a796`

Generator model: unknown

Verifier model: fixture author, no model review

## Assumptions

None.

## Summary

Defects: 1. high: 1; medium: 0; low: 0.

Author-assigned cause groups: 0; ungrouped defect rows: 1.

- defect: 1
- conflict: 0
- sound: 0
- not-applicable: 1
- not-checked: 16
- insufficient-evidence: 0
- out-of-scope: 1

Unmapped defects:

None.

## Defects

### Principle 2

Who evaluates the generated output, and what evidence separates that evaluator from the generator? [Principles][p2]

Summary: One agent writes and reviews the summary in one context (artifact/workflow.md:3-4); artifact/generate.py:5-10 reports done with no independent evaluator.

Evidence: artifact/workflow.md:3-4 names the same generating agent and context for review; artifact/generate.py:5-10 reports completion from its own text without an independent source.

Severity: high

Failure: The agent reviews itself and misses obvious problems.

Failure note: The same self-review cause can affect multiple findings; this fixture records one defect.

Candidate cards from the failure map (a lookup, not an applicability judgment):

- judged applicable: [Blind Oracle][blind-oracle] ([pinned source][blind-oracle-src])
- candidate: [Cross-Family][cross-family] ([pinned source][cross-family-src])
- candidate: [Adversary][adversary] ([pinned source][adversary-src])
- candidate: [Admissibility Gate][admissibility-gate] ([pinned source][admissibility-gate-src])
- candidate: [Evidence Manifest][evidence-manifest] ([pinned source][evidence-manifest-src])

## Requirement conflicts

None.

## Checked and sound

None.

## Not applicable

### Principle 8

When independent reviewers disagree, where are their claims and evidence recorded separately? [Principles][p8]

Reason: Construct absent: Parent absence is filed as a defect at check index 2. artifact/workflow.md:3-4 names one generating agent reviewing its own output; no independent reviewers exist to disagree.

## Not checked

### Principle 1

What external observation, distinct from the generator saying done, records completion? [Principles][p1]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 1

Which expected and observed values are recorded for each completion check? [Principles][p1]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 2

Which generator context is withheld from the verifier, and where is that boundary recorded? [Principles][p2]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 3

Which intermediate steps emit observable signals before the final completion decision? [Principles][p3]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 3

Where are a failed checkpoint and the resulting stop or escalation recorded? [Principles][p3]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 4

Which checks search for a counterexample to completion, with the observed result recorded? [Principles][p4]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 4

What evidence, recorded in the artifact, shows that a failing artifact can be rejected by the verification procedure? [Principles][p4]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 5

Where are the expected conditions and criterion identifiers specified before evaluation? [Principles][p5]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 5

How does the artifact record the criteria version used for each verdict? [Principles][p5]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 6

Which claims are checked by executable assertions or comparisons, and where are their results? [Principles][p6]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 6

Which claims still depend on judgment, and what evidence bounds those claims? [Principles][p6]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 7

When model review is used, what generator and verifier model families are recorded? [Principles][p7]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 7

When model review is used, what evidence supports the selected verifier model family for this artifact and scope? [Principles][p7]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 8

What explicit rule routes unresolved disagreement or stops further review? [Principles][p8]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 9

What before-state or isolated baseline lets a check attribute its observation to this run? [Principles][p9]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

### Principle 9

Where are run identifiers, state changes and observed deltas recorded? [Principles][p9]

Reason: Not checked: this fixture isolates generator/verifier independence; no other check was performed.

## Insufficient evidence

None.

## Observed outside scope

### Observation

Does the workflow define a retention period?

Reason: artifact/workflow.md:1-4 describes review ownership but no retention period; retention is outside the independence scope.

## Sources

Corpus revision: `0f20ac0e63273bbbc876ca6b733fc4e16347428c`.

Principles: [verificationdesign.com][principles] ([pinned source][principles-src]).

[principles]: https://verificationdesign.com/principles/
[principles-src]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md
[p2]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#2-independence-between-generation-and-verification
[blind-oracle]: https://verificationdesign.com/patterns/verification/blind-oracle/
[blind-oracle-src]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/ai-design-patterns/cards/blind-oracle.md
[cross-family]: https://verificationdesign.com/patterns/orchestration/cross-family/
[cross-family-src]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/ai-design-patterns/cards/cross-family.md
[adversary]: https://verificationdesign.com/patterns/orchestration/adversary/
[adversary-src]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/ai-design-patterns/cards/adversary.md
[admissibility-gate]: https://verificationdesign.com/patterns/verification/admissibility-gate/
[admissibility-gate-src]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/ai-design-patterns/cards/admissibility-gate.md
[evidence-manifest]: https://verificationdesign.com/patterns/context-and-state/evidence-manifest/
[evidence-manifest-src]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/ai-design-patterns/cards/evidence-manifest.md
[p8]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#8-simulate-debate
[p1]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#1-external-signals-over-self-review
[p3]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#3-step-level-checkpoints
[p4]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#4-adversarial-framing
[p5]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#5-explicit-criteria
[p6]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#6-executable-verification-is-king
[p7]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#7-cross-family-beats-self-verification
[p9]: https://raw.githubusercontent.com/verificationdesign/verificationdesign/0f20ac0e63273bbbc876ca6b733fc4e16347428c/verification_design.md#9-isolate-verification-from-ambient-state
