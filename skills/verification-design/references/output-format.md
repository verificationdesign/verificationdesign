# Output format

The title, artifact and scope are followed by `## Result`. Provenance follows Result
and includes the corpus revision and tag, skill name and version, pinned hashes,
generator and verifier model families, and optional artifact identity with its revision,
file count and files.

## Result

The renderer builds Result from the validated record and pinned catalog titles. It
opens with a one-line excerpt of `plan.design`, the requirement count, and the apply,
reject and undecided pattern counts. It shows up to three requirement statements in
ID order and links to Verification requirements if more remain. The design excerpt,
each requirement statement and the illustrated unknown condition are bounded to 200
characters each. Excerpts collapse every run of whitespace to one space and strip ends;
if longer than the limit, they take the first `limit - 3` characters, cut at the last
space within that prefix when one exists (stripping trailing whitespace) or hard-cut
when none exists, and append ASCII `...`.

Open decisions and evidence limits shows counts for undecided patterns, unknown
verdicts and unavailable sources when present. Alongside the unknown verdict count,
it reports how many applied patterns have unknown conditions. One condition illustrates
the uncertainty, selected from undecided, applied and rejected patterns in that order.
Within a decision, catalog order governs, with `use_when` before `do_not_use_when`
on each card. If the selected judgment has a resolution, Result shows its date and
links to Not verified. When all three counts are zero, Result states that no open
decisions or evidence limits were recorded.

## Detailed sections

1. Design
2. Verification requirements
3. Assumptions
4. Measurements (when present)
5. Summary
6. Workflow characterization
7. Patterns applied
8. Patterns rejected
9. Not verified
10. Sources

Design renders `plan.design`, followed by `Source: <source>` when present.
Each requirement has a `### V1: <statement>` heading, its check paragraph, and
`Patterns: ` with reference-style card citations in requirement order, or `Patterns: none`.
Each applied entry has `Decision: apply` followed directly by `Serves: V1, V3`, listing
its requirement ids in id order.

Summary counts apply, reject, undecided and unknown verdicts, followed by `Requirements: N`; Operator decisions names
each undecided card and its unknown conditions. Recommended order appears when priority
is present. An undecided card with a resolution ends its Operator decisions bullet
with `Resolution recorded YYYY-MM-DD.` Self-review points use bullets. Instantiation
follows Determinism move.

In Not verified only, after unknown-condition bullets and before any Determinism move
or Instantiation, render `Resolution (YYYY-MM-DD): <observation> Evidence: <evidence>`
when present, appending ` Measurement: <id>` when measurement is a string. The Decision
line is unchanged.

Evidence labels apply to sound and defect entries and holding or not-holding conditions.
Reason labels apply to not-checked, not-applicable, insufficient-evidence, out-of-scope
and unknown verdicts. Do not double a final full stop. Assumptions are bullets as
`topic: statement`; each measurement bullet begins with its id and includes every field
except the command, which follows the bullet in a fenced `text` block.
Unavailable-source objects render as fenced JSON under `### Unavailable sources`.

Use reference-style card citations `[Title][slug] ([pinned source][slug-src])`.
Checklist Principles citations become `[Principles][pN]` without changing the record.
Sources always opens with the corpus revision line and a Principles line naming the
human page and its pinned source, then each used card and principle-anchor definition once; the header also retains its revision and tag. Output is deterministic
and byte-stable. Validation checks structure, not substantive truth.
