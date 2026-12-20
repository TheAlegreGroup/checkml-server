"""The worker parameter wrapper retains old and current backend call signatures."""

import ast
from pathlib import Path
import unittest
from unittest.mock import Mock


class ParameterWrapperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[2]
        application = ast.parse((root / "app.py").read_text(encoding="utf-8"))
        runner = next(node.value.value for node in application.body
                      if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == "ROBERT_CAPTURE_RUNNER"
                              for target in node.targets))
        cls.function = next(node for node in ast.parse(runner).body
                            if isinstance(node, ast.FunctionDef) and node.name == "_restore_class_weight_keys")

    def wrapper(self, original):
        namespace = {"_original_dict_formating": original, "_numeric_class_label": float}
        exec(compile(ast.Module(body=[self.function], type_ignores=[]), "<worker parameter wrapper>", "exec"), namespace)
        return namespace["_restore_class_weight_keys"]

    def test_current_backend_keyword_is_forwarded_without_changing_other_parameters(self):
        values = {"class_weight": {"0": 1, "1": 3}, "alpha": .5}
        original = Mock(return_value=values)
        self.assertIs(self.wrapper(original)(values, allow_unsafe_pickle=False), values)
        original.assert_called_once_with(values, allow_unsafe_pickle=False)
        self.assertEqual(values, {"class_weight": {0: 1, 1: 3}, "alpha": .5})

    def test_legacy_backend_is_called_without_new_keywords(self):
        def legacy(params):
            return params

        values = {"alpha": .5}
        self.assertIs(self.wrapper(legacy)(values), values)

    def test_backend_validation_errors_propagate(self):
        original = Mock(side_effect=ValueError("unsafe parameters"))
        with self.assertRaisesRegex(ValueError, "unsafe parameters"):
            self.wrapper(original)({}, allow_unsafe_pickle=False)


if __name__ == "__main__":
    unittest.main()
