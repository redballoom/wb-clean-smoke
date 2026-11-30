import sys
import unittest


class SmokeBaselineTest(unittest.TestCase):
    def test_python_runtime_available(self):
        self.assertGreaterEqual(sys.version_info.major, 3)


if __name__ == "__main__":
    unittest.main()
