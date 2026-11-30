from collections.abc import Mapping, Sequence
import json
import re
import sys
from typing import TextIO

INTEGER_PATTERN: re.Pattern[str] = re.compile(r"^[+-]?[0-9]+$", re.ASCII)


def parse_integers(raw_args: Sequence[str]) -> list[int]:
    """Validate and parse CLI arguments as strict ASCII decimal integers."""
    if not raw_args:
        raise ValueError("错误：未传入任何整数参数，请至少输入 1 个整数。")

    for token in raw_args:
        if not isinstance(token, str) or INTEGER_PATTERN.fullmatch(token) is None:
            raise ValueError(f"错误：参数 {token!r} 不是合法的十进制整数。")

    return [int(token) for token in raw_args]


def summarize_integers(numbers: Sequence[int]) -> dict[str, int]:
    """Compute count, sum, min, and max for a non-empty integer sequence."""
    if not numbers:
        raise ValueError("错误：整数列表不能为空，请至少提供 1 个整数。")

    return {
        "count": len(numbers),
        "sum": sum(numbers),
        "min": min(numbers),
        "max": max(numbers),
    }


def format_summary_json(summary: Mapping[str, int]) -> str:
    """Serialize summary mapping to a single-line JSON object."""
    return json.dumps(dict(summary), ensure_ascii=False)


def _configure_utf8_stream(stream: TextIO) -> None:
    """Configure UTF-8 encoding on real standard streams without side effects on memory streams."""
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8", errors="replace")


def main(
    argv: Sequence[str] | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    """CLI entry point returning process exit code (0 on success, 2 on invalid input)."""
    args = sys.argv[1:] if argv is None else argv
    out_stream = sys.stdout if stdout is None else stdout
    err_stream = sys.stderr if stderr is None else stderr

    if out_stream is sys.stdout:
        _configure_utf8_stream(out_stream)
    if err_stream is sys.stderr:
        _configure_utf8_stream(err_stream)

    try:
        numbers = parse_integers(args)
        summary = summarize_integers(numbers)
        output = format_summary_json(summary)
    except ValueError as exc:
        err_stream.write(f"{exc}\n")
        return 2

    out_stream.write(f"{output}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
