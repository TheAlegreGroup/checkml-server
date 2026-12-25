"""Test-only launcher for result ownership, using clearly simulated results.

No scientific claims are tested here. The normal browser suite still performs
three unmodified ROBERT evaluations; cancellation tests use real OS workers.
"""

from pathlib import Path
import json
import os
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import app
from result_provenance import EvaluationProvenance
from report_cases import case, summary_pdf

# This suite simulates evaluations and exercises result ownership/rendering.
# Use the host catalog for its controls too; the normal UI suite checks real
# version-specific catalogs, and its scientific journeys use the real releases.
for backend in app.BACKENDS.versions.values():
    backend.builtin = True


def simulated_evaluation(*args, **kwargs):
    source = Path(args[0])
    performance_case = source.stem.startswith("performance_")
    load_started = time.perf_counter()
    dataframe = app._read_csv(source)
    metrics = {"csv_read_seconds": time.perf_counter() - load_started,
               "rows": len(dataframe), "columns": len(dataframe.columns), "csv_bytes": source.stat().st_size}
    if args[7] == app.MODEL_SOURCE_CSV:
        parameters = app._read_model_params_csv(args[10], args[3], args[12])
        model = parameters.loc[parameters["param"].eq("model"), "value"].iloc[0]
    elif args[7] == app.MODEL_SOURCE_PICKER:
        model = args[8]
    else:
        model = "MVL (multivariate linear)"
    provenance = EvaluationProvenance(
        dataset_filename=source.name, target_column=args[1], model=model,
        problem_type=args[3], checkml_version=args[12], entry_count=len(dataframe),
        descriptor_count=len(app._descriptor_columns(dataframe, args[1], args[2])),
    )
    if source.stem == "slow_evaluation":
        yield app._empty_evaluation_outputs("Preparing simulated evaluation…")
        time.sleep(3)
    directory = Path(tempfile.mkdtemp(prefix="lifecycle_", dir=app.REPORT_ROOT))
    report = directory / "Simulated_report.pdf"
    agreement_case = source.stem.startswith("report_agreement_")
    if agreement_case:
        report_data, report_warnings, expected = case(classification=args[3] == "Classification", available="Set" not in dataframe.columns)
        report.write_bytes(summary_pdf(expected))
    else:
        with app.fitz.open() as document:
            for index in range(45 if "lazy_previews" in source.stem else 1):
                document.new_page().insert_text((50, 50), f"Simulated results for interface lifecycle testing, page {index + 1}")
            document.save(str(report))
    archive = directory / "Simulated_results.zip"
    metadata = directory / "CheckML_evaluation.json"
    provenance.write_json(metadata)
    with zipfile.ZipFile(archive, "w") as output:
        output.write(report, report.name)
        output.write(metadata, metadata.name)
    log = app.JOB_ROOT / (directory.name + ".txt")
    log.write_text("REPORT\nSimulated evaluation completed\n", encoding="utf-8")
    app._write_live_status(log, "success")
    output = list(app._empty_evaluation_outputs("✅ **Results are ready.**"))
    output[2] = "Simulated evaluation completed"
    output[1] = '<div class="checkml-dashboard"><div class="score-card">Simulated score</div></div>'
    if performance_case:
        report_data, report_warnings, _ = case(classification=args[3] == "Classification")
    if agreement_case or performance_case:
        output[1] = app._diagnostic_dashboard(
            [report], problem_type=args[3], report_data={"No PFI": report_data},
            captured_warnings=report_warnings, version_text=f"CheckML {args[12]}",
        )
    result_help_case = source.stem.startswith("result_help_")
    if source.stem in {"available_scores", "unavailable_scores", "contrast_scores"} or result_help_case:
        # Render the production dashboard with deliberately high stored values:
        # a manual Set partition must still suppress every subscore fill.
        available = "Set" not in dataframe.columns
        data = {
            "score_available": available, "unavailable_reason": None if available else "user_set",
            "interpolation_score": 8.0, "boundary_score": 10.0,
            "interpolation_subscores": [
                {"label": "1. Model vs flawed models", "value": 0, "penalty": True},
                {"label": "2. CV predictions", "value": 2, "maximum": 2},
                {"label": "3. Test set predictions", "value": 2, "maximum": 2},
                {"label": "4. Train vs validation gap", "value": 1, "maximum": 2},
                {"label": "5. CV vs test consistency", "value": 2, "maximum": 2},
                {"label": "6. Prediction stability", "value": 1, "maximum": 2},
            ],
            "boundary_subscores": [
                {"label": "Extrapolation to higher y values", "value": 4, "maximum": 4},
                {"label": "Extrapolation to lower y values", "value": 4, "maximum": 4},
                {"label": "Descriptor-space extrapolation", "value": 2, "maximum": 2},
            ],
        }
        if result_help_case:
            classification = args[3] == "Classification"
            labels = ["Interpolation"] if classification else [
                "Interpolation", "Extrapol. high y values", "Extrapol. low y values", "Extrapol. descriptor-space",
            ]
            data["cv_test_diagnostic"] = {
                "metric": "CV MCC" if classification else "CV RMSE",
                "missing": source.stem.endswith("_missing"),
                "rows": [
                    {"status": status, "label": label, "value": "20.0%"}
                    for label, status in zip(labels, ("Pass", "Unclear", "Warning", "Pass"))
                ],
            }
        output[1] = app._diagnostic_dashboard(
            [report], problem_type=args[3], report_data={"No PFI": data},
            captured_warnings={
                "severe": ["Failing required tests (Section B.1)"],
                "moderate": ["Difficult to extrapolate new predictions in the upper zone (Section B.1)"],
            } if source.stem == "result_help_zoom" else None,
            version_text=f"CheckML {args[12]}",
        )
        if source.stem == "contrast_scores":
            data["interpolation_subscores"][0]["value"] = -1
            for row, value in zip(data["interpolation_subscores"][1:], (0, .5, 1, 1.5, 2)):
                row["value"] = value
            data["cv_test_diagnostic"] = {
                "metric": "CV RMSE", "rows": [
                    {"status": state, "label": label, "value": "20.0%"}
                    for state, label in zip(("Pass", "Unclear", "Warning", "N/A"),
                                            ("Interpolation", "Upper zone", "Lower zone", "Descriptor space"))
                ],
            }
            warnings = {"severe": ["Failing required tests (Section B.1)"],
                        "moderate": ["Difficult to extrapolate new predictions in the upper zone (Section B.1)"]}
            rendered = []
            for interpolation, boundary in ((1, 3), (5, 7), (9, 9)):
                sample = {**data, "interpolation_score": interpolation, "boundary_score": boundary}
                rendered.append(app._diagnostic_dashboard(
                    [report], problem_type=args[3], report_data={"No PFI": sample},
                    captured_warnings=warnings, version_text=f"CheckML {args[12]}",
                ))
            # Use production progress markup and heartbeat rendering for each
            # state. These samples exist only in this test launcher.
            progress = []
            for state in ("running", "success", "error"):
                app._write_live_status(log, state)
                progress.append(app.poll_live_log({"path": str(log)})[1])
            app._write_live_status(log, "success")
            output[1] = "".join(rendered) + '<section class="contrast-progress-samples">' + "".join(progress) + '</section>'
    output[3] = [str(report)]
    output[4] = str(archive)
    output[5] = "<p>Open the PDF report tab to load its preview.</p>"
    output[6] = {"_report_paths": [str(report)]}
    if performance_case:
        metrics.update({"server_store_bytes": len(json.dumps(output[6]).encode("utf-8")),
                        "preparation_png_count": 0,
                        "postprocessing_seconds": time.perf_counter() - load_started})
        (Path(os.environ["CHECKML_TEST_ARTIFACTS"]) / f"{source.stem}.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    output[7] = str(log)
    output[8] = app._workflow_progress_html(["REPORT"], "success")
    output[9] = {"path": str(log), "active": False}
    output[10] = "diagnosis"
    output[11] = '<div class="results-notice"><strong>Results ready</strong><p>Simulated evaluation</p></div>' + provenance.render_html()
    yield tuple(output)


app._evaluate_model = simulated_evaluation
app.launch_app()
