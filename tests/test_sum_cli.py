import ast
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

import sum_cli

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "sum_cli.py"
CHINESE_CHAR_PATTERN = re.compile(r"[\u4e00-\u9fff]")
EXPECTED_KEYS = {"count", "sum", "min", "max"}


class SumCliSubprocessTest(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def _assert_valid_summary(
        self,
        args: tuple[str, ...],
        expected: dict[str, int],
    ) -> None:
        result = self._run_cli(*args)
        self.assertEqual(result.returncode, 0, msg=f"stderr={result.stderr!r}")
        self.assertEqual(result.stderr, "")
        self.assertEqual(len(result.stdout.strip().splitlines()), 1)
        payload = json.loads(result.stdout)
        self.assertIsInstance(payload, dict)
        self.assertEqual(set(payload.keys()), EXPECTED_KEYS)
        for key, value in payload.items():
            self.assertIs(type(value), int, msg=f"field {key!r} is not exact int")
        self.assertEqual(payload, expected)

    def test_ac01_multiple_positive_integers(self) -> None:
        self._assert_valid_summary(
            ("10", "20", "30"),
            {"count": 3, "sum": 60, "min": 10, "max": 30},
        )

    def test_ac02_negative_zero_and_positive_integers(self) -> None:
        self._assert_valid_summary(
            ("-5", "0", "5"),
            {"count": 3, "sum": 0, "min": -5, "max": 5},
        )

    def test_ac03_boundary_values_single_duplicate_plus_and_large_int(self) -> None:
        cases = [
            (("-7",), {"count": 1, "sum": -7, "min": -7, "max": -7}),
            (("0",), {"count": 1, "sum": 0, "min": 0, "max": 0}),
            (("-0",), {"count": 1, "sum": 0, "min": 0, "max": 0}),
            (("5", "5", "5"), {"count": 3, "sum": 15, "min": 5, "max": 5}),
            (
                ("+10", "100000000000000000000"),
                {
                    "count": 2,
                    "sum": 100000000000000000010,
                    "min": 10,
                    "max": 100000000000000000000,
                },
            ),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self._assert_valid_summary(args, expected)

    def test_ac04_missing_arguments_returns_nonzero_and_chinese_stderr(self) -> None:
        result = self._run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.strip())
        self.assertRegex(result.stderr, CHINESE_CHAR_PATTERN)
        self.assertNotIn("Traceback", result.stderr)

    def test_ac05_invalid_arguments_return_nonzero_and_chinese_stderr(self) -> None:
        invalid_cases = [
            ("10", "abc"),
            ("10", "3.14"),
            ("10", "1_000"),
            ("10", ""),
            ("--unknown",),
            ("-a",),
            ("10", "1e3"),
            ("10", "0x10"),
            (" 10 ",),
            ("   ",),
            ("10\n",),
            ("１２３",),
        ]
        for args in invalid_cases:
            with self.subTest(args=args):
                result = self._run_cli(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.strip())
                self.assertRegex(result.stderr, CHINESE_CHAR_PATTERN)
                self.assertNotIn("Traceback", result.stderr)


class SumCliUnitTest(unittest.TestCase):
    def test_parse_and_summarize_functions(self) -> None:
        numbers = sum_cli.parse_integers(["10", "20", "30"])
        self.assertEqual(numbers, [10, 20, 30])
        summary = sum_cli.summarize_integers(numbers)
        self.assertEqual(summary, {"count": 3, "sum": 60, "min": 10, "max": 30})
        self.assertEqual(
            sum_cli.format_summary_json(summary),
            '{"count": 3, "sum": 60, "min": 10, "max": 30}',
        )

    def test_summarize_empty_sequence_raises_chinese_value_error(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            sum_cli.summarize_integers([])
        self.assertRegex(str(ctx.exception), CHINESE_CHAR_PATTERN)

    def test_main_with_memory_streams_success_and_error(self) -> None:
        stdout_ok = io.StringIO()
        stderr_ok = io.StringIO()
        code_ok = sum_cli.main(["10", "20", "30"], stdout=stdout_ok, stderr=stderr_ok)
        self.assertEqual(code_ok, 0)
        self.assertEqual(stderr_ok.getvalue(), "")
        self.assertEqual(
            json.loads(stdout_ok.getvalue()),
            {"count": 3, "sum": 60, "min": 10, "max": 30},
        )

        stdout_err = io.StringIO()
        stderr_err = io.StringIO()
        code_err = sum_cli.main(["10", "abc"], stdout=stdout_err, stderr=stderr_err)
        self.assertEqual(code_err, 2)
        self.assertEqual(stdout_err.getvalue(), "")
        self.assertRegex(stderr_err.getvalue(), CHINESE_CHAR_PATTERN)
        self.assertIn("abc", stderr_err.getvalue())
        self.assertNotIn("Traceback", stderr_err.getvalue())


class SumCliDependencyAuditTest(unittest.TestCase):
    def test_ac06_zero_third_party_imports(self) -> None:
        self.assertTrue(SCRIPT_PATH.is_file(), "sum_cli.py must exist at repo root")

        python_files = [SCRIPT_PATH, *sorted((REPO_ROOT / "tests").glob("*.py"))]
        local_modules = {p.stem for p in REPO_ROOT.glob("*.py")}
        third_party: set[str] = set()

        for file_path in python_files:
            tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top_module = alias.name.split(".")[0]
                        if (
                            top_module not in sys.stdlib_module_names
                            and top_module not in local_modules
                        ):
                            third_party.add(top_module)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    top_module = node.module.split(".")[0]
                    if (
                        top_module not in sys.stdlib_module_names
                        and top_module not in local_modules
                    ):
                        third_party.add(top_module)

        self.assertEqual(third_party, set(), msg=f"Disallowed imports: {sorted(third_party)}")


if __name__ == "__main__":
    unittest.main()
