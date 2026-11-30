# wb-clean-smoke Brief

- App ID: `wb-clean-smoke`
- Runtime: Python 3 (standard library only, zero third-party dependencies)
- Entry Point: `sum_cli.py` (strict decimal integer summary CLI returning JSON `{"count", "sum", "min", "max"}`)
- Test Command: `python -m unittest discover -s tests -v`
- Current Status: RPF-39 `build` stage implemented (`sum_cli.py`, `tests/test_sum_cli.py`), verified via local `.venv` unittest suite and deterministic verification gate.
