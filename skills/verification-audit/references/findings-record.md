# Findings record

A JSON object has `corpus_revision` equal to the packaged revision, `skill` and `models`
(see Shared record fields), non-empty `artifact`, one-line non-empty `scope`,
`assumptions` (may be empty), and `checks`.
Every checklist bullet appears exactly once as its whole text (including citation,
excluding `- `) in `question`, with its integer `principle` (1 to 9).

Every entry has non-empty string `evidence` and `status`; `severity` is high, medium or
low on a defect and null on every other status:

- `sound`: checked behavior with evidence; severity null. An inference from silence
  (no other channel is named, so the boundary must be this one) is not checked behavior
  and cannot ground `sound`; silence can show absence under the complete-declaration
  test below, but cannot show that a boundary or rule was drawn.
- `defect`: in-scope artifact evidence, failure equal to a mapped failure or `unmapped`,
  severity high, medium or low. Optional `basis` is `principle` (the checklist question
  is the requirement, the default when absent) or `requirement` (a stated acceptance
  criterion of the artifact, quoted with its location in evidence). Rule `basis` requires
  at least one non-empty straight-double or curly-double quoted span and one `file:line`
  (or `file:start-end`) location whose path contains `.` or `/`; backticks do not count.
- `conflict`: a stated requirement asks for what a principle forbids, or excuses what
  a principle demands. Evidence quotes the principle question's demand and the
  requirement with its location, and states what each would have the artifact do.
  Rule `evidence` requires at least two non-empty quoted spans and one location in
  the same formats as requirement basis; these checks establish shape, not meaning.
  Severity null, no failure, failure note, routing or cards. This is not a defect and
  is not counted as one; the operator resolves it.
- `not-applicable`: the question cannot apply to this artifact and scope. Evidence
  begins with exactly one reason-class prefix: `Construct absent:` names the entry
  (by question or index) where the parent absence is filed as a defect, or states that
  none is; `Excluded by scope:` quotes the part of the scope that excludes the question.
  When the operator's scope names the construct as the principle's subject (the scope
  is pinning and the question asks what would notice a moved pin), its absence is a
  defect; `not-applicable` is right only when the construct lies outside what the scope
  names. Whether the artifact promised the construct is not the test. Severity null,
  no failure and no routing.
- `not-checked`: evidence explains why no check was performed; severity null.
- `insufficient-evidence`: evidence names what is missing and what would settle it;
  severity null.
- `out-of-scope`: `free: true`, principle 1 to 9 or null, original question, evidence
  describing an observation outside the scope. Severity null, no failure and no routing.
  This section is for things fresh eyes noticed and the scope excludes. A defect belongs
  in Defects only if it is in scope. These observations never count as defects or replace
  checklist coverage.

For `insufficient-evidence`, explain why judgment is unavailable, write `No source in the evidence set addresses this condition.` when none does, and cite only text bearing on the condition.

Additional in-scope defects use `free: true`, principle 1 to 9 and an original question.
Free entries never substitute for checklist questions. Non-defects may use null failure;
not-applicable, conflict and out-of-scope require failure absent or null, failure note absent
or empty, and cannot carry cards or routed fields. No fix proposals anywhere.

The no-fix rule is enforced by the procedure and the operator's read, not by scripts.
A mechanical scan for fix language was considered too weak to justify a false sense
of enforcement. A fix proposal in a rendered document is a procedure failure, not
a validator gap.

`failure_note` is a string required and non-empty on an unmapped defect (why no mapped
failure applies, or the shared cause), optional on a mapped defect, and empty otherwise.
It renders whenever non-empty.

Optional `summary` (rule `summary`) is allowed only on `defect` and `conflict` entries:
a non-empty string with no line breaks (`\n` or `\r`), at most 160 characters, in the
auditor's words. It restates only what the entry's `evidence` shows and where, with no
new claim and no fix proposal: on a defect, what is wrong in the artifact; on a
conflict, both demands, without choosing between them. The validator checks its shape,
not its agreement with the evidence; `check_citations.py` checks any location it cites.
Absence is valid; without `summary`, the Result block quotes `evidence` for a defect
highlight and quotes the question for an unresolved requirement conflict, and the
detailed section omits the `Summary:` line.

Optional record-level `cause_groups` is a list of objects such as
`{"cause": "Missing criteria provenance", "checks": [2, 5]}`. `cause` is a non-empty
string describing the auditor's shared-cause judgment; `checks` lists at least two
unique zero-based indices into the record's `checks` array. Every member must name an
existing defect entry, and no entry may belong to two groups. An absent field or an
empty list assigns no groups. Rule `cause-groups` checks this structure only, not the
truth of the grouping. Every checklist question still appears exactly once with its
own status, evidence and severity; never file a shared cause once and substitute a
`failure_note` reference for another question's answer. Update indices if rows move.
The Summary reports author-assigned cause groups and ungrouped defect rows separately;
optional grouping cannot establish a complete count of distinct causes.
On successful validation, `warnings` lists defect entries with byte-identical evidence
under rule `identical-defect-evidence`, whether grouped or not, and lists defect
entries that have no `summary` in a single `defect-without-summary` warning noting that
a Result highlight for such a row quotes its evidence (conflicts without `summary` do
not warn). Identical evidence suggests one cause and does not establish it. These warnings
are advisory and do not change the exit code.

The six mapped failures are routing aids,
not an exhaustive taxonomy; they describe agent behaviors, so a structural defect (a
missing criteria version, a mutable dependency reference) is often `unmapped`, and that
is the correct answer, not a gap to force. The router computes `cards` and `routed` only
for defects, as a lookup of the failure map; it makes no applicability judgment, and the
renderer labels its cards as candidates. Optional `related_cards` (rule `routing`) is a
list of catalog card ids the auditor judges applicable to a defect: on a mapped defect it
must be drawn from that failure's candidates and the renderer marks those as judged
applicable; on an unmapped defect it may name any card, rendered as cards named by
judgment. Non-defects cannot carry it. The renderer rejects incorrect routing.

Rules: `structure`, `coverage` (including free out-of-scope restrictions), `status`
(the seven statuses above), `basis` (defects only; `principle` or `requirement`,
with a quoted criterion and location for `requirement`), `evidence`, `failure`, `summary` (optional one-line text up to 160 characters on defect or conflict entries), `severity`, `routing`, `cause-groups`, plus the shared
rules `skill`, `models`, `assumptions`, `measurements`, `artifact-identity` and
`unavailable-sources`. Errors report card (null), check index, rule and message; exit 3.
Success reports checks, defects, counts per status, defects by severity and a `warnings` list; exit 0.
An emitted scaffold fails `status`, `evidence` and `models`, never passing as a finished audit.

## Shared record fields

- `skill` (required, rule `skill`): the identity of the package that judged the record,
  emitted by `scaffold_record.py` and never edited by hand: `name`, `version`,
  `catalog_sha256`, `principles_sha256`, and for the audit skill `checklist_sha256`.
  Validation requires it to equal the installed package exactly, so a record produced
  under another version or question set fails until it is re-judged, and a rendered
  document always states which question set produced its verdicts.
- `models` (required, rule `models`): object with non-empty strings `generator` and
  `verifier`, the model families involved (Principle 7). `verifier` is the model family
  producing this record. `generator` is the family that produced the artifact: `unknown`
  when not recorded anywhere, `none` when no model produced it (human-written code or a
  deterministic job). Both fields use a lower-case family name, such as
  `anthropic-claude`, `openai-gpt` or `google-gemini`, with an optional model after a
  slash, for example `anthropic-claude/opus-5`. Values remain free strings; never leave them blank.
- `assumptions` (required, rule `assumptions`): list of objects with non-empty string
  `topic` and `statement`. Topics are free text. Named topics: `verification-path`
  identifies which path judgments cover when multiple verification paths exist;
  `artifact-stage` identifies spec, prototype or running; `scope-expansion` quotes
  the operator's original words when scope is restated or expanded; `measurement-basis`
  distinguishes what the agent ran from what it only read; `principle-mapping` states
  how generator and verifier roles map onto an artifact that is itself a verifier or
  has no model in it.
- `measurements` (optional, rule `measurements`): list of objects with unique non-empty
  string `id`, non-empty string `command`, `kind` (`inspection` when the command only
  read the artifact or its metadata, `execution` when it ran the artifact), string-to-string
  object `env` (may be empty), integer `exit_code` (not boolean), string `artifact_revision`
  (may be empty), `log` (string path or null), and string `note` (may be empty). Cite
  measurements by id. An inspection shows what the artifact contains; only an execution
  shows what it does. Use one entry per command, or per group of same-kind commands
  with one purpose; a grouped entry states in `note` how many commands it covers.
- `artifact_identity` (optional, rule `artifact-identity`): object with `revision`
  (string or null) and `files`, a list of objects with string `path` and `sha256`. The renderer reports the revision, file count and list.
- `unavailable_sources` (optional, rule `unavailable-sources`): list of the exact
  fetch exit-4 objects: `{"unavailable": true, "source_url": "...", "reason": "offline"}`.
  Paste JSON here before validating, never into rendered output. The renderer places
  fenced JSON under `### Unavailable sources`. Optional fields may be absent.

Defects are judged against the nine principles and the artifact's own stated acceptance
criteria; both are requirements, and `basis` says which.
When the record would come from a stage that is not in the evidence set (a test run,
a CI report, a deployment), the status is `insufficient-evidence`, naming the receipt
that would settle it.
On questions such as "where is X recorded", "what records X" or "which steps emit X",
the evidence sentence states which proposition it answers before citing: the artifact
provides no mechanism to record or emit X (answered from source), or X was or was not
recorded or emitted on a run (answered only by a receipt).
The second kind is `insufficient-evidence` when the receipt is not in the evidence set,
even when the source declares no producing step and the file is short and fully readable.
Example openings: "The result writer provides no mechanism to record the criteria
version: ..."; "Whether this run recorded the criteria version is unsettled without
the result receipt: ...".
For the first kind, absence is a defect when the artifact in scope is the complete
declaration of the behavior asked about (a workflow, schema or configuration); when
it describes or points at a system whose behavior lives elsewhere (a README or design
note), the status is `insufficient-evidence`, naming the source that would settle it.
The `artifact-stage` assumption states which stage and reading were examined.
A host-written assumption may narrow the reading applied, but may not exclude in-scope
source lines that answer a structural question; `insufficient-evidence` resting on that
exclusion files absence as unavailable and is a procedure failure.

Inspect relevant, accessible source within scope before declaring evidence unavailable.
Judge structural claims from that source. Retain `insufficient-evidence` wherever the
available evidence does not settle the question, naming what would settle it. Readable
source does not force a verdict; runtime receipts (a CI run, a review record, a failed
checkpoint, a run log) are not the only permitted uncertainty.

| Artifact | Defect | Insufficient evidence |
| --- | --- | --- |
| Test suite | Inspected result writer omits the criteria version | Result schema is provided only by an unavailable plugin needed to establish criteria-version recording |
| Library | Inspected review-result type has no judge identity field | Unavailable caller configuration would establish the judge identity passed to the library |
| Document | Inspected workflow document states no escalation route | Referenced decision record needed to establish the escalation route is unavailable |
| CI configuration | Inspected job discards the delta instead of recording it | Missing run log would establish whether the configured delta was recorded |
| Absent artifact | Inspected in-scope specification explicitly excludes checkpoint records | Neither the artifact nor source establishing checkpoint recording is available |

A negative claim about the whole artifact is supported by its citations only when the
sentence is bounded to that artifact and the evidence establishes exhaustive coverage:
a search command with its result, or a cited range covering the whole file.
"Nothing anywhere records the exit code: job.yml:1-30" exceeds the artifact bound
when the runner's own logs record it. "The only stop conditions in the file are timeout
and cancellation: job.yml:8-10" does not establish exhaustive coverage of the file.

Severity carries how much a defect matters here. Applying a design card is a separate
applicability judgment.

An execution measurement is evidence of what the artifact does; an inspection
measurement is evidence of what the artifact contains. Neither is evidence that the
artifact records anything. Cite measurements by id and distinguish measurements from
records that the artifact itself preserves.

## Mechanical helpers

Run `scaffold_record.py --artifact TEXT --scope TEXT --output FILE|-` before judging.
It copies fields and judges nothing. Every script that takes `--output FILE` creates
the file's directory when it does not exist yet. FILE receives the record with a JSON count receipt
on stdout; `-` emits one JSON envelope containing `record` and `counts`.

Run `check_citations.py record.json [--root DIR ...] [--output FILE|-]` after validation.
It scans evidence, summary, reason, statement, note, instantiation, check and self_review_points strings for `path:N` or
`path:N-M` (paths must contain a dot or slash). Every cited line range carries its path;
a bare range after a comma is prose and is not checked. When the record has a plan, it also checks
that every requirement id mentioned in those strings (`V2`, `V3`) exists in
`plan.requirements`; an unknown id is a failure with status `unknown-requirement`. A root is required whenever the record cites files.
Several roots may be given; the first
file match wins, so order them deliberately. Absolute paths are used as given. Each
citation is counted once as found, missing or out-of-bounds.
The JSON reports counts (found, missing, out-of-bounds, requirements, unknown-requirement),
non-found citations with their record entry, `roots` as given,
and `resolved` citations with their root (null for absolute paths), in first-seen order.
`repeated` lists citations appearing in at least three distinct record entries, sorted
by entry count descending then citation. Repeated citations are reported for the
operator's eye and are not a failure, because one line can bear on several conditions.
Exit 0 means
all found, exit 3 means some were not. This checks existence and bounds only, nothing
about meaning. It reads line counts, not artifact semantics. A failure requires repair
or an explanation in assumptions, followed by validation again.

## Example entries

The package ships no complete record; the publishing repository keeps worked fixtures
under `skills/fixtures/`, outside the installed skill. Two entries show the shape. Every
other checklist question needs an entry of the same form, and `skill` comes from the
scaffold unchanged.

```json
{
  "principle": 2,
  "question": "Who evaluates the generated output, and what evidence separates that evaluator from the generator? [Principles](<pinned principles url>#2-independence-between-generation-and-verification)",
  "status": "defect",
  "summary": "artifact/workflow.md:12-14 lets the generating agent approve its own summary without an independent evaluator.",
  "evidence": "artifact/workflow.md:12-14: the same agent that writes the summary marks it approved; no second evaluator appears anywhere in the artifact.",
  "failure": "The agent reviews itself and misses obvious problems.",
  "failure_note": "",
  "severity": "high"
}
```

```json
{
  "principle": 6,
  "question": "Which claims are checked by executable assertions or comparisons, and where are their results? [Principles](<pinned principles url>#6-executable-verification-is-king)",
  "status": "sound",
  "evidence": "artifact/generate.py:40-52 asserts the row count against the manifest; measurement m1 ran it with exit 0.",
  "failure": null,
  "failure_note": "",
  "severity": null
}
```

A defect may add `"related_cards": ["verification/blind-oracle"]` to name the candidate
it judges applicable. The `failure` string on a defect must be one of the six strings in `catalog.failures`
or `unmapped`; the `question` must be a checklist bullet verbatim, including its real
pinned citation.
