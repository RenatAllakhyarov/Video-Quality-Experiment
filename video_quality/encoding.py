from __future__ import annotations

from pathlib import Path

from .commands import require_tool, run_command
from .models import EncoderSpec


def build_encode_command(
    ffmpeg_path: str,
    source: Path,
    output: Path,
    encoder: EncoderSpec,
    filter_text: str,
) -> list[str]:
    """Build a deterministic FFmpeg encoding command."""
    command: list[str] = [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source),
    ]

    if filter_text:
        command.extend(["-vf", filter_text])

    command.extend(["-c:v", encoder["name"]])

    for key, value in encoder.get("options", {}).items():
        command.extend([f"-{key}", str(value)])

    command.extend(["-an", str(output)])

    return command


def encode(
    source: Path,
    output: Path,
    encoder: EncoderSpec,
    filter_text: str,
    log_path: Path,
) -> None:
    """Encode one source video using the supplied encoder specification."""
    output.parent.mkdir(parents=True, exist_ok=True)
    command: list[str] = build_encode_command(
        require_tool("ffmpeg"),
        source,
        output,
        encoder,
        filter_text,
    )
    run_command(command, log_path)
