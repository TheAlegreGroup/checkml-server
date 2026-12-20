"""Documentation exports and warning matching must not attach unrelated advice."""

from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".github/scripts"))
from sync_warning_guidance import export_guidance
from warning_guidance import CATALOG, guidance_for, guidance_html, _inline_rst


def documentation(*, second_actions="Take action.", severity="Moderate", omit_action=False):
    header = """         * - Warning as printed in the PDF
           - Problem type
           - Explanation, trigger, and implications
           - Suggested actions
"""
    def row(actions):
        value = ("         * - Shared warning (Section F)\n"
                 "           - Regression\n"
                 f"           - **{severity}.** This is an explanation\n"
                 "             continued on the next line.\n")
        return value if omit_action else value + f"           - {actions}\n"
    return (".. tab-item:: List of warnings\n\n      **Interpolation**\n\n" + header + row("Take action.") +
            "\n      **Boundary robustness**\n\n" + header + row(second_actions) +
            "\n.. tab-item:: CV-Test Split Diagnostic\n")


class Text(HTMLParser):
    def __init__(self, value):
        super().__init__()
        self.parts = []
        self.feed(value)

    def handle_data(self, value):
        self.parts.append(value)


class WarningGuidanceTests(unittest.TestCase):
    def test_export_preserves_multiline_cells_and_merges_shared_warning_without_losing_areas(self):
        payload = export_guidance(documentation())
        self.assertEqual(len(payload["warnings"]), 1)
        entry = payload["warnings"][0]
        self.assertEqual(entry["areas"], ["interpolation", "boundary"])
        self.assertEqual(entry["explanation"], "**Moderate.** This is an explanation continued on the next line.")
        self.assertEqual(entry["actions"], "Take action.")
        self.assertEqual(payload["source_url"], CATALOG["source_url"])
        self.assertEqual(len(payload["source_sha256"]), 64)

    def test_export_rejects_missing_cells_conflicting_guidance_and_unknown_severity(self):
        for source in (documentation(omit_action=True), documentation(second_actions="Contradictory action."),
                       documentation(severity="Unexpected")):
            with self.subTest(source=source), self.assertRaises(ValueError):
                export_guidance(source)

    def test_every_documented_warning_renders_both_columns_without_changing_the_catalog(self):
        before = deepcopy(CATALOG)
        for entry in CATALOG["warnings"]:
            with self.subTest(warning=entry["name"]):
                self.assertEqual(guidance_for(entry["name"]), entry)
                markup = guidance_html(entry["name"])
                self.assertEqual(markup.count('class="warning-guidance-box"'), 2)
                text = "".join(Text(markup).parts)
                self.assertIn("Explanation, trigger, and implications", text)
                self.assertIn("Suggested actions", text)
                for field in ("explanation", "actions"):
                    self.assertIn("".join(Text(_inline_rst(entry[field])).parts), text)
        self.assertEqual(CATALOG, before)

    def test_normalization_and_parameter_names_match_without_fuzzy_section_matching(self):
        self.assertEqual(guidance_for('Potential “faulty” outliers\n(Section E)')["name"],
                         'Potential "faulty" outliers (Section E)')
        template = next(entry["name"] for entry in CATALOG["warnings"] if "{parameter}" in entry["name"])
        for parameter in ("max_features", "min_samples_leaf", "min_samples_split"):
            self.assertEqual(guidance_for(template.replace("{parameter}", parameter))["name"], template)
        for name in ("An unrelated warning (Section B.1)", "Weak CV predictions (Section B.3)",
                     template.replace("{parameter}", "<img src=x onerror=alert(1)>")):
            self.assertIsNone(guidance_for(name))
            self.assertIn("no matching entry", guidance_html(name))
        lower = guidance_for("Predictions do not rank the points in the lower half of the y range (Section B.6)")
        upper = guidance_for("Predictions do not rank the points in the upper half of the y range (Section B.6)")
        self.assertNotEqual(lower["name"], upper["name"])

    def test_inline_documentation_cannot_inject_html(self):
        rendered = _inline_rst('**Severe.** <script>alert(1)</script> ``a < b``')
        self.assertIn("<strong>Severe.</strong>", rendered)
        self.assertIn("<code>a &lt; b</code>", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)


if __name__ == "__main__":
    unittest.main()
