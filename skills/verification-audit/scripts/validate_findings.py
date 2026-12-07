#!/usr/bin/env python3
"""Validate evidence and coverage in a verification findings record."""
from pathlib import Path
import re
import sys
sys.dont_write_bytecode = True
from load_catalog import ROOT, SnapshotError, cli_main, emit, load_catalog, parser, read_record

from record_fields import validate_common
from check_citations import citations

STATUSES = ("defect", "conflict", "sound", "not-applicable", "not-checked", "insufficient-evidence", "out-of-scope")
SUMMARY_LIMIT = 160


QUOTED = re.compile(r'"([^"]*)"|“([^“”]*)”')


def evidence_shape(value, quotes):
    if not isinstance(value, str):
        return False
    spans = sum(bool((m[1] if m[1] is not None else m[2]).strip())
                for m in QUOTED.finditer(value))
    return spans >= quotes and any(citations(value))


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def checklist(path=None):
    rows, principle = [], None
    path = Path(path) if path else ROOT / "references" / "principles-checklist.md"
    for line in path.read_text(encoding="utf-8").splitlines():
        heading = re.fullmatch(r"## Principle ([1-9])", line)
        if heading:
            principle = int(heading[1])
        elif line.startswith("- "):
            if principle is None:
                raise SnapshotError("checklist question lacks principle")
            rows.append((principle, line[2:]))
    if any(sum(p == n for p, _ in rows) < 2 for n in range(1, 10)) or len(set(q for _, q in rows)) != len(rows):
        raise SnapshotError("checklist needs unique questions, at least two per principle")
    return rows


def validate(record, catalog=None, questions=None, meta=None):
    if catalog is None or meta is None:
        loaded_catalog, loaded_meta = load_catalog()
        catalog, meta = catalog or loaded_catalog, meta or loaded_meta
    questions = checklist() if questions is None else questions
    errors = []
    def fail(index, rule, message):
        errors.append({"card": None, "check": index, "rule": rule, "message": message})
    if not isinstance(record, dict):
        fail(None, "structure", "record must be an object")
        return errors
    validate_common(record, fail, meta)
    for key in ("corpus_revision", "artifact", "scope"):
        if not nonempty(record.get(key)):
            fail(None, "structure", key + " must be a non-empty string")
    if record.get("corpus_revision") != catalog["revision"]:
        fail(None, "structure", "corpus_revision must equal the snapshot revision")
    if isinstance(record.get("scope"), str) and len(record["scope"].splitlines()) != 1:
        fail(None, "structure", "scope must be one line")
    checks = record.get("checks")
    if not isinstance(checks, list):
        fail(None, "structure", "checks must be a list")
        return errors
    failures = {f["failure"] for f in catalog["failures"]}
    mapped = {f["failure"]: set(f["cards"]) for f in catalog["failures"]}
    card_ids = {c["id"] for c in catalog["cards"]}
    known = dict((q, p) for p, q in questions)
    seen = []
    for i, check in enumerate(checks):
        if not isinstance(check, dict):
            fail(i, "structure", "check must be an object")
            continue
        principle, question = check.get("principle"), check.get("question")
        outside = check.get("status") == "out-of-scope"
        valid_principle = (type(principle) is int and principle in range(1, 10)) or (outside and principle is None)
        if not valid_principle or not nonempty(question):
            fail(i, "structure", "principle must be 1 to 9 and question must be non-empty")
            continue
        if "free" in check and type(check["free"]) is not bool:
            fail(i, "structure", "free must be a boolean")
        if check.get("free") is True:
            if question in known or check.get("status") not in ("defect", "out-of-scope"):
                fail(i, "coverage", "free entries must be additional defects or out-of-scope observations with their own question")
        else:
            if outside:
                fail(i, "coverage", "out-of-scope requires free: true and an original question")
            seen.append(question)
            if known.get(question) != principle:
                fail(i, "coverage", "question must match the checklist and its principle verbatim")
        status = check.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            fail(i, "status", "unsupported status")
        if not nonempty(check.get("evidence")):
            fail(i, "evidence", "every status requires evidence or a reason stating what is missing")
        if status == "conflict" and nonempty(check.get("evidence")) and not evidence_shape(check["evidence"], 2):
            fail(i, "evidence", "conflict evidence needs two quoted demands and a file:line location")
        if status == "not-applicable" and nonempty(check.get("evidence")):
            if not check["evidence"].startswith(("Construct absent:", "Excluded by scope:")):
                fail(i, "status", "not-applicable evidence must start with Construct absent: or Excluded by scope:")
        if "basis" in check:
            if status != "defect" or check["basis"] not in ("principle", "requirement"):
                fail(i, "basis", "basis is allowed only on defects and must be principle or requirement")
            elif check["basis"] == "requirement" and not evidence_shape(check.get("evidence"), 1):
                fail(i, "basis", "requirement basis evidence needs a quoted criterion and a file:line location")
        if status == "defect":
            failure = check.get("failure")
            if not isinstance(failure, str) or failure not in failures | {"unmapped"}:
                fail(i, "failure", "defects require a catalog failure string or unmapped")
            if failure == "unmapped" and not nonempty(check.get("failure_note")):
                fail(i, "failure", "unmapped defects require failure_note")
            if check.get("severity") not in ("high", "medium", "low"):
                fail(i, "severity", "defects require high, medium or low severity")
        else:
            if "severity" not in check or check["severity"] is not None:
                fail(i, "severity", "non-defect severity must be null")
            if status in ("not-applicable", "conflict", "out-of-scope"):
                if check.get("failure") is not None or check.get("failure_note", ""):
                    fail(i, "failure", "this status has no failure or failure note")
                if "cards" in check or "routed" in check:
                    fail(i, "routing", "this status has no routing")
        if "failure_note" in check and not isinstance(check["failure_note"], str):
            fail(i, "failure", "failure_note must be a string")
        if "summary" in check:
            summary = check["summary"]
            if status not in ("defect", "conflict"):
                fail(i, "summary", "summary is allowed only on defect or conflict entries")
            elif not isinstance(summary, str):
                fail(i, "summary", "summary must be a string")
            elif not summary.strip():
                fail(i, "summary", "summary must not be empty or whitespace only")
            elif "\n" in summary or "\r" in summary:
                fail(i, "summary", "summary must be one line with no line breaks")
            elif len(summary) > SUMMARY_LIMIT:
                fail(i, "summary", f"summary must be at most {SUMMARY_LIMIT} characters")
        if "related_cards" in check:
            related = check["related_cards"]
            if status != "defect":
                fail(i, "routing", "related_cards is allowed only on defects")
            elif (not isinstance(related, list) or not all(isinstance(x, str) for x in related)
                  or len(set(related)) != len(related) or not set(related) <= card_ids):
                fail(i, "routing", "related_cards must list unique catalog card ids")
            elif (isinstance(check.get("failure"), str) and check["failure"] in mapped
                  and not set(related) <= mapped[check["failure"]]):
                fail(i, "routing", "related_cards on a mapped defect must be drawn from that failure's candidate cards")
    groups = record.get("cause_groups", [])
    if not isinstance(groups, list):
        fail(None, "cause-groups", "cause_groups must be a list")
    else:
        grouped = set()
        for group_index, group in enumerate(groups):
            label = f"cause_groups[{group_index}]"
            if (not isinstance(group, dict) or set(group) != {"cause", "checks"}
                    or not nonempty(group.get("cause"))):
                fail(None, "cause-groups", label + " must contain a non-empty cause and checks")
                continue
            members = group["checks"]
            if not isinstance(members, list) or len(members) < 2:
                fail(None, "cause-groups", label + " must have at least two members")
                continue
            for member in members:
                if (type(member) is not int or not 0 <= member < len(checks)
                        or not isinstance(checks[member], dict)
                        or checks[member].get("status") != "defect"):
                    fail(None, "cause-groups", label + " members must index existing defect entries")
                elif member in grouped:
                    fail(member, "cause-groups", "a defect entry may occur only once across cause_groups")
                else:
                    grouped.add(member)
    for _, question in questions:
        if seen.count(question) != 1:
            fail(None, "coverage", "checklist question must appear exactly once: " + question)
    return errors


def warnings(record):
    by_evidence = {}
    without_summary = []
    for i, check in enumerate(record["checks"]):
        if check["status"] == "defect":
            by_evidence.setdefault(check["evidence"], []).append(i)
            if not nonempty(check.get("summary")):
                without_summary.append(i)
    result = [{"rule": "identical-defect-evidence", "checks": members,
               "message": "Byte-identical evidence suggests a shared cause but does not establish one."}
              for members in by_evidence.values() if len(members) > 1]
    if without_summary:
        result.append({"rule": "defect-without-summary", "checks": without_summary,
                       "message": "Defect entries without a summary; a Result highlight for one of these rows quotes its evidence."})
    return result


def counts(record):
    checks = record["checks"]
    return {"checks": len(checks), "defects": sum(c["status"] == "defect" for c in checks),
            "statuses": {s: sum(c["status"] == s for c in checks) for s in STATUSES},
            "severity": {s: sum(c["status"] == "defect" and c["severity"] == s for c in checks)
                         for s in ("high", "medium", "low")}}


def main():
    p = parser(__doc__, "python3 scripts/validate_findings.py record.json")
    p.add_argument("record", help="JSON findings record")
    args = p.parse_args()
    record = read_record(args.record)
    catalog, meta = load_catalog()
    errors = validate(record, catalog, meta=meta)
    if errors:
        emit(errors)
        print("findings validation failed", file=sys.stderr)
        return 3
    emit(dict(valid=True, **counts(record), warnings=warnings(record)))
    return 0


if __name__ == "__main__":
    sys.exit(cli_main(main))
