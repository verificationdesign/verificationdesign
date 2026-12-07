# Output format

Opening: title, artifact and scope, then Result. Provenance follows Result: corpus
revision and tag, the skill name and version, its pinned hashes, the generator and
verifier model families, then optional Artifact identity with revision, file count
and files. Assumptions follows, then Measurements only when present, then Summary.

Section order:

1. Result
2. Assumptions
3. Measurements
4. Summary
5. Defects
6. Requirement conflicts
7. Checked and sound
8. Not applicable
9. Not checked
10. Insufficient evidence
11. Observed outside scope
12. Sources

Result is built from the validated record alone, with no prose beyond what that record
carries. It contains at most 30 lines for fixture-sized records:

- Defect-row total and high, medium and low counts, including zero values. Cause
  groups do not deduplicate these counts. Per-principle counts use ascending principle
  numbers; no defects prints `none`.
- Up to three highlights ordered by severity (high, medium, low), then ascending
  principle number, then original record index. This is a presentation rule, not a
  new priority judgment. Each names severity and principle and prints the entry's
  `summary` without quotation marks when present, or falls back to a quoted excerpt of
  `evidence` (`failure_note` is never used), bounded to 200 characters. No defects
  prints `Highlights: none.`; a count names additional defect rows.
- Separate not-checked, insufficient-evidence and unresolved requirement-conflict
  counts, with ascending unique principle lists (or `none`). Each nonempty not-checked
  or insufficient-evidence category quotes up to two questions ordered by principle
  then original record index, with their Principles citation removed and bounded to
  100 characters each; unresolved requirement conflicts show each of the up to two
  rows' `summary` without quotation marks (bounded to 200 characters) when present,
  otherwise its quoted question (bounded to 100 characters). When any shown conflict
  row has a summary the list is labelled `rows:`, otherwise `questions:`; items are
  separated by ` | `, and no full stop is added after a line that already ends in
  `.`, `?` or `!`. A count names any remaining rows. Full details remain below, including the recorded missing evidence
  and conflicting demands.
- Not-applicable and outside-scope counts explicitly distinguished from unjudged
  checks. An unavailable-source count with up to two recorded reasons in record
  order, bounded to 100 characters each, plus the count of any others.

Excerpts collapse every run of whitespace to one space and strip ends; if longer than
the limit, they take the first `limit - 3` characters, cut at the last space within
that prefix when one exists (stripping trailing whitespace) or hard-cut when none
exists, and append ASCII `...`.

Result is inserted without dropping any old header or body content or changing its
relative order. Zero defects is not an all-clear when coverage is incomplete.

Summary counts defects by severity and every status, and names unmapped defects.
It also reports author-assigned cause groups and ungrouped defect rows as two figures
on one line.
All seven findings sections are always present; empty sections say `None.`.
For defect and requirement-conflict entries that carry `summary`, the detailed section prints `Summary: <text>` as the first line after the question, before `Evidence:`; entries without `summary` omit that line.
Mapped failure notes render when non-empty, including shared-cause notes.
Mapped defects list their cards under `Candidate cards from the failure map (a lookup,
not an applicability judgment):`, each bullet prefixed `candidate:` or, when the id is
in `related_cards`, `judged applicable:`. Unmapped defects with `related_cards` list
them under `Cards named by judgment (the failure map has no entry for this defect):`.
Unmapped defects without say: No routed card: outside the six mapped failures; see the failure note above.

Defects with `basis: "requirement"` render `Basis: stated requirement` after Severity;
absent or `principle` basis prints no line.

Evidence labels apply to sound, defect and conflict entries and holding or not-holding conditions.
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
