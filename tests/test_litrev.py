import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "literature-review" / "scripts" / "litrev.py"
SPEC = importlib.util.spec_from_file_location("litrev", SCRIPT)
litrev = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(litrev)


def run(*args, text=None, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=text, capture_output=True, text=True, env=env)


class Dois(unittest.TestCase):
    def test_extracts_dois_from_links_html_and_plain_text(self):
        text = (
            "See [A 2015](https://doi.org/10.1038/nature14539), "
            '<a href="https://doi.org/10.1016/S0140-6736(97)11096-0">B</a> '
            "and 10.1126/science.aaa8415."
        )
        self.assertEqual(
            litrev.extract_dois(text),
            ["10.1016/S0140-6736(97)11096-0", "10.1038/nature14539", "10.1126/science.aaa8415"],
        )

    def test_quotes_a_doi_once(self):
        self.assertEqual(litrev.quote_doi_path("10.1016/S0140-6736(97)11096-0"), "10.1016/S0140-6736%2897%2911096-0")
        self.assertEqual(litrev.quote_doi_path("10.1016/S0140-6736%2897%2911096-0"), "10.1016/S0140-6736%2897%2911096-0")

    def test_finds_dot_segments(self):
        self.assertTrue(litrev.has_dot_segment("10.1000/../x"))
        self.assertTrue(litrev.has_dot_segment("10.1000/a%2F..%2Fb"))
        self.assertFalse(litrev.has_dot_segment("10.1038/nature14539"))

    def test_a_dot_segment_is_refused_without_a_request(self):
        done = run("verify-dois", "10.1000/../x")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), {"10.1000/../x": {"ok": False, "error": "empty or dot segment in DOI"}})

    def test_shortens_author_lists(self):
        self.assertEqual(litrev.short_authors(["A", "B", "C", "D"]), "A; B; C et al.")
        self.assertEqual(litrev.short_authors(["A", ""]), "A et al.")
        self.assertIsNone(litrev.short_authors([]))


class Privacy(unittest.TestCase):
    def test_the_user_agent_names_no_one_by_default(self):
        self.assertEqual(litrev.user_agent(None), "literature-review-skill/1.0")

    def test_the_contact_is_sent_only_when_given(self):
        self.assertEqual(litrev.user_agent("me@example.org"), "literature-review-skill/1.0 (mailto:me@example.org)")
        self.assertEqual(litrev.user_agent("bad (value)"), "literature-review-skill/1.0")

    def test_openalex_stops_without_a_key(self):
        env = {key: value for key, value in os.environ.items() if key != "OPENALEX_API_KEY"}
        done = run("search-openalex", "anything", env=env)
        self.assertEqual(done.returncode, 2)
        self.assertIn("OPENALEX_API_KEY is not set", done.stderr)
        self.assertEqual(done.stdout, "")


class Style(unittest.TestCase):
    def codes(self, draft):
        return [issue["code"] for issue in litrev.style_pass(draft)["issues"]]

    def test_a_clean_draft_passes(self):
        self.assertEqual(litrev.style_pass("# T\n\nThe effect is modest.\n"), {"ok": True, "issues": []})

    def test_flags_framing_narration_and_parenthesised_dois(self):
        draft = "The honest answer is X. All DOIs were verified. [W](https://doi.org/10.1016/S0140-6736(97)11096-0)\n"
        self.assertEqual(self.codes(draft), ["HONEST", "PROCNOTE", "PARENDOI"])

    def test_flags_flat_structure(self):
        self.assertEqual(self.codes("\n".join(f"## Part {i}" for i in range(7))), ["FLATSTRUCT"])

    def test_the_command_reads_standard_input_and_never_fails(self):
        done = run("style-pass", "-", text="The honest answer is no.\n")
        self.assertEqual(done.returncode, 0)
        self.assertFalse(json.loads(done.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
