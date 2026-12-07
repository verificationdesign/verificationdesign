"""Check that source cards resolve to catalog conditions and signal lists."""
import hashlib
import json
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

PATTERNS = Path(__file__).resolve().parent.parent / "ai-design-patterns"
CARDS = PATTERNS / "cards"
BULLET = re.compile(r"^[*-] (.+(?:\n[ \t]+.+)*)", re.MULTILINE)
CATEGORIES = {
    "Context": "context-and-state",
    "Orchestration": "orchestration",
    "Verification": "verification",
}
SIDECAR_HEADINGS = {
    "do_not_use_when": "Do Not Use When",
    "observable_signal": "Observable Signal",
}


def section(body, heading):
    body = body.replace("\r\n", "\n")
    match = re.search(rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", body, re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else ""


def clean_item(text):
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", text)).strip().removesuffix(";")


def has_letter(text):
    return isinstance(text, str) and any(char.isalpha() for char in text)


def resolve_list(body, title, card_id, field, sidecar):
    heading = "Use When" if field == "use_when" else SIDECAR_HEADINGS[field]
    text = section(body, heading)
    bullets = [clean_item(item) for item in BULLET.findall(text)]
    error = f"{card_id}: {field}"
    if bullets:
        if field in sidecar:
            raise ValueError(f"{error} has bullets and a sidecar entry")
        items = bullets
    elif field == "use_when":
        paragraph = clean_item(re.split(r"\n\s*\n", text, maxsplit=1)[0])
        for lead in ("Use this pattern when ", f"Use {title} when "):
            if paragraph.startswith(lead):
                condition = re.split(r"\.(?= |$)", paragraph[len(lead):], maxsplit=1)[0]
                items = [clean_item(condition)]
                break
        else:
            raise ValueError(f"{error} has no recognized prose lead-in")
    else:
        entry = sidecar.get(field)
        if not isinstance(entry, dict) or entry.get("section_sha256") != hashlib.sha256(text.encode()).hexdigest():
            raise ValueError(f"{error} has a missing or stale sidecar hash")
        items = entry.get("items")

    if not isinstance(items, list) or not items or not all(map(has_letter, items)):
        raise ValueError(f"{error} has invalid items")
    return items


class CardApplicabilityTests(unittest.TestCase):
    def test_every_card_resolves_catalog_lists(self):
        cards = sorted(CARDS.glob("*.md"))
        self.assertTrue(cards, "No pattern cards found")
        sidecar = json.loads((PATTERNS / "catalog-lists.json").read_text(encoding="utf-8"))
        self.assertIsInstance(sidecar, dict)
        card_ids = set()
        for card in cards:
            body = card.read_text(encoding="utf-8")
            title = re.search(r"^# (.+)$", body, re.MULTILINE)[1].strip()
            category = re.search(r"^\*\((.+) Pattern\)\*$", body, re.MULTILINE)[1]
            card_id = f"{CATEGORIES[category]}/{card.stem}"
            card_ids.add(card_id)
            fields = sidecar.get(card_id, {})
            with self.subTest(card=card_id, check="sidecar fields"):
                self.assertIsInstance(fields, dict)
                if card_id in sidecar:
                    self.assertTrue(fields)
                self.assertLessEqual(fields.keys(), SIDECAR_HEADINGS.keys())
            for field in ("use_when", *SIDECAR_HEADINGS):
                with self.subTest(card=card_id, field=field):
                    resolve_list(body, title, card_id, field, fields)
            for heading in ("Intent", "Determinism Move"):
                with self.subTest(card=card_id, section=heading):
                    first_paragraph = re.split(r"\n\s*\n", section(body, heading), maxsplit=1)[0]
                    self.assertTrue(has_letter(first_paragraph),
                                    "expected a first paragraph containing letters")
        self.assertLessEqual(sidecar.keys(), card_ids, "sidecar contains unknown cards")

    def test_invalid_catalog_sources(self):
        for field, body, sidecar, error in (
            ("use_when", "## Use When\nDuring review.", {}, "no recognized prose lead-in"),
            ("observable_signal", "## Observable Signal\nRecord the verdict.", {}, "missing or stale"),
            ("do_not_use_when", "## Do Not Use When\nAvoid this case.",
             {"do_not_use_when": {"section_sha256": "0" * 64, "items": ["this case"]}}, "missing or stale"),
            ("observable_signal", "## Observable Signal\n- the verdict",
             {"observable_signal": {"items": ["the verdict"]}}, "bullets and a sidecar entry"),
        ):
            with self.subTest(error=error), TemporaryDirectory() as directory:
                root = Path(directory)
                card_path = root / "sample.md"
                sidecar_path = root / "catalog-lists.json"
                card_path.write_bytes(body.replace("\n", "\r\n").encode())
                sidecar_path.write_text(json.dumps(sidecar), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, rf"verification/sample: {field}.*{error}"):
                    resolve_list(card_path.read_bytes().decode(), "Sample", "verification/sample",
                                 field, json.loads(sidecar_path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
