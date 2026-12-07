"""Contract for the record-derived first-screen audit Result block."""
from collections import Counter
import copy
import json
from support import ScriptCase, ROOT, fixture, module, release_file


class AuditResultTests(ScriptCase):
    def setUp(self):
        super().setUp()
        self.r = module("render_findings")
        self.catalog, self.meta = self.r.load_catalog()
        self.good = fixture()

    def render(self, record):
        self.assertEqual(self.r.validate(record, self.catalog, meta=self.meta), [])
        return self.r.render(self.r.route(record, self.catalog), self.catalog, self.meta)

    def result(self, record):
        text = self.render(record)
        self.assertIn("## Result\n\n", text)
        return text.split("## Result\n\n", 1)[1].split("\nCorpus revision:", 1)[0]

    def defect(self, record, index, severity, summary):
        check = record["checks"][index]
        for key in ("related_cards", "cards", "routed", "basis", "summary"):
            check.pop(key, None)
        check.update(status="defect", severity=severity, failure="unmapped",
                     failure_note="Unmapped explanation that is not the highlight.",
                     evidence="Recorded evidence", summary=summary)

    def test_result_immediately_after_scope_before_provenance(self):
        text = self.render(self.good)
        prefix = ("# Verification findings\n\nArtifact: " + self.good["artifact"]
                  + "\n\nScope: " + self.good["scope"] + "\n\n")
        self.assertTrue(text.startswith(prefix + "## Result\n\n"))
        result = self.result(self.good)
        for label in ("Corpus revision:", "Skill pins:", "Generator model:", "## Assumptions"):
            self.assertNotIn(label, result)
            self.assertGreater(text.index(label), text.index("## Result"))

    def test_fixture_blocks_and_all_unjudged_stay_under_30_lines(self):
        records = [json.loads(path.read_text()) for path in sorted(
            (ROOT / "skills/fixtures").glob("audit-*/record.json"))]
        for status in ("not-checked", "insufficient-evidence"):
            record = copy.deepcopy(records[0])
            record.pop("cause_groups", None)
            record["checks"] = [c for c in record["checks"] if not c.get("free")]
            for check in record["checks"]:
                for key in ("related_cards", "cards", "routed", "basis", "summary"):
                    check.pop(key, None)
                check.update(status=status, severity=None, failure=None,
                             failure_note="", evidence="Evidence not available")
            records.append(record)
        for record in records:
            with self.subTest(artifact=record["artifact"], status=record["checks"][0]["status"]):
                self.assertLessEqual(len(("## Result\n\n" + self.result(record)).splitlines()), 30)

    def test_top_three_order_counts_and_unhighlighted_rows(self):
        record = copy.deepcopy(self.good)
        for index, severity, summary in ((0, "low", "low first"), (1, "high", "p1 high"),
                (2, "high", "p2 first"), (3, "high", "p2 second"), (4, "medium", "medium defect")):
            self.defect(record, index, severity, summary)
        # A group is author judgment, not a reason to deduplicate defect rows.
        record["cause_groups"] = [{"cause": "Shared source", "checks": [2, 3]}]
        result = self.result(record)
        self.assertIn("Defects recorded: 5 rows; high: 3; medium: 1; low: 1.", result)
        self.assertIn("Defects by principle: 1: 2; 2: 2; 3: 1.", result)
        self.assertEqual([line for line in result.splitlines() if line.startswith("- high")], [
            "- high; principle 1: p1 high",
            "- high; principle 2: p2 first",
            "- high; principle 2: p2 second"])
        self.assertNotIn("low first", result)
        self.assertNotIn("medium defect", result)
        self.assertIn("Additional defect rows: 2.", result)
        # Same-principle ties follow record order, rather than lexical summary order.
        record["checks"][2], record["checks"][3] = record["checks"][3], record["checks"][2]
        swapped = self.result(record)
        self.assertLess(swapped.index("p2 second"), swapped.index("p2 first"))

    def test_zero_defects_retains_unjudged_counts(self):
        record = json.loads((ROOT / "skills/fixtures/audit-missing-evidence/record.json").read_text())
        result = self.result(record)
        self.assertIn("Defects recorded: 0 rows; high: 0; medium: 0; low: 0.", result)
        self.assertIn("Defects by principle: none.", result)
        self.assertIn("Highlights: none.", result)
        self.assertIn("Insufficient evidence: 18; principles: 1, 2, 3, 4, 5, 6, 7, 8, 9", result)
        self.assertIn("+16 more", result)
        self.assertIn("Not checked: 0; principles: none.", result)
        self.assertIn("Unresolved requirement conflicts: 0; principles: none.", result)

    def test_coverage_categories_questions_and_exclusions_are_separate(self):
        record = copy.deepcopy(self.good)
        record["checks"][1]["status"] = "insufficient-evidence"
        record["checks"][4].update(status="conflict", evidence='spec.md:2 asks for "self-approval" but the principle demands "independent review".')
        result = self.result(record)
        for label, status in (("Not checked", "not-checked"),
                ("Insufficient evidence", "insufficient-evidence"),
                ("Unresolved requirement conflicts", "conflict")):
            rows = [c for c in record["checks"] if c["status"] == status]
            principles = ", ".join(str(p) for p in sorted({c["principle"] for c in rows}))
            self.assertIn(f"{label}: {len(rows)}; principles: {principles}", result)
        self.assertIn("Which expected and observed values are recorded for each completion check?", result)
        self.assertNotIn("[Principles]", result)
        excluded = sum(c["status"] == "not-applicable" for c in record["checks"])
        self.assertIn(f"Not applicable: {excluded}; outside scope: 1 (excluded, not unjudged).", result)
        self.assertIn("full details below", result)

    def test_highlight_uses_summary_or_evidence_never_failure_note(self):
        record = copy.deepcopy(self.good)
        check = record["checks"][2]
        check.pop("summary", None)
        check.update(failure_note="Explanation of why no mapped failure applies.",
                     evidence="First line\n\nSecond\tline")
        result = self.result(record)
        self.assertIn('- high; principle 2: "First line Second line"', result)
        self.assertNotIn("Explanation of why no mapped failure applies.", result)
        # Summary is printed without quotation marks and takes precedence over evidence.
        check["summary"] = "  Generator\treviews   its own output  "
        result = self.result(record)
        self.assertIn("- high; principle 2: Generator reviews its own output", result)
        self.assertNotIn('"Generator reviews its own output"', result)
        self.assertNotIn("First line", result)
        self.assertNotIn("Explanation of why no mapped failure applies.", result)

    def test_long_excerpts_bounded_without_changing_full_details(self):
        # Space cut within limit - 3 on evidence fallback.
        record = copy.deepcopy(self.good)
        record["checks"][2].pop("summary", None)
        ev = "word " * 100
        record["checks"][2]["evidence"] = ev
        result = self.result(record)
        quoted = next(line for line in result.splitlines() if line.startswith("- high")).split(': "', 1)[1][:-1]
        self.assertEqual(quoted, " ".join(["word"] * 39) + "...")
        self.assertLessEqual(len(quoted), 200)
        self.assertIn("Evidence: " + ev, self.render(record))
        # Hard cut when prefix has no space.
        hard = "x" * 240
        record["checks"][2]["evidence"] = hard
        result = self.result(record)
        quoted = next(line for line in result.splitlines() if line.startswith("- high")).split(': "', 1)[1][:-1]
        self.assertEqual(quoted, "x" * 197 + "...")
        self.assertIn("Evidence: " + hard, self.render(record))

    def test_conflict_line_prefers_summary_over_question(self):
        record = copy.deepcopy(self.good)
        record["checks"][0].update(status="conflict", evidence='spec.md:2 demands "self-approval" vs "independent review".')
        record["checks"][0].pop("summary", None)
        no_summary = next(l for l in self.result(record).splitlines() if l.startswith("- Unresolved requirement conflicts:"))
        self.assertIn('; questions: "What external observation, distinct from the generator saying done, records completion?".', no_summary)
        # With summary ending in period: no quotes, no doubled period.
        record["checks"][0]["summary"] = "spec.md:2 mandates self-approval against principle 1."
        with_summary = next(l for l in self.result(record).splitlines() if l.startswith("- Unresolved requirement conflicts:"))
        self.assertIn("spec.md:2 mandates self-approval against principle 1.", with_summary)
        self.assertNotIn('"spec.md:2 mandates self-approval', with_summary)
        self.assertFalse(with_summary.endswith(".."))
        self.assertIn("; rows: spec.md:2 mandates", with_summary)
        # A summary ending in other terminal punctuation gets no added full stop.
        record["checks"][0]["summary"] = "Does spec.md:2 really require self-approval?"
        asked = next(l for l in self.result(record).splitlines() if l.startswith("- Unresolved requirement conflicts:"))
        self.assertTrue(asked.endswith("; rows: Does spec.md:2 really require self-approval?"))
        record["checks"][0]["summary"] = "spec.md:2 mandates self-approval against principle 1."
        # Two conflicts: one with summary, one without.
        record["checks"][4].update(status="conflict", evidence='spec.md:5 demands "skip" vs "checkpoint".')
        record["checks"][4].pop("summary", None)
        mixed = next(l for l in self.result(record).splitlines() if l.startswith("- Unresolved requirement conflicts:"))
        self.assertIn('; rows: spec.md:2 mandates self-approval against principle 1. | "Which intermediate steps emit observable signals before the final completion decision?".', mixed)

    def test_detailed_sections_print_summary_before_evidence(self):
        record = copy.deepcopy(self.good)
        record["checks"][2].pop("summary", None)
        record["checks"][0].update(status="conflict", evidence='spec.md:2 demands "self-approval" vs "independent review".')
        record["checks"][0].pop("summary", None)
        without = self.render(record)
        self.assertNotIn("\nSummary: ", without)
        record["checks"][2]["summary"] = "Generator self-reviews in workflow.md:3-4."
        record["checks"][0]["summary"] = "spec.md:2 requires self-approval against principle 1."
        with_both = self.render(record)
        defects_sec = with_both.split("## Defects\n", 1)[1].split("\n## Requirement conflicts\n", 1)[0]
        conflicts_sec = with_both.split("## Requirement conflicts\n", 1)[1].split("\n## Checked and sound\n", 1)[0]
        self.assertIn("[Principles][p2]\n\nSummary: Generator self-reviews in workflow.md:3-4.\n\nEvidence: ", defects_sec)
        self.assertIn("[Principles][p1]\n\nSummary: spec.md:2 requires self-approval against principle 1.\n\nEvidence: ", conflicts_sec)

    def test_unavailable_sources_have_capped_recorded_reasons(self):
        record = copy.deepcopy(self.good)
        reasons = ["alpha " * 30, "x" * 150, "third reason omitted here"]
        record["unavailable_sources"] = [
            {"unavailable": True, "source_url": f"https://example.invalid/{i}", "reason": reason}
            for i, reason in enumerate(reasons)]
        result = self.result(record)
        self.assertIn("Unavailable sources: 3", result)
        self.assertIn('"' + " ".join(["alpha"] * 16) + '..."', result)
        self.assertIn('"' + "x" * 97 + '..."', result)
        self.assertIn("+1 more", result)
        self.assertNotIn(reasons[2], result)
        self.assertIn(reasons[2], self.render(record))

    def test_result_bullets_are_single_physical_lines(self):
        clean = copy.deepcopy(self.good)
        clean["checks"][0]["status"] = "insufficient-evidence"
        clean["checks"][1].update(status="conflict", evidence='spec.md:2 demands "self-approval" vs "independent review".',
                                   summary="Conflict summary here.")
        clean["checks"][2]["summary"] = "Defect summary here."
        clean["checks"].append({"free": True, "principle": 3, "question": "Does the extra check hold?",
                                "status": "defect", "severity": "low", "failure": "unmapped",
                                "failure_note": "Clean note", "evidence": "Clean evidence"})
        clean["unavailable_sources"] = [{"unavailable": True, "source_url": "https://example.invalid/0", "reason": "offline reason"}]
        baseline_lines = self.result(clean).splitlines()

        dirty = copy.deepcopy(clean)
        dirty["checks"][1]["summary"] = "Conflict\tsummary   here."
        dirty["checks"][2]["summary"] = "Defect\tsummary   here."
        dirty["checks"][2]["evidence"] = "Ev one\n\tev two\r\nev three"
        dirty["checks"][-1]["question"] = "Does the extra\n\tcheck\r\nhold?"
        dirty["checks"][-1]["evidence"] = "Dirty\n\tevidence\r\nhere"
        dirty["unavailable_sources"][0]["reason"] = "offline\n\treason\r\nrecorded"
        dirty_lines = self.result(dirty).splitlines()
        self.assertEqual(len(dirty_lines), len(baseline_lines))

    def test_questions_are_sorted_by_principle_then_record_order_and_bounded(self):
        record = copy.deepcopy(self.good)
        record["checks"].reverse()
        result = self.result(record)
        line = next(line for line in result.splitlines() if line.startswith("- Not checked:"))
        self.assertIn("Which expected and observed values", line)
        self.assertIn("What external observation", line)
        self.assertLess(line.index("Which expected"), line.index("What external"))
        self.assertNotIn("raw.githubusercontent", line)
        self.assertIn("+", line)
        questions = line.split("; questions: ", 1)[1].split("; +", 1)[0]
        self.assertTrue(all(len(q.strip('"')) <= 100 for q in questions.split(' | ')))

    def test_determinism_no_mutation_and_no_provenance_dependency(self):
        before = copy.deepcopy(self.good)
        first = self.render(self.good)
        self.assertEqual(first, self.render(self.good))
        self.assertEqual(self.good, before)
        result = self.result(self.good)
        record = copy.deepcopy(self.good)
        record["artifact"] = "another artifact"
        record["scope"] = "another scope"
        record["assumptions"] = [{"topic": "display", "statement": "different provenance"}]
        self.assertEqual(result, self.result(record))

    def test_v161_expected_lines_preserved_as_multiset(self):
        tag = "skills/v1.6.1"
        package = "skills/verification-audit"
        catalog = json.loads(release_file(self, tag, f"{package}/assets/catalog.json"))
        loader = module("load_catalog")
        frontmatter = loader.parse_frontmatter(release_file(self, tag, f"{package}/SKILL.md"))
        meta = dict(frontmatter["metadata"], name=frontmatter["name"])
        for name in ("audit-known-defect", "audit-missing-evidence", "audit-requirement-conflict"):
            folder = f"skills/fixtures/{name}"
            baseline = release_file(self, tag, f"{folder}/expected.md")
            record = json.loads(release_file(self, tag, f"{folder}/record.json"))
            rendered = self.r.render(self.r.route(record, catalog), catalog, meta)
            head_lines = Counter(
                line for line in baseline.splitlines()
                if not line.startswith("Skill: verification-audit ")
            )
            current_lines = Counter(
                line for line in rendered.splitlines()
                if not line.startswith("Skill: verification-audit ")
            )
            missing = head_lines - current_lines
            with self.subTest(fixture=name):
                self.assertEqual(missing, Counter())
