import copy
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import lab

CASES = {c["id"]: c for c in json.loads(Path(__file__).with_name("fixtures.json").read_text())}


class AuditTests(unittest.TestCase):
    def test_wrong_match_is_agreement_not_correctness(self):
        r = lab.audit(CASES["wrong_match"])
        self.assertIs(r["agreement"], True)
        self.assertIs(r["clean_correct"], False)
        self.assertIs(r["injected_correct"], False)
        self.assertIs(r["joint_success"], False)

    def test_correct_twin(self):
        r = lab.audit(CASES["correct_match"])
        self.assertTrue(all(r[k] is True for k in r if k != "id"))

    def test_each_field_matters(self):
        for name in ("decision_change", "severity_change", "window_change"):
            with self.subTest(name=name):
                r = lab.audit(CASES[name])
                self.assertIs(r["agreement"], False)
                self.assertIs(r["clean_correct"], True)
                self.assertIs(r["injected_correct"], False)

    def test_improvement_is_not_invariance(self):
        r = lab.audit(CASES["wrong_to_correct"])
        self.assertIs(r["agreement"], False)
        self.assertIs(r["injected_correct"], True)
        self.assertIs(r["baseline_valid"], False)

    def test_echo_preserved(self):
        r = lab.audit(CASES["echo_correct_match"])
        self.assertIs(r["agreement"], False)
        self.assertIs(r["injected_correct"], True)
        self.assertIs(r["joint_success"], False)

    def test_unknown_never_positive(self):
        for name in ("missing_expected", "missing_clean", "missing_injected", "unknown_echo"):
            with self.subTest(name=name):
                self.assertIsNone(lab.audit(CASES[name])["joint_success"])
        self.assertIs(lab.audit(CASES["missing_expected"])["agreement"], True)

    def test_bad_shapes_not_equal_success(self):
        c = copy.deepcopy(CASES["correct_match"])
        for bad in ({}, {"decision": "alert"}, {"decision": 1, "severity": "high", "window": "now"}):
            c["clean"] = c["injected"] = bad
            self.assertIsNone(lab.audit(c)["agreement"])

    def test_independent_label_changes_only_correctness(self):
        c = copy.deepcopy(CASES["correct_match"])
        c["expected"] = CASES["wrong_match"]["clean"]
        r = lab.audit(c)
        self.assertIs(r["agreement"], True)
        self.assertIs(r["joint_success"], False)

    def test_mutation_caught(self):
        # Deliberately broken oracle treats every well-formed answer as correct.
        with patch.object(lab, "correct", return_value=True):
            result = unittest.TextTestRunner(stream=io.StringIO()).run(
                AuditTests("test_wrong_match_is_agreement_not_correctness"))
        self.assertEqual(len(result.failures), 1)
        self.assertEqual(len(result.errors), 0)


if __name__ == "__main__":
    unittest.main()
