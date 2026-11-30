# Verification

- Phase 1 archive: checked all five files against the live snapshot before replacing it.
- Environment: Python 3.12.10 x64, `sqlite3` and `venv` imports available.
- PySide6 Essentials and Shiboken6 6.10.2 are installed in `D:\AgentDevRoot\Luma\.venv`. `pip check` passed.
- Python 3.12 with bytecode disabled: imported `luma_desktop`, parsed `pyproject.toml`, matched the product identifiers and confirmed `LICENSE` is present.
- Strict UTF-8 decoding and BOM scan passed for the package and policy files.
- Automated: `python -B -m unittest discover -v` passed all eight tests with the project virtual environment and the source directory on `PYTHONPATH`. Named-pipe integration used approved execution and Qt offscreen mode.
- Windows desktop smoke: saw preference persist, closing and minimizing hide the window, repeat launch restore the original window, and Exit end the process. Reopening an initially hidden window was verified by the offscreen integration test.
- At user request, live desktop automation stopped. Confirmed the remaining isolated test process exited.
