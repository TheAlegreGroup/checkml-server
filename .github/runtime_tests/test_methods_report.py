"""Older published backends get the same editable Word download as native ones."""

from pathlib import Path
import json
import sys
import tempfile
import unittest

from docx import Document
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import app


class MethodsReportTests(unittest.TestCase):
    def test_compatibility_report_copies_captured_scores_and_preserves_partial_availability(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pdf = root / "CheckML_report_No_PFI.pdf"
            canvas = Canvas(str(pdf))
            canvas.drawString(40, 750, "CheckML report")
            canvas.save()
            (root / "CheckML_warning_summary.json").write_text(json.dumps({
                "severe": ["Captured severe warning"],
                "moderate": ["Captured moderate one", "Captured moderate two"],
            }), encoding="utf-8")
            paths = app._prepare_methods_reports(root, [pdf], {
                "checkml_version": "2.2.0", "entry_count": 37, "descriptor_count": 2,
                "descriptors": ["x1", "x2"], "target_column": "y", "names_column": "Name",
            }, {"No PFI": {
                "pred_type": "reg", "score_available": False, "score_protocol_available": True,
                "interpolation_score": 8.8, "boundary_score": None,
                "subscores": {"cv": 1.8}, "model": "MVL",
                "cv_test_diagnostic": {"metric": "CV RMSE", "rows": [
                    {"label": "Interpolation", "status": "Pass", "value": "5.9%"},
                    {"label": "Extrapol. high y values", "status": "Unclear", "value": "20.0%"},
                    {"label": "Extrapol. low y values", "status": "Warning", "value": "unbounded"},
                    {"label": "Extrapol. descriptor-space", "status": "N/A", "value": "unavailable"},
                ]},
            }})
            self.assertEqual(paths, [pdf.with_name("CheckML_report_No_PFI_methods.docx")])
            document = Document(paths[0])
            cells = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
            self.assertIn("8.8 / 10.0", cells)
            self.assertIn("N/A / 10.0", cells)
            self.assertIn("1.8", cells)
            for value in ("5.9%", "20.0%", "unbounded", "N/A"):
                self.assertIn(value, cells)
            self.assertEqual([p.text for p in document.paragraphs if p.style.name == "List Bullet"],
                             ["Captured severe warning", "Captured moderate one", "Captured moderate two"])
            self.assertTrue(any("CheckML 2.2.0" in p.text for p in document.paragraphs))
            self.assertTrue(any("[COMPLETE:" in p.text for p in document.paragraphs))
            before = paths[0].read_bytes()
            # A backend's existing native Word output is retained, not rebuilt.
            app._prepare_methods_reports(root, [pdf], {}, {})
            self.assertEqual(paths[0].read_bytes(), before)

    def test_no_pdf_does_not_create_a_successful_methods_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(app._prepare_methods_reports(Path(temporary), [], {}, {}), [])


if __name__ == "__main__":
    unittest.main()
