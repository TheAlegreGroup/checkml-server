"""Large interface workloads use real rendering and explicitly simulated predictions."""

import json
import os
from pathlib import Path
import platform
import time
from urllib.parse import urlsplit

from playwright.sync_api import expect

from performance_cases import large_dataset
from support import BrowserCase


class InterfacePerformanceTests(BrowserCase):
    def test_01_moderate_regression(self):
        self.measure_case(rows=1_000, descriptors=30)

    def test_02_online_limits_regression(self):
        self.measure_case(rows=10_000, descriptors=300)

    def test_03_large_classification(self):
        self.measure_case(rows=10_000, descriptors=30, classification=True)

    def measure_case(self, *, rows, descriptors, classification=False):
        case_name = f"performance_lazy_previews_{rows}_{descriptors}_{'clas' if classification else 'reg'}"
        source = self.artifacts / f"{case_name}.csv"
        large_dataset(source, rows=rows, descriptors=descriptors, classification=classification)
        self.assertLess(source.stat().st_size, 20_000_000)
        metrics = {"engine": self.browser_name, "browser_version": self.browser.version,
                   "platform": platform.platform(), "rows": rows, "descriptors": descriptors,
                   "csv_bytes": source.stat().st_size, "scientific_evaluation": False}
        self.page.evaluate("""() => {
            window.__testInterfacePerformance = {phase: 'upload', previous: performance.now(), gaps: {}};
            const tick = time => {
                const state = window.__testInterfacePerformance;
                const gap = time - state.previous;
                state.gaps[state.phase] = Math.max(state.gaps[state.phase] || 0, gap);
                state.previous = time;
                requestAnimationFrame(tick);
            };
            requestAnimationFrame(tick);
        }""")
        preview_requests, callback_requests = [], []
        def request_observed(request):
            path = urlsplit(request.url).path
            if path.startswith('/checkml-preview/'):
                preview_requests.append(request.url)
            if request.method == 'POST' and path.endswith(('/run/predict', '/queue/join')):
                callback_requests.append(request.url)
        self.page.on("request", request_observed)

        def phase(name):
            self.page.evaluate("name => { const s = window.__testInterfacePerformance; s.phase = name; s.previous = performance.now(); }", name)

        try:
            started = time.perf_counter()
            self.upload(source, configure=True)
            expect(self.page.locator("#setup-status .input-status-panel.pass")).to_be_visible(timeout=90_000)
            metrics["upload_seconds"] = time.perf_counter() - started
            expect(self.page.locator("#dataset-status .input-status-panel.pass")).to_contain_text(f"{rows:,} entries")
            expect(self.page.locator("#dataset-status .input-status-panel.pass")).to_contain_text(f"{descriptors:,} descriptors")
            toggle = self.page.locator("#dataset-preview > .label-wrap")
            toggle.press("Enter")
            expect(self.page.locator("#dataset-preview table")).to_contain_text("sample_00000")
            self.assertLessEqual(self.page.locator("#dataset-preview table tr").count(), 101)
            self.assertLessEqual(self.page.locator("#dataset-preview table td").count(), 6_000)
            expect(self.page.locator("#dataset-preview table")).not_to_contain_text("sample_00100")
            toggle.press("Enter")
            if classification:
                self.page.locator("#problem-type").get_by_role("radio", name="Classification", exact=True).check()
                expect(self.page.locator("#model-source input")).to_have_value("Pick a scikit-learn model")
            started = time.perf_counter()
            self.confirm_scope()
            if classification:
                # Numeric class labels require an explicit intent confirmation.
                self.page.locator('#problem-type-confirmation input[type="checkbox"]').check()
                self.select("sklearn-estimator", "LogisticRegression")
            expect(self.page.locator("#run-button")).to_be_enabled(timeout=90_000)
            metrics["confirmation_seconds"] = time.perf_counter() - started
            phase("results")
            started = time.perf_counter()
            self.page.locator("#run-button").click()
            self.wait_for_results()
            metrics["results_seconds"] = time.perf_counter() - started
            self.assertEqual(preview_requests, [], "Result preparation eagerly requested previews")
            server = json.loads((Path(os.environ["CHECKML_TEST_ARTIFACTS"]) / f"{case_name}.json").read_text())
            metrics["server"] = server
            self.assertEqual(server["preparation_png_count"], 0)
            self.assertLess(server["server_store_bytes"], 16 * 1024 * 1024)
            self.assertLess(server["postprocessing_seconds"], 60)
            for removed_tab in ("Interactive plots", "Figures"):
                expect(self.page.get_by_role("tab", name=removed_tab, exact=True)).to_have_count(0)
            phase("pdf")
            self.page.get_by_role("tab", name="PDF report", exact=True).click()
            pages = self.page.locator(".pdf-preview-page")
            expect(pages).to_have_count(40, timeout=30_000)
            expect(pages.first.locator("img")).to_be_visible(timeout=15_000)
            self.assertIsNone(pages.nth(39).locator("img").get_attribute("src"))
            self.assertLess(len(set(preview_requests)), 10, "PDF opening eagerly fetched most pages")
            self.page.get_by_role("tab", name="Diagnosis", exact=True).click()
            self.assertLess(metrics["upload_seconds"], 90)
            self.assertLess(metrics["results_seconds"], 90)
        finally:
            metrics["max_frame_gaps_ms"] = self.page.evaluate("window.__testInterfacePerformance.gaps")
            (self.artifacts / "performance.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
