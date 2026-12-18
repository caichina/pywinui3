from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.winui
@pytest.mark.skipif(
    os.environ.get("PYWINUI3_RUN_WINUI_TESTS") != "1",
    reason="Set PYWINUI3_RUN_WINUI_TESTS=1 to launch a real WinUI 3 window.",
)
def test_real_winui_window_starts_switches_theme_and_closes() -> None:
    helper = Path(__file__).with_name("_winui_smoke_app.py")
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        [sys.executable, "-u", str(helper)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        env=environment,
        check=False,
    )
    output = completed.stdout + "\n" + completed.stderr
    assert completed.returncode == 0, output
    assert "READY light mica" in completed.stdout, output
    assert "thread_awareness=2" in completed.stdout, output
    assert "CAPTION_THEME_OK" in completed.stdout, output
    assert "ASSERTIONS_OK" in completed.stdout, output
    assert "SMOKE_OK" in completed.stdout, output
    assert "EXIT_CODE 0" in completed.stdout, output
    assert "APP_ERROR" not in output, output
