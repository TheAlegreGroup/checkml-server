"""Dataset acknowledgements and selection-dependent checks live in separate steps."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import app


class EvaluationSetupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="checkml-setup-")
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "database.csv"
        self.data = pd.DataFrame({
            "Name": [f"sample_{n}" for n in range(37)],
            "Target_values": [n * .7 for n in range(37)],
            "x1": range(37), "x2": [n * .2 for n in range(37)],
        })
        self.data.to_csv(self.path, index=False)

    def validate(self, target="Target_values", names="Name", problem="Regression", confirmed=False):
        return app.validate_training_selection(
            str(self.path), target, names, problem, app.MODEL_SOURCE_DEFAULT,
            confirmed, True, True,
            confirm_selection_reporting=True,
        )

    def test_upload_shows_scope_counts_before_any_selection_and_resets_problem_type(self):
        for problem in (None, "Regression", "Classification"):
            with self.subTest(previous_problem=problem):
                result = app.inspect_training_csv(str(self.path), problem)
                self.assertIn("2 final descriptor column(s)", result[9].label)
                self.assertIn("excluding any variables removed during feature selection", result[9].label)
                self.assertIn("37 datapoints, corresponding to all the training, validation and held-out test entries used (i.e., not only a subset).", result[11].label)
                self.assertNotIn("input-status-panel", result[8] + result[10])
                self.assertFalse(result[9].value)
                self.assertFalse(result[11].value)
                self.assertEqual(result[16].label, app.LEAKAGE_ACKNOWLEDGEMENT)
                self.assertFalse(result[16].value)
                self.assertIsNone(result[1].value)
                self.assertIsNone(result[2].value)
                self.assertIsNone(result[13].value)
                self.assertIn("target values column, name column and problem type", result[12])
                self.assertIn("Dataset preview</strong> box to view the first 37 rows", result[3])
                self.assertIn("Dataset loaded correctly", result[3])
                self.assertIn("input-status-panel pass", result[3])
                self.assertIn("To load a different CSV", result[3])
                self.assertNotIn("total columns", result[3])
                self.assertFalse(result[4].interactive)

    def test_partition_column_is_not_counted_as_a_descriptor(self):
        for column in ("Set", "set", "SET"):
            with self.subTest(column=column):
                data = self.data.assign(**{column: "Training"})
                data.to_csv(self.path, index=False)
                result = app.inspect_training_csv(str(self.path))
                self.assertIn("2 final descriptor column(s)", result[9].label)
                self.assertIn("2 descriptors", result[3])
                self.assertIn("one name/ID column and one target column", result[3])
                self.assertIn("one <code>Set</code> split column excluded", result[3])
                self.assertIn("5 total columns", result[3])
                self.assertIn("box to view the first 37 rows", result[3])

    def test_leakage_and_reporting_acknowledgement_is_required_and_resets_per_upload(self):
        for confirmed in (False, True):
            _, button = app.validate_training_selection(
                str(self.path), "Target_values", "Name", "Regression", app.MODEL_SOURCE_DEFAULT,
                False, True, True, confirm_selection_reporting=confirmed,
            )
            self.assertEqual(button.interactive, confirmed)
        for controls in (app.inspect_training_csv(str(self.path)), app.reset_training_csv()):
            self.assertFalse(controls[16].value)
        with patch.object(app.BACKENDS, "get") as backend, patch.object(app.subprocess, "Popen") as launch:
            output = list(app.run_evaluate(
                str(self.path), "Target_values", "Name", "Regression", False, True, True,
                app.MODEL_SOURCE_DEFAULT, None, None, None, None,
            ))[-1]
        self.assertIn("feature-selection/tuning leakage", output[0])
        backend.assert_not_called()
        launch.assert_not_called()

    def test_partial_setup_stays_neutral_and_cannot_enable_evaluation(self):
        for target, names, problem in ((None, None, None), ("Target_values", None, None),
                                        ("Target_values", "Name", None),
                                        (None, "Name", "Regression")):
            with self.subTest(target=target, names=names, problem=problem):
                status, button = self.validate(target, names, problem, True)
                self.assertIn("input-status-panel info", status)
                self.assertIn("Please select", status)
                self.assertNotIn("Input check failed", status)
                self.assertFalse(button.interactive)

    def test_valid_columns_and_regression_show_a_pass(self):
        status, button = self.validate()
        self.assertIn("input-status-panel pass", status)
        self.assertIn("Setup check passed", status)
        self.assertIn("name/ID column (<strong>Name</strong>)", status)
        self.assertIn("target values column (<strong>Target_values</strong>)", status)
        self.assertIn("problem type (<strong>Regression</strong>) were loaded correctly", status)
        self.assertNotIn("Dataset preview", status)
        self.assertTrue(button.interactive)
        status, button = self.validate(target="Name")
        self.assertIn("Setup check failed", status)
        self.assertNotIn("Input check failed", status)
        self.assertFalse(button.interactive)

    def test_binary_regression_requires_intent_confirmation_before_showing_a_pass(self):
        self.data["Target_values"] = [n % 2 for n in range(37)]
        self.data.to_csv(self.path, index=False)
        warning, checkbox = app._problem_type_controls(str(self.path), "Target_values", "Regression")
        self.assertIn("37 datapoints and 2 distinct", warning)
        self.assertIn("problem-type-needed", warning)
        self.assertFalse(checkbox.value)
        status, button = self.validate()
        self.assertEqual(status, "")
        self.assertFalse(button.interactive)
        status, button = self.validate(confirmed=True)
        self.assertIn("input-status-panel pass", status)
        self.assertTrue(button.interactive)

    def test_classification_errors_do_not_remove_dataset_acknowledgements(self):
        self.data["Target_values"] = list(range(36)) + [0]
        self.data.to_csv(self.path, index=False)
        result = app.inspect_training_csv(str(self.path))
        self.assertIn("descriptor-scope-needed", result[8])
        self.assertIn("datapoint-scope-needed", result[10])
        status, button = app.validate_training_selection(
            str(self.path), "Target_values", "Name", "Classification", app.MODEL_SOURCE_PICKER,
            True, True, True,
            confirm_selection_reporting=True,
        )
        self.assertIn("input-status-panel fail", status)
        self.assertIn("Each target class needs at least", status)
        self.assertIn("Setup check failed", status)
        self.assertFalse(button.interactive)
        warning, _ = app._problem_type_controls(str(self.path), "Target_values", "Classification")
        self.assertIn("36 distinct values across 37 datapoints", warning)

    def test_role_changes_reset_only_problem_intent_confirmation(self):
        result = app.dataset_scope_result("latest", str(self.path), {
            "request": "latest", "selection": ["Target_values", "Name", "Regression"],
        })
        self.assertEqual(len(result["controls"]), 2)
        self.assertFalse(result["controls"][1]["value"])

    def test_clear_removes_scope_checks_and_leaves_problem_type_unselected(self):
        result = app.reset_training_csv()
        self.assertEqual(result[8], "")
        self.assertEqual(result[10], "")
        self.assertIsNone(result[13].value)
        self.assertIn("Please select", result[12])

    def test_model_errors_do_not_fail_column_and_problem_checks(self):
        result = app.validate_training_request(
            "model-error", str(self.path), "Target_values", "Name", "Regression",
            app.MODEL_SOURCE_CSV, False, True, True,
            confirm_selection_reporting=True,
        )
        self.assertIn("input-status-panel pass", result["status"])
        self.assertIn("Upload the model hyperparameters CSV", result["model_status"])
        self.assertFalse(result["valid"])

    def test_user_split_confirmation_is_hidden_until_a_set_column_is_uploaded(self):
        initial = next(component["props"] for component in app.demo.config["components"]
                       if component["props"].get("elem_id") == "user-split-confirmation")
        self.assertFalse(initial["visible"])
        self.assertFalse(initial["interactive"])
        uploaded = app.inspect_training_csv(str(self.path))
        self.assertEqual(uploaded[14], "")
        self.assertFalse(uploaded[15].visible)
        self.assertFalse(uploaded[15].interactive)
        self.assertFalse(uploaded[15].value)
        _, button = self.validate()
        self.assertTrue(button.interactive)

    def test_set_column_requires_an_explicit_no_score_acknowledgement(self):
        for column in ("Set", "set", "SET"):
            with self.subTest(column=column):
                data = self.data.copy()
                data[column] = ["Training"] * 29 + ["Test"] * 8
                data.to_csv(self.path, index=False)
                uploaded = app.inspect_training_csv(str(self.path))
                self.assertIn("user-split-needed", uploaded[14])
                self.assertIn("No CheckML scores will be provided", uploaded[14])
                self.assertTrue(uploaded[15].visible)
                self.assertTrue(uploaded[15].interactive)
                self.assertFalse(uploaded[15].value)
                for confirmed in (False, True):
                    status, button = app.validate_training_selection(
                        str(self.path), "Target_values", "Name", "Regression", app.MODEL_SOURCE_DEFAULT,
                        False, True, True, confirm_user_split=confirmed,
                        confirm_selection_reporting=True,
                    )
                    self.assertIn("input-status-panel pass", status)
                    self.assertEqual(button.interactive, confirmed)
        cleared = app.reset_training_csv()
        self.assertEqual(cleared[14], "")
        self.assertFalse(cleared[15].value)
        self.assertFalse(cleared[15].visible)
        self.assertFalse(cleared[15].interactive)

    def test_direct_evaluation_cannot_bypass_user_split_confirmation_or_test_rows(self):
        self.data["Set"] = ["Training"] * 29 + ["Test"] * 8
        self.data.to_csv(self.path, index=False)
        with patch.object(app.BACKENDS, "get") as backend, patch.object(app.subprocess, "Popen") as launch:
            result = list(app.run_evaluate(
                str(self.path), "Target_values", "Name", "Regression", False, True, True,
                app.MODEL_SOURCE_DEFAULT, None, None, None, None,
                confirm_selection_reporting=True,
            ))[-1]
        self.assertIn("Confirm that the Set column", result[0])
        backend.assert_not_called()
        launch.assert_not_called()
        self.data["Set"] = "Training"
        self.data.to_csv(self.path, index=False)
        with patch.object(app.subprocess, "Popen") as launch:
            result = list(app.run_evaluate(
                str(self.path), "Target_values", "Name", "Regression", False, True, True,
                app.MODEL_SOURCE_DEFAULT, None, None, None, None, confirm_user_split=True,
                confirm_selection_reporting=True,
            ))[-1]
        self.assertIn("must mark at least two rows as Test", result[0])
        launch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
