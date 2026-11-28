import unittest

from gate import run_suite


class VerdictTests(unittest.TestCase):
    def test_empty_fails(self):
        self.assertFalse(run_suite(unittest.TestSuite())["passed"])

    def test_skip_fails(self):
        def skip():
            raise unittest.SkipTest("fixture")
        self.assertFalse(run_suite(unittest.FunctionTestCase(skip))["passed"])

    def test_assertion_fails(self):
        def wrong():
            raise AssertionError("intentional rejection")
        self.assertFalse(run_suite(unittest.FunctionTestCase(wrong))["passed"])

    def test_pass_requires_executed_assertions_suite(self):
        self.assertTrue(run_suite(unittest.FunctionTestCase(lambda: None))["passed"])
