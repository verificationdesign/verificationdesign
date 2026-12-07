"""Verifier checks against isolated, committed, substitute-topic repositories."""

from dataclasses import replace
from contextlib import redirect_stderr, redirect_stdout
import http.client
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from research_tools.arxiv_oai import OAI_PATH, REQUEST_HEADERS
from research_tools.profile import load_profile
from research_tools import verify
from research_tools.__main__ import main


REPO = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
URLS = ["https://arxiv.org/abs/2601.00001", "https://arxiv.org/abs/2601.00002"]


def fixture(root):
    for name in ("reviewed", "triage", "scouts"):
        (root / "research" / name).mkdir(parents=True)
    raw = json.loads((FIXTURES / "config-sample.json").read_text())
    raw["principles"] = {"a": "Seasonal sampling", "b": "Habitat coverage", "c": "Ocean currents"}
    (root / "research/scouts/config.json").write_text(json.dumps(raw))
    citations = [f"[arXiv:2601.0000{i + 1}]({url})" for i, url in enumerate(URLS)]
    (root / "marine-notes.md").write_text(
        "# Marine notes\n\n" + "\n".join(f"### {i}. {title}" for i, title in enumerate(raw["principles"].values(), 1))
        + "\n\n" + " and ".join(citations) + "\n\n[Sampling](#1-seasonal-sampling)\n\n## References\n\n"
        + "| Source | Notes |\n| --- | --- |\n" + "".join(f"| {c} | Evidence |\n" for c in citations))
    for i, url in enumerate(URLS):
        (root / f"research/reviewed/source-{i}.md").write_text(
            f"# Source {i}\nReviewed: 2026-09-11\nReviewer: Fixture\nSource: {url}\n"
            "Evidence grade: C\nGrade confidence: medium\n\n## Limitations\nNarrow coverage.\n"
            "\n## Claims Needing Human Review\nAll claims.\n")
    (root / "research/reviewed/LEGACY-CITATIONS.md").write_text("# Legacy citations\n")
    shutil.copyfile(FIXTURES / "triage-sample.md", root / "research/triage/sample.md")
    (root / "research/synthesis.md").write_text("# Synthesis\n\n2026-09-11 update: Source: fixture observations.\nA retained observation.\n")
    for name in ("README.md", "AGENTS.md", "research/link-confirmations.txt"):
        (root / name).write_text("")
    def git(*args):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)
    git("init", "-q")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    git("add", ".")
    git("-c", "commit.gpgsign=false", "commit", "-qm", "Fixture baseline")
    return load_profile(root / "research/scouts/config.json")


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profile = fixture(self.root)

    def run_checks(self, **kwargs):
        options = dict(skip_links=True, include_scout_links=False, base_ref="HEAD")
        options.update(kwargs)
        with (patch("urllib.request.urlopen", side_effect=AssertionError("live access")),
              patch("http.client.HTTPSConnection", side_effect=AssertionError("live OAI access"))):
            return verify.run(self.root, self.profile, **options)

    def edit(self, path, before, after):
        file = self.root / path
        text = file.read_text()
        self.assertIn(before, text)
        file.write_text(text.replace(before, after))

    def assert_failure(self, name, detail):
        failed = [c for c in self.run_checks() if not c.ok]
        self.assertEqual([c.name for c in failed], [name])
        self.assertTrue(any(detail in item for item in failed[0].details), failed[0])

    def commit_fixture_changes(self):
        subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-qam", "Fixture change"],
                       cwd=self.root, check=True, capture_output=True, text=True)

    def test_committed_deletion_requires_parent_base(self):
        self.edit("research/synthesis.md", "A retained observation.\n", "")
        self.commit_fixture_changes()
        failed = [c for c in self.run_checks(base_ref="HEAD^") if not c.ok]
        self.assertEqual([(c.name, c.observed, c.details) for c in failed], [
            ("append-not-overwrite",
             "research/synthesis.md: 1 deleted non-blank lines without an allowed replacement in git diff against HEAD^",
             ["-A retained observation."]),
        ])
        default = next(c for c in self.run_checks() if c.name == "append-not-overwrite")
        self.assertTrue(default.ok, default)
        self.assertEqual(default.observed,
                         "research/synthesis.md: 0 deleted non-blank lines without an allowed replacement in git diff against HEAD")

    def test_unresolvable_base_fails_both_diff_checks(self):
        failed = [c for c in self.run_checks(base_ref="no-such-ref") if not c.ok]
        self.assertEqual([(c.name, c.observed) for c in failed], [
            ("append-not-overwrite", "could not diff against no-such-ref"),
            ("legacy citation bridge", "could not diff against no-such-ref"),
        ])
        for check in failed:
            self.assertIn("no-such-ref", check.details[0])

    def test_all_zero_base_fails_both_diff_checks(self):
        base = "0" * 40
        failed = [c for c in self.run_checks(base_ref=base) if not c.ok]
        self.assertEqual([(c.name, c.observed, c.details) for c in failed], [
            (name, f"could not diff against {base}", ["all-zero SHA has no comparison commit"])
            for name in ("append-not-overwrite", "legacy citation bridge")
        ])

    def test_committed_legacy_label_is_detected_against_parent(self):
        self.edit("research/reviewed/LEGACY-CITATIONS.md", "# Legacy citations\n",
                  f"# Legacy citations\n\n[arXiv:2601.00001]({URLS[0]})\n")
        self.commit_fixture_changes()
        failed = [c for c in self.run_checks(base_ref="HEAD^") if not c.ok]
        self.assertEqual([(c.name, c.observed, c.details) for c in failed], [
            ("legacy citation bridge", "1 legacy labels; ceiling 13; 1 added labels in git diff against HEAD^",
             ["added legacy labels are not allowed: arXiv:2601.00001"]),
        ])

    def test_invalid_base_never_skips_committed_diff_violations(self):
        self.edit("research/synthesis.md", "A retained observation.\n", "")
        self.edit("research/reviewed/LEGACY-CITATIONS.md", "# Legacy citations\n",
                  f"# Legacy citations\n\n[arXiv:2601.00001]({URLS[0]})\n")
        self.commit_fixture_changes()
        checks = (
            (verify.check_append_only, "1 deleted non-blank lines"),
            (verify.check_legacy_citations, "1 added labels"),
        )
        invalid_refs = ("-s", "--quiet", "--stat", "HEAD..HEAD", "HEAD...HEAD",
                        "", "   ", "0" * 40, "0" * 64)
        for check, violation in checks:
            for base in invalid_refs:
                with self.subTest(check=check.__name__, base=base):
                    result = check(self.root, base)
                    self.assertFalse(result.ok, result)
                    self.assertTrue(result.observed.startswith("could not diff against"), result)
            with self.subTest(check=check.__name__, base="HEAD^"):
                result = check(self.root, "HEAD^")
                self.assertFalse(result.ok, result)
                self.assertIn(violation, result.observed)

    def test_custom_profile_reaches_scout_config_check(self):
        default = self.root / "research/scouts/config.json"
        custom = self.root / "custom-profile.json"
        raw = json.loads(default.read_text())
        raw["keyword_groups"] = {}
        custom.write_text(json.dumps(raw))
        self.assertTrue(all(c.ok for c in self.run_checks()), "default profile must still pass")
        with (patch("urllib.request.urlopen", side_effect=AssertionError("live access")),
              patch("http.client.HTTPSConnection", side_effect=AssertionError("live OAI access"))):
            checks = verify.run(self.root, load_profile(custom), skip_links=True,
                                include_scout_links=False, base_ref="HEAD", profile_path=custom)
        failed = [c for c in checks if not c.ok]
        self.assertEqual([c.name for c in failed], ["scout config / query shape"])
        self.assertTrue(any("keyword_groups block missing or empty" in d for d in failed[0].details), failed[0])
        checks = verify.run(self.root, self.profile, skip_links=True, include_scout_links=False,
                            base_ref="HEAD", profile_path=self.root / "absent.json")
        failed = [c for c in checks if not c.ok]
        self.assertEqual([(c.name, c.observed) for c in failed], [("scout config / query shape", "profile missing")])

    def test_positive_counts(self):
        checks = self.run_checks()
        self.assertEqual(len(checks), 12)
        self.assertTrue(all(c.ok for c in checks), checks)
        self.assertEqual([c.observed for c in checks], [
            "2 inline citation labels; 2 reference labels; 0 imbalances",
            "9 parser cases checked; 0 failures",
            "2 canonical citation labels; 2 reviewed-note labels; 0 legacy labels; 0 missing reviewed notes",
            "3 numbered principles; 5 anchors; 0 failures",
            "marine-notes.md: 0 update note blocks inspected; 0 failures",
            "research/synthesis.md: 1 update note blocks inspected; 0 failures",
            "2 reviewed source notes inspected; 0 failures",
            "1 triage notes inspected; 3 candidates inspected; 0 failures",
            "research/synthesis.md: 0 deleted non-blank lines without an allowed replacement in git diff against HEAD",
            "0 legacy labels; ceiling 13; 0 added labels in git diff against HEAD",
            "2 categories; 2 groups; 2 anchors; 3 topic phrases; 2 dry-run requests",
            "3 profile principles; 3 canonical headings; 0 failures",
        ])

    def test_orphan_inline(self):
        self.edit("marine-notes.md", f"| [arXiv:2601.00001]({URLS[0]}) | Evidence |\n", "")
        self.assert_failure("citation/reference balance", "inline citation without reference row: arXiv:2601.00001")

    def test_orphan_reference(self):
        self.edit("marine-notes.md", f"[arXiv:2601.00001]({URLS[0]}) and ", "")
        self.assert_failure("citation/reference balance", "reference row not cited inline: arXiv:2601.00001")

    def test_missing_reviewed_source(self):
        (self.root / "research/reviewed/source-0.md").unlink()
        self.assert_failure("citation reviewed-note provenance", "canonical citation lacks reviewed note source: arXiv:2601.00001")

    def test_numbering_gap(self):
        self.edit("marine-notes.md", "### 3.", "### 4.")
        self.assert_failure("format / anchor lint", "numbering observed [1, 2, 4], expected [1, 2, 3]")

    def test_broken_anchor(self):
        self.edit("marine-notes.md", "(#1-seasonal-sampling)", "(#missing)")
        self.assert_failure("format / anchor lint", "unresolved internal anchor: #missing")

    def test_dated_update_without_source(self):
        # Append so this isolates provenance without violating append-only policy.
        with (self.root / "research/synthesis.md").open("a") as file:
            file.write("\n2026-09-11 update: Unattributed observation.\n")
        self.assert_failure("provenance", "update note does not name a source")

    def test_undated_update_without_source(self):
        # An "Update:" marker without a date is still an update note and needs a source.
        with (self.root / "research/synthesis.md").open("a") as file:
            file.write("\nUpdate: Unattributed observation.\n")
        self.assert_failure("provenance", "update note does not name a source")

    def test_undated_update_with_source_passes(self):
        with (self.root / "research/synthesis.md").open("a") as file:
            file.write("\n> **Update**: Attributed observation. Source: [arXiv:2601.00001](https://arxiv.org/abs/2601.00001)\n")
        checks = self.run_checks()
        self.assertTrue(all(c.ok for c in checks), checks)
        self.assertEqual(checks[5].observed,
                         "research/synthesis.md: 2 update note blocks inspected; 0 failures")

    def test_prose_mentioning_update_is_not_a_note(self):
        with (self.root / "research/synthesis.md").open("a") as file:
            file.write("\nThe model update cadence is unrelated to provenance.\n")
        checks = self.run_checks()
        self.assertTrue(all(c.ok for c in checks), checks)
        self.assertEqual(checks[5].observed,
                         "research/synthesis.md: 1 update note blocks inspected; 0 failures")

    def test_review_missing_field(self):
        self.edit("research/reviewed/source-0.md", "Reviewer: Fixture\n", "")
        self.assert_failure("review note metadata", "source-0.md missing or invalid Reviewer")

    def test_triage_missing_decision(self):
        self.edit("research/triage/sample.md", "Decision: promote\n", "")
        self.assert_failure("triage note metadata", "expected decision")

    def test_triage_invalid_label(self):
        self.edit("research/triage/sample.md", "Initial label: ignore", "Initial label: invalid")
        self.assert_failure("triage note metadata", "missing or invalid Initial label")

    def test_synthesis_deleted_line(self):
        self.edit("research/synthesis.md", "A retained observation.\n", "")
        self.assert_failure("append-not-overwrite", "-A retained observation.")

    def test_new_legacy_label(self):
        with (self.root / "research/reviewed/LEGACY-CITATIONS.md").open("a") as file:
            file.write("[arXiv:2601.99999](https://arxiv.org/abs/2601.99999)\n")
        self.assert_failure("legacy citation bridge", "added legacy labels are not allowed: arXiv:2601.99999")

    def test_bad_scout_category(self):
        self.edit("research/scouts/config.json", '"q-bio.PE": "populations and evolution"', '"q-bio.PE": 42')
        self.assert_failure("scout config / query shape", "description is not a string: 42")

    def test_mismatching_principle(self):
        self.profile = replace(self.profile, principles={**self.profile.principles, "c": "Salinity"})
        self.assert_failure("principles match canonical doc", "title observed 'Ocean currents', expected 'Salinity'")

    def test_principle_count(self):
        self.profile = replace(self.profile, principles={"a": "Seasonal sampling"})
        self.assert_failure("principles match canonical doc", "count observed 3, expected 1")

    def link_fakes(self, missing=(), oai_errors=None, oai_body=None,
                   oai_records=None, page_status=None, retry_after=None):
        events = []
        oai_errors, page_status = oai_errors or {}, page_status or {}
        headers = {"Retry-After": retry_after} if retry_after else {}
        existing = (FIXTURES / "getrecord-arxivraw-2309.11495.xml").read_bytes()
        absent = (FIXTURES / "getrecord-missing-id.xml").read_bytes()
        now = 0.0

        class Response:
            def __init__(self, status):
                self.status = status

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

        def transport(path, request_headers):
            parsed = verify.urllib.parse.urlsplit(path)
            self.assertEqual(parsed.path, OAI_PATH)
            self.assertEqual(request_headers, REQUEST_HEADERS)
            query = verify.urllib.parse.parse_qs(parsed.query)
            identifier, = query["identifier"]
            self.assertTrue(identifier.startswith("oai:arXiv.org:"))
            arxiv_id = identifier.removeprefix("oai:arXiv.org:")
            self.assertNotRegex(arxiv_id, r"v\d+$")
            self.assertEqual(query, {"verb": ["GetRecord"], "identifier": [identifier],
                                     "metadataPrefix": ["arXivRaw"]})
            events.append(("OAI", arxiv_id))
            if arxiv_id in oai_errors:
                error = oai_errors[arxiv_id]
                if isinstance(error, Exception):
                    raise error
                return error, "", headers, b""
            if oai_records and arxiv_id in oai_records:
                return 200, "", {}, oai_records[arxiv_id]
            if oai_body is not None:
                return 200, "", {}, oai_body
            if arxiv_id in missing:
                return 200, "", {}, absent.replace(b"9912.99999", arxiv_id.encode())
            return 200, "", {}, existing.replace(b"2309.11495", arxiv_id.encode())

        def fetch(request, timeout):
            self.assertEqual(timeout, 15)
            url = request.full_url
            events.append((request.get_method(), url))
            status = page_status.get((request.get_method(), url), page_status.get(url, 200))
            if status >= 400:
                error = verify.urllib.error.HTTPError(url, status, "", headers, None)
                self.addCleanup(error.close)
                raise error
            return Response(status)

        def sleep(seconds):
            nonlocal now
            now += seconds
            events.append(("sleep", seconds))

        return dict(fetch=fetch, sleep=sleep, oai_transport=transport, monotonic=lambda: now), events

    def links(self, *, include_triage_links=False, **fakes):
        options, events = self.link_fakes(**fakes)
        with redirect_stderr(StringIO()) as progress:
            checks = self.run_checks(skip_links=False, include_triage_links=include_triage_links, **options)
        self.assertEqual([c.name for c in checks if not c.ok], [] if checks[0].ok else ["link liveness"])
        self.assertEqual([line.rsplit(": ", 1)[1] for line in progress.getvalue().splitlines()],
                         [value for kind, value in events if kind == "OAI"])
        return checks[0], events

    def oai_events(self, *ids):
        events = []
        for arxiv_id in ids:
            if events:
                events.append(("sleep", 10.0))
            events.append(("OAI", arxiv_id))
        return events

    def write_links(self, urls):
        (self.root / "README.md").write_text("\n".join(f"- <{url}>" for url in urls) + "\n")

    STOP = " This is a stop, not a dead link: rerun later, do not retry now."
    FIXTURE_IDS = ["2601.00001", "2601.00002"]
    EXCLUDED = "; excluded 1 triage files, 0 scout files"

    def test_links_default_scope_excludes_triage(self):
        check, events = self.links()
        self.assertTrue(check.ok, check)
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS))
        self.assertEqual(check.observed, "2 unique URLs; 2 arXiv URLs as 2 ids via 2 OAI GetRecord requests; "
                         "0 manually confirmed; 0 dead; 0 not checked" + self.EXCLUDED)

    def test_links_triage_flag_includes_nested_markdown(self):
        nested = self.root / "research/triage/digests"
        nested.mkdir()
        (nested / "sample.md").write_text("<https://arxiv.org/abs/2605.99999>\n")
        check, events = self.links(include_triage_links=True)
        self.assertTrue(check.ok, check)
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS,
                                                "2605.29277", "2605.29711", "2605.30244", "2605.99999"))
        self.assertTrue(check.observed.endswith("; excluded 0 scout files"), check.observed)

    def test_links_missing_id_can_be_manually_confirmed(self):
        check, events = self.links(missing={"2601.00001"})
        self.assertEqual(check.details, [URLS[0] + " -> not found by arXiv OAI-PMH"])
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS))
        (self.root / "research/link-confirmations.txt").write_text(f"2026-09-11 {URLS[0]} -- Checked manually\n")
        check, events = self.links(missing={"2601.00001"})
        self.assertTrue(check.ok, check)
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS))
        self.assertIn("1 manually confirmed; 0 dead; 0 not checked", check.observed)

    def test_links_arxiv_url_shapes_and_versions(self):
        self.write_links([
            "https://arxiv.org/abs/2309.11495", "https://arxiv.org/pdf/2309.11495v1",
            "https://www.arxiv.org/pdf/2309.11495v2.pdf", "https://arxiv.org/abs/2309.11495v3/",
            "https://arxiv.org/abs/hep-th/9901001v3", "https://arxiv.org/pdf/math.AG/0101002v1",
            "https://arxiv.org/abs/2602.00004.pdf", "https://arxiv.org/abs/2602.00005?context=cs",
            "https://arxiv.org/abs/2602.00006v0",
        ])
        check, events = self.links(oai_records={
            "hep-th/9901001": (FIXTURES / "getrecord-arxivraw-hep-th-9901001.xml").read_bytes(),
            "math.AG/0101002": (FIXTURES / "getrecord-arxivraw-math.AG-0101002.xml").read_bytes(),
        })
        self.assertEqual(events, self.oai_events("2309.11495", *self.FIXTURE_IDS, "hep-th/9901001", "math.AG/0101002") + [
            ("sleep", 10.0), ("HEAD", "https://arxiv.org/abs/2602.00004.pdf"),
            ("sleep", 10.0), ("HEAD", "https://arxiv.org/abs/2602.00005?context=cs"),
            ("sleep", 10.0), ("HEAD", "https://arxiv.org/abs/2602.00006v0"),
        ])
        self.assertEqual(check.details, ["https://arxiv.org/abs/2309.11495v3/"
                                         " -> version not listed by arXiv OAI-PMH (highest listed v2)"])

    def test_links_arxiv_highest_listed_version_wins(self):
        url = "https://arxiv.org/abs/2309.11495"
        self.write_links([url + "v10", url + "v11"])
        body = (FIXTURES / "getrecord-arxivraw-2309.11495.xml").read_bytes()
        body = body.replace(b'version="v1"', b'version="v10"')
        check, events = self.links(oai_records={"2309.11495": body})
        self.assertFalse(check.ok)
        self.assertEqual(events, self.oai_events("2309.11495", *self.FIXTURE_IDS))
        self.assertEqual(check.details, [url + "v11 -> version not listed by arXiv OAI-PMH (highest listed v10)"])

    def assert_arxiv_stop(self, check, events, label):
        self.assertFalse(check.ok)
        self.assertEqual(events, [("OAI", "2601.00001"), ("HEAD", "https://example.org/a")])
        self.assertIn("0 dead; 3 not checked", check.observed)
        self.assertEqual(len(check.details), 1)
        self.assertTrue(check.details[0].startswith(f"arXiv OAI-PMH -> {label}"), check.details)
        self.assertTrue(check.details[0].endswith(": 3 URLs not checked." + self.STOP), check.details)

    def test_links_arxiv_oai_failure_stops_all_arxiv_checks(self):
        self.write_links(["https://arxiv.org/html/2602.00001", "https://example.org/a"])
        for error, label in (
            (429, "HTTP 429 (throttled), Retry-After 120"),
            (406, "HTTP 406 (throttled), Retry-After 120"),
            (503, "HTTP 503, Retry-After 120"),
            (TimeoutError("timed out"), "timed out"),
            (http.client.HTTPException("broken response"), "broken response"),
        ):
            with self.subTest(error=error):
                check, events = self.links(oai_errors={"2601.00001": error}, retry_after="120")
                self.assert_arxiv_stop(check, events, label)

    def test_links_malformed_oai_responses_stop(self):
        self.write_links(["https://arxiv.org/html/2602.00001", "https://example.org/a"])
        record = (FIXTURES / "getrecord-arxivraw-2309.11495.xml").read_bytes()
        record = record.replace(b"2309.11495", b"2601.00001")
        missing = (FIXTURES / "getrecord-missing-id.xml").read_bytes()
        error = b'<error code="idDoesNotExist">Absent</error>'
        for body, label in (
            (b"not xml", "syntax error"),
            (b"<html>busy</html>", "unexpected OAI response root html"),
            (record.replace(b"UTF-8", b"bogus-8"), "unknown encoding"),
            (missing.replace(b"idDoesNotExist", b"noRecordsMatch"), "OAI noRecordsMatch:"),
            (missing.replace(b"</OAI-PMH>", b'<error code="badArgument"/> </OAI-PMH>'),
             "OAI idDoesNotExist:"),
            (record.replace(b"</OAI-PMH>", error + b"</OAI-PMH>"), "OAI response contains both"),
            (record.replace(b"<record>", b"<other>").replace(b"</record>", b"</other>"),
             "missing GetRecord response"),
            (record.replace(b"<identifier>oai:arXiv.org:2601.00001", b"<identifier>oai:arXiv.org:2601.00009"),
             "mismatched header identifier"),
            (record.replace(b"<header>", b'<header status="deleted">'), "deleted GetRecord"),
            (record.replace(b"<metadata>", b"<other>").replace(b"</metadata>", b"</other>"),
             "missing arXivRaw metadata"),
            (record.replace(b"<id>2601.00001</id>", b"<id>2601.00009</id>"), "mismatched arXivRaw id"),
            (record.replace(b"<version ", b"<other ").replace(b"</version>", b"</other>"),
             "missing arXivRaw versions"),
            (record.replace(b'version="v2"', b'version="V2"'), "invalid arXivRaw version"),
            (record.replace(b'version="v2"', b'version="v0"'), "invalid arXivRaw version"),
            (record.replace(b' version="v2"', b""), "invalid arXivRaw version"),
        ):
            with self.subTest(label=label, body=body[:60]):
                check, events = self.links(oai_body=body)
                self.assert_arxiv_stop(check, events, label)

    def test_links_arxiv_failure_after_a_completed_check(self):
        self.write_links(["https://arxiv.org/abs/2602.00001"])
        check, events = self.links(oai_errors={"2601.00002": 429}, missing={"2601.00001"})
        self.assertFalse(check.ok)
        self.assertIn("1 dead; 2 not checked", check.observed)
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS))
        self.assertEqual(check.details, [URLS[0] + " -> not found by arXiv OAI-PMH",
                                         "arXiv OAI-PMH -> HTTP 429 (throttled): 2 URLs not checked." + self.STOP])

    def test_links_page_checks_are_paced_and_stop_on_throttle(self):
        pages = ["https://arxiv.org/html/2602.00001", "https://arxiv.org/html/2602.00002", "https://arxiv.org/html/2602.00003",
                 "https://example.org/a", "https://example.org/b", "https://example.org/c"]
        self.write_links(pages)
        check, events = self.links(page_status={pages[1]: 406, pages[4]: 403}, retry_after="30")
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS) + [
            # html pages are not implied by the id, so they stay on the page check. arXiv hosts
            # share one pace with OAI-PMH, and the 406 stops them: the third page is never asked.
            ("sleep", 10.0), ("HEAD", pages[0]), ("sleep", 10.0), ("HEAD", pages[1]),
            ("HEAD", pages[3]), ("sleep", 3.0), ("HEAD", pages[4]), ("sleep", 3.0), ("GET", pages[4]), ("sleep", 3.0), ("HEAD", pages[5]),
        ])
        self.assertFalse(check.ok)
        self.assertEqual(check.observed, "8 unique URLs; 2 arXiv URLs as 2 ids via 2 OAI GetRecord requests; "
                         "0 manually confirmed; 1 dead; 2 not checked" + self.EXCLUDED)
        self.assertEqual(check.details, [pages[4] + " -> HTTP 403",
                                         "arxiv.org -> HTTP 406 (throttled), Retry-After 30: 2 URLs not checked." + self.STOP])

    def test_links_throttle_on_get_fallback_and_confirmations_do_not_hide_a_stop(self):
        pages = ["https://example.org/a", "https://example.org/b"]
        self.write_links(pages)
        (self.root / "research/link-confirmations.txt").write_text("".join(f"2026-09-11 {url} -- Checked manually\n" for url in pages))
        check, events = self.links(page_status={("HEAD", pages[0]): 405, ("GET", pages[0]): 429}, retry_after="45")
        self.assertEqual(events[3:], [("HEAD", pages[0]), ("sleep", 3.0), ("GET", pages[0])])
        self.assertFalse(check.ok)
        self.assertEqual(check.observed, "4 unique URLs; 2 arXiv URLs as 2 ids via 2 OAI GetRecord requests; "
                         "0 manually confirmed; 0 dead; 2 not checked" + self.EXCLUDED)
        self.assertEqual(check.details, ["example.org -> HTTP 429 (throttled), Retry-After 45: 2 URLs not checked." + self.STOP])

    def test_skip_links_never_fetches(self):
        def guard(*args, **kwargs):
            raise AssertionError("live access")
        with self.assertRaisesRegex(AssertionError, "live access"):
            guard()
        checks = self.run_checks(fetch=guard)
        self.assertTrue(all(c.ok for c in checks), checks)
        # url_ok preserves the old exception-to-failure behavior; prove the guard is used.
        self.assertEqual(verify.url_ok(URLS[0], fetch=guard), (False, "live access"))

    def test_cli(self):
        result = subprocess.run([sys.executable, "-m", "research_tools", "verify", "--skip-links", "--base-ref", "HEAD"],
                                cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(len(result.stdout.splitlines()), 12)
        self.assertTrue(all(line.startswith("[PASS]") for line in result.stdout.splitlines()))

    def test_cli_include_triage_links_reaches_link_check(self):
        options, events = self.link_fakes()
        run = verify.run
        with (patch.object(verify, "__file__", str(self.root / "research_tools/verify.py")),
              patch.object(verify, "run", side_effect=lambda *args, **kwargs: run(*args, **kwargs, **options)),
              redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO())):
            self.assertEqual(main(["verify", "--include-triage-links", "--base-ref", "HEAD"]), 0)
        self.assertEqual(events, self.oai_events(*self.FIXTURE_IDS, "2605.29277", "2605.29711", "2605.30244"))
        self.assertIn("[PASS] link liveness: 5 unique URLs", stdout.getvalue())

    def test_cli_profile_flag_is_validated(self):
        raw = json.loads((REPO / "research/scouts/config.json").read_text())
        raw["keyword_groups"] = {}
        custom = self.root / "profile.json"
        custom.write_text(json.dumps(raw))
        result = subprocess.run([sys.executable, "-m", "research_tools", "verify", "--skip-links",
                                 "--base-ref", "HEAD", "--profile", str(custom)],
                                cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        failed = [line for line in result.stdout.splitlines() if line.startswith("[FAIL]")]
        self.assertEqual(len(failed), 1, result.stdout)
        self.assertIn("scout config / query shape", failed[0])
        self.assertIn("keyword_groups block missing or empty", result.stdout)
