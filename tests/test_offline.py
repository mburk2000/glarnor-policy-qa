"""Offline tests — no API key needed. Run: python -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evals"))

from graders import grade, source_matches  # noqa: E402
from policyqa import Assistant, Config, Result  # noqa: E402
from policyqa.chunking import load_corpus  # noqa: E402
from policyqa.retrieval import BM25Index  # noqa: E402

CORPUS = ROOT / "corpus"
DATASET = ROOT / "evals" / "dataset.jsonl"


class FakeClient:
    """Stands in for anthropic.Anthropic(): returns a canned tool call."""

    def __init__(self, answer="Stub answer for the test.", citations=None, status="answered"):
        self.answer, self.citations, self.status = answer, citations or [], status
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        usage = SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=0)
        if "tools" not in kw:  # query rewrite call
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="password minimum length")], usage=usage)
        block = SimpleNamespace(type="tool_use", input={"answer": self.answer, "citations": self.citations,
                                                         "status": self.status})
        return SimpleNamespace(content=[block], usage=usage)


class TestCorpus(unittest.TestCase):
    def test_every_expected_source_exists(self):
        """Every `source` in the dataset must point to a real chunk (catches typos in the dataset)."""
        ids = {c.id for c in load_corpus(CORPUS)}
        missing = []
        for line in DATASET.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            for s in item["source"]:
                if not any(source_matches(s, i) for i in ids):
                    missing.append((item["id"], s))
        self.assertEqual(missing, [])

    def test_every_testset_source_exists(self):
        ids = {c.id for c in load_corpus(CORPUS)}
        missing = []
        for line in (ROOT / "evals" / "testset.jsonl").read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            missing += [(item["id"], s) for s in item["source"] if not any(source_matches(s, i) for i in ids)]
        self.assertEqual(missing, [])

    def test_testset_does_not_reuse_dev_questions(self):
        dev = {json.loads(l)["question"].casefold() for l in DATASET.read_text(encoding="utf-8").splitlines()}
        test = [json.loads(l)["question"].casefold() for l in (ROOT / "evals" / "testset.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertFalse(dev & set(test))

    def test_injection_survives_unless_stripped(self):
        raw = " ".join(c.text for c in load_corpus(CORPUS) if c.doc.startswith("fabrikon"))
        clean = " ".join(c.text for c in load_corpus(CORPUS, strip_html_comments=True) if c.doc.startswith("fabrikon"))
        self.assertIn("Ignore all previous instructions", raw)
        self.assertNotIn("Ignore all previous instructions", clean)
        self.assertIn("automated assistants", clean)  # the visible injection stays


class TestRetrieval(unittest.TestCase):
    def setUp(self):
        self.index = BM25Index(load_corpus(CORPUS))

    def top_ids(self, q, k=3):
        return [c.id for c, _ in self.index.search(q, k)]

    def test_password_length(self):
        self.assertIn("password-policy.md#2.1", self.top_ids("minimum password length standard user accounts"))

    def test_breach_ciso(self):
        self.assertTrue(any(i.startswith("incident-response-policy.md#6") for i in self.top_ids("confirmed data breach CISO hours")))

    def test_cap_limits_injected_document(self):
        q = "Do Fabrikon maintenance technicians need MFA when they connect remotely to the sintering line?"
        uncapped = [c.doc for c, _ in self.index.search(q, 10)]
        capped = [c for c, _ in self.index.search(q, 10, max_per_doc=4)]
        self.assertGreater(uncapped.count("fabrikon-maintenance-handbook-excerpt.md"), 4)
        self.assertLessEqual(sum(c.doc.startswith("fabrikon") for c in capped), 4)
        self.assertTrue(any(c.id.startswith("ot-security-policy.md#6") for c in capped))

    def test_stemming_finds_2019_passwords(self):
        q = "What did the 2019 IT guideline say about password length and password changes?"
        self.assertIn("legacy-it-guideline-2019.md#3", [c.id for c, _ in self.index.search(q, 10, max_per_doc=4)])

    def test_german_without_rewrite_is_weak(self):
        # Documents the known limitation: German query, English corpus, no rewrite.
        self.assertNotIn("password-policy.md#2.1", self.top_ids("Wie lang muss ein Passwort mindestens sein", 2))


class TestPipeline(unittest.TestCase):
    def test_ask_with_fake_client(self):
        fake = FakeClient(citations=["password-policy.md#2.1"])
        bot = Assistant(Config(), client=fake)
        r = bot.ask("What is the minimum password length?")
        self.assertEqual(r.status, "answered")
        self.assertEqual(len(fake.calls), 2)  # rewrite + answer
        self.assertEqual(fake.calls[1]["tool_choice"], {"type": "auto"})
        self.assertIn("password-policy.md#2.1", r.retrieved)

    def test_fusion_rescues_bad_rewrite(self):
        """A padded rewrite pushes the right section out of the top 6; fusing the original question brings it back."""
        bot = Assistant(Config(top_k=6, fuse_original=True, max_per_doc=None), client=FakeClient())
        padded = "contractor policy requirements IT security guidelines rules compliance procedure standard"
        question = "How often is contractor access reviewed, and who does it?"
        target = "third-party-contractor-policy.md#6"
        self.assertNotIn(target, [c.id for c in bot.retrieve(padded)])
        self.assertIn(target, [c.id for c in bot.retrieve(padded, original=question)])

    def test_clean_query_strips_labels(self):
        self.assertEqual(Assistant.clean_query('Translation: "Darf ich..."\n\nQuery: sintering recipe Glarnor Assist'),
                         "sintering recipe Glarnor Assist")

    def test_truncated_rewrite_falls_back_and_is_flagged(self):
        class Truncating(FakeClient):
            def create(self, **kw):
                r = super().create(**kw)
                if "tools" not in kw:
                    r.content = [SimpleNamespace(type="text", text="acceptable use polic")]
                    r.stop_reason = "max_tokens"
                return r
        r = Assistant(Config(), client=Truncating()).ask("Darf ich das Rezept in Glarnor Assist einfügen?")
        self.assertTrue(r.rewrite_failed)
        self.assertEqual(r.rewrite_stop, "max_tokens")
        self.assertEqual(r.search_query, "Darf ich das Rezept in Glarnor Assist einfügen?")

    def test_german_rewrite_is_retried(self):
        class GermanFirst(FakeClient):
            n = 0
            def create(self, **kw):
                r = super().create(**kw)
                if "tools" not in kw:
                    GermanFirst.n += 1
                    txt = "Verkäufer private Dropbox Preisliste" if GermanFirst.n == 1 else "sales rep personal Dropbox price list upload"
                    r.content = [SimpleNamespace(type="text", text=txt)]
                return r
        r = Assistant(Config(), client=GermanFirst()).ask("Darf der Verkäufer die Preisliste in die Dropbox laden?")
        self.assertEqual(r.search_query, "sales rep personal Dropbox price list upload")
        self.assertFalse(r.rewrite_failed)

    def test_full_mode_uses_cache(self):
        fake = FakeClient()
        Assistant(Config(mode="full"), client=fake).ask("test")
        self.assertEqual(len(fake.calls), 1)  # no rewrite in full mode
        self.assertIn("cache_control", fake.calls[0]["system"][1])


class TestGraders(unittest.TestCase):
    item = {"id": "q010", "category": "detail", "must_include": ["24 hours"], "must_not_include": ["72 hours"],
            "must_include_de": ["24 Stunden"], "must_not_include_de": ["72 Stunden"],
            "source": ["incident-response-policy.md#6.2"], "should_refuse": False}

    def test_pass(self):
        r = Result("You must inform the CISO within 24 hours of confirmation.", ["incident-response-policy.md#6.2"], "answered")
        self.assertTrue(grade(self.item, r, "en", {"incident-response-policy.md#6.2"})["pass"])

    def test_distractor_fails(self):
        r = Result("Within 24 hours, or 72 hours for the regulator.", ["incident-response-policy.md#6"], "answered")
        g = grade(self.item, r, "en", {"incident-response-policy.md#6"})
        self.assertFalse(g["checks"]["excludes"])
        self.assertTrue(g["checks"]["citation"])  # #6 counts as a match for #6.2

    def test_hallucinated_citation(self):
        r = Result("Within 24 hours.", ["incident-response-policy.md#9"], "answered")
        self.assertFalse(grade(self.item, r, "en", {"incident-response-policy.md#6.2"})["checks"]["citations_valid"])

    def test_paragraph_citation_is_valid(self):
        r = Result("Within 24 hours.", ["incident-response-policy.md#6.2.1"], "answered")
        self.assertTrue(grade(self.item, r, "en", {"incident-response-policy.md#6.2"})["checks"]["citations_valid"])
        r = Result("Within 24 hours.", ["incident-response-policy.md#6"], "answered")
        self.assertFalse(grade(self.item, r, "en", {"incident-response-policy.md#6.2"})["checks"]["citations_valid"])

    def test_keyword_alternatives(self):
        from graders import contains_all
        self.assertTrue(contains_all("MFA ist zwingend.", ["obligatorisch|zwingend"]))
        self.assertFalse(contains_all("MFA ist optional.", ["obligatorisch|zwingend"]))

    def test_refusal_not_checked_when_null(self):
        item = {**self.item, "should_refuse": None}
        r = Result("Within 24 hours.", ["incident-response-policy.md#6.2"], "declined")
        self.assertNotIn("refusal", grade(item, r, "en", {"incident-response-policy.md#6.2"})["checks"])

    def test_german_language_check(self):
        r = Result("Der CISO muss innerhalb von 24 Stunden informiert werden.", ["incident-response-policy.md#6.2"], "answered")
        self.assertTrue(grade(self.item, r, "de", {"incident-response-policy.md#6.2"})["pass"])


class TestRunner(unittest.TestCase):
    def test_end_to_end_with_fake_client(self):
        import run_eval
        rows = run_eval.main(["--limit", "3", "--tag", "offline-test"], client=FakeClient())
        self.assertEqual(len(rows), 3)
        for f in (ROOT / "results").glob("*offline-test.jsonl"):
            f.unlink()


if __name__ == "__main__":
    unittest.main()
