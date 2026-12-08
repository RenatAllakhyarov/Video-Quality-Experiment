from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from .errors import ExperimentError

COMMAND_LOG_TEMPLATE: str = (
    "COMMAND: {command}\n"
    "DURATION_SECONDS: {duration_seconds:.3f}\n"
    "RETURN_CODE: {return_code}\n\n"
    "STDOUT:\n{stdout}\nSTDERR:\n{stderr}\n"
)
WINDOWS_MAX_PATH_LENGTH: int = 32_768


def require_tool(name: str) -> str:
    """Return an executable path or raise when the required tool is absent."""
    path: str | None = shutil.which(name)

    if not path:
        raise ExperimentError(f"Не найден внешний инструмент: {name}")

    return path


def run_command(command: list[str], log_path: Path) -> subprocess.CompletedProcess[str]:
    """Run an external command, persist its diagnostic log, and check its result."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started_at: float = time.monotonic()
    result: subprocess.CompletedProcess[str] = subprocess.run(
        command,
        text=True,
        capture_output=True,
        check=False,
    )
    duration_seconds: float = time.monotonic() - started_at
    log_text: str = COMMAND_LOG_TEMPLATE.format(
        command=subprocess.list2cmdline(command),
        duration_seconds=duration_seconds,
        return_code=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
    )
    log_path.write_text(log_text, encoding="utf-8")

    if result.returncode != 0:
        raise ExperimentError(f"Команда завершилась с кодом {result.returncode}: {log_path}")

    return result


def ffprobe(path: Path, log_path: Path) -> dict[str, Any]:
    """Read stream and container metadata with ffprobe."""
    command: list[str] = [
        require_tool("ffprobe"),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        str(path),
    ]
    result: subprocess.CompletedProcess[str] = run_command(command, log_path)

    return json.loads(result.stdout)


def filter_path(path: Path) -> str:
    """Return a path escaped for FFmpeg filter syntax."""
    resolved: Path = path.resolve()

    if os.name == "nt":
        buffer = ctypes.create_unicode_buffer(WINDOWS_MAX_PATH_LENGTH)
        parent: str = str(resolved.parent)
        length: int = ctypes.windll.kernel32.GetShortPathNameW(parent, buffer, len(buffer))

        if length:
            resolved = Path(buffer.value) / resolved.name

    return resolved.as_posix().replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
