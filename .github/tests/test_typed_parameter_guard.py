"""Typed JSON from the new backend remains literal-only in public workers."""

import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from input_security import (
    MAX_LITERAL_DEPTH, MAX_PARAMETER_ROWS, PICKLED_PARAM_KEY, TYPED_PARAMS_KEY,
    install_backend_parameter_guard,
)


class TypedParameterGuardTests(unittest.TestCase):
    def setUp(self):
        backend = SimpleNamespace(_PICKLED_PARAM_KEY=PICKLED_PARAM_KEY,
                                  _restore_numeric_keys=lambda value: value,
                                  deserialize_model_params=lambda value: value)
        install_backend_parameter_guard(backend)
        self.deserialize = backend.deserialize_model_params

    def envelope(self, params):
        return {TYPED_PARAMS_KEY: 2, "params": params}

    def test_typed_literals_keep_numeric_keys_tuples_lists_and_scalar_values(self):
        encoded = self.envelope({"kind": "dict", "items": [
            ["class_weight", {"kind": "dict", "items": [[0, 1], [1, 3]]}],
            ["hidden_layer_sizes", {"kind": "tuple", "items": [8, 4]}],
            ["options", {"kind": "list", "items": [.5, None, False, "auto"]}],
        ]})
        expected = {"class_weight": {0: 1, 1: 3}, "hidden_layer_sizes": (8, 4),
                    "options": [.5, None, False, "auto"]}
        self.assertEqual(self.deserialize(encoded, allow_unsafe_pickle=False), expected)
        self.assertEqual(self.deserialize(json.dumps(encoded)), expected)
        self.assertEqual(self.deserialize(self.envelope({"kind": "dict", "items": []})), {})

    def test_nonliteral_types_cannot_instantiate_objects_or_load_pickle(self):
        for kind in ("pickle", "sklearn", "array", "random_state", "float", "unknown"):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.deserialize(self.envelope({"kind": "dict", "items": [["alpha", {"kind": kind, "items": []}]]}))

    def test_unknown_versions_extra_fields_and_non_dictionary_roots_are_rejected(self):
        empty = self.envelope({"kind": "dict", "items": []})
        for invalid in ({**empty, TYPED_PARAMS_KEY: 3}, {**empty, TYPED_PARAMS_KEY: 2.0},
                        {**empty, "extra": True}, {TYPED_PARAMS_KEY: 2}, self.envelope(1),
                        self.envelope({"kind": "tuple", "items": []})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.deserialize(invalid)

    def test_malformed_nodes_duplicate_keys_and_invalid_keys_are_rejected(self):
        for node in ({"kind": "dict", "items": {}}, {"kind": "dict", "items": [["a"]]},
                     {"kind": "dict", "items": [["a", 1], ["a", 2]]},
                     {"kind": "dict", "items": [[{"kind": "list", "items": []}, 1]]},
                     {"kind": "list", "items": [], "extra": 1}, [1, 2]):
            with self.subTest(node=node), self.assertRaises(ValueError):
                self.deserialize(self.envelope(node))

    def test_nonfinite_values_excessive_depth_and_parameter_count_are_rejected(self):
        for number in (float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.deserialize(self.envelope({"kind": "dict", "items": [["alpha", number]]}))
        nested = 1
        for _ in range(MAX_LITERAL_DEPTH):
            nested = {"kind": "list", "items": [nested]}
        with self.assertRaises(ValueError):
            self.deserialize(self.envelope(nested))
        with self.assertRaises(ValueError):
            self.deserialize(self.envelope({"kind": "dict", "items": [[str(i), i] for i in range(MAX_PARAMETER_ROWS + 1)]}))


if __name__ == "__main__":
    unittest.main()
