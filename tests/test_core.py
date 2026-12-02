"""Unit tests for the deterministic parts (no agent calls). Run: python -m unittest discover tests"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import evaluate  # noqa: E402
import pipeline  # noqa: E402

DOC = """INSTITUTION: Test U
SOURCE: Test policy
URL: https://example.edu/ai-policy-unless-permitted
LEVEL: department

EXCERPTS:
- Students may not use GenAI tools unless expressly permitted.
- AI can act as a tutor — a helpful one.
"""


class QuoteCheck(unittest.TestCase):
    def test_exact_quote_found(self):
        self.assertTrue(pipeline.quote_ok("Students may not use GenAI tools unless expressly permitted.", DOC))

    def test_case_space_and_trailing_punctuation_ignored(self):
        self.assertTrue(pipeline.quote_ok("students  may not use genai tools unless expressly permitted", DOC))

    def test_unicode_dash_normalized(self):
        self.assertTrue(pipeline.quote_ok("AI can act as a tutor - a helpful one", DOC))

    def test_paraphrase_rejected(self):
        self.assertFalse(pipeline.quote_ok("Students cannot use AI unless permitted", DOC))

    def test_metadata_header_not_quotable(self):
        # The URL contains "unless-permitted"; header text must not count as policy evidence.
        self.assertFalse(pipeline.quote_ok("ai-policy-unless-permitted", DOC))

    def test_empty_quote_only_ok_for_absent_labels(self):
        self.assertTrue(pipeline.grounded("disclosure", "not_stated", "", DOC))
        self.assertFalse(pipeline.grounded("disclosure", "required", "", DOC))

    def test_all_corpus_docs_have_excerpts(self):
        for f in os.listdir(pipeline.RAW):
            self.assertIn("EXCERPTS:", pipeline.load_doc(f[:-4]), f)


class Metrics(unittest.TestCase):
    def test_kappa_perfect_and_chance(self):
        self.assertEqual(evaluate.kappa(list("aabb"), list("aabb")), 1.0)
        self.assertEqual(evaluate.kappa(list("abab"), list("aabb")), 0.0)

    def test_rule_checks(self):
        self.assertTrue(evaluate.complies("ai_collaboration", "yes", "use GAI as a tutor"))
        self.assertFalse(evaluate.complies("ai_collaboration", "yes", "AI is a useful tool"))
        self.assertTrue(evaluate.complies("stance", "prohibited_by_default", "not allowed unless permitted"))
        self.assertIsNone(evaluate.complies("tone", "balanced", "anything"))


class ToneRule(unittest.TestCase):
    def c(self, b, r, main="neither"):
        return {"benefit_count": b, "risk_count": r, "procedure_count": 0, "main_message": main}

    def test_lead_of_two_decides(self):
        self.assertEqual(pipeline.tone_rule(self.c(4, 2)), "positive")
        self.assertEqual(pipeline.tone_rule(self.c(1, 3)), "cautious")

    def test_close_counts_use_main_message(self):
        self.assertEqual(pipeline.tone_rule(self.c(2, 2)), "balanced")
        self.assertEqual(pipeline.tone_rule(self.c(2, 1, "benefit")), "positive")
        self.assertEqual(pipeline.tone_rule(self.c(2, 3, "risk")), "cautious")

    def test_tone_schema_only_with_flag(self):
        plain = pipeline.schema_for("coder_tone", "tone")
        counted = pipeline.schema_for("coder_tone", "tone", {"tone_by_counts": True})
        self.assertNotIn("benefit_count", plain["properties"])
        self.assertIn("benefit_count", counted["required"])
        single = pipeline.schema_for("single_agent", None, {"tone_by_counts": True})
        self.assertIn("main_message", single["properties"]["tone"]["required"])


class Specs(unittest.TestCase):
    def test_every_version_has_every_agent(self):
        need = ["extractor", "coder_stance", "coder_tone", "coder_collab", "coder_disclosure",
                "critic", "adjudicator", "single_agent"]
        for v in os.listdir(pipeline.AGENTS):
            for a in need:
                self.assertTrue(os.path.exists(os.path.join(pipeline.AGENTS, v, a + ".md")), f"{v}/{a}")

    def test_schemas_are_valid_json_with_enums(self):
        for a in ["extractor", "critic", "single_agent"]:
            json.dumps(pipeline.schema_for(a))
        s = pipeline.schema_for("coder_stance", "stance")
        self.assertEqual(s["properties"]["label"]["enum"], pipeline.LABELS["stance"])


if __name__ == "__main__":
    unittest.main()
