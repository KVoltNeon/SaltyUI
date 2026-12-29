import unittest

from tools.showcase.studio import check_tests


class StudioTests(unittest.TestCase):
    def test_requires_every_declared_test_before_replay(self):
        summary = "ok listed=0 picked=3 executed=2 passed=3 failed=0 skipped=0 refused=0 cached=1"
        check_tests(summary, 3)
        for output, expected in ((summary, 4), (summary.replace("skipped=0", "skipped=1"), 3),
                                 (summary.replace("cached=1", "cached=0"), 3), ("", 3)):
            with self.subTest(output=output, expected=expected), self.assertRaises(ValueError):
                check_tests(output, expected)
