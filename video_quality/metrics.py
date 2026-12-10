from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .commands import require_tool, run_command
from .errors import ExperimentError

PSNR_PATTERN: str = r"average:([0-9.]+)"
SSIM_PATTERN: str = r"All:([0-9.]+)"
VMAF_PATTERN: str = r"VMAF score:\s*([0-9.]+)"


def parse_metric_value(text: str, pattern: str) -> float | None:
    """Return the final floating-point value matched in command output."""
    matches: list[str] = re.findall(pattern, text)

    if not matches:
        return None

    return float(matches[-1])


def build_metric_command(distorted: Path, reference: Path, filter_name: str) -> list[str]:
    """Build an FFmpeg command comparing a distorted video with its reference."""
    graph: str = (
        "[0:v]settb=AVTB,setpts=PTS-STARTPTS[dist];"
        "[1:v]settb=AVTB,setpts=PTS-STARTPTS[ref];"
        f"[dist][ref]{filter_name}"
    )
    return [
        require_tool("ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "info",
        "-i",
        str(distorted),
        "-i",
        str(reference),
        "-lavfi",
        graph,
        "-f",
        "null",
        "-",
    ]


def _calculate_metric(
    distorted: Path,
    reference: Path,
    output_dir: Path,
    metric_name: str,
    pattern: str,
) -> float | None:
    command: list[str] = build_metric_command(distorted, reference, metric_name)
    result: subprocess.CompletedProcess[str] = run_command(command, output_dir / f"{metric_name}_command.log")
    output_text: str = result.stderr + result.stdout

    return parse_metric_value(output_text, pattern)


def _calculate_vmaf(
    distorted: Path,
    reference: Path,
    output_dir: Path,
    vmaf_subsample: int,
) -> float | None:
    graph: str = (
        "[0:v]settb=AVTB,setpts=PTS-STARTPTS[dist];"
        "[1:v]settb=AVTB,setpts=PTS-STARTPTS[ref];"
        "[dist][ref]libvmaf"
    )

    if vmaf_subsample > 1:
        graph += f":n_subsample={vmaf_subsample}"

    command: list[str] = [
        require_tool("ffmpeg"),
        "-hide_banner",
        "-loglevel",
        "info",
        "-i",
        str(distorted),
        "-i",
        str(reference),
        "-lavfi",
        graph,
        "-f",
        "null",
        "-",
    ]
    result: subprocess.CompletedProcess[str] = run_command(command, output_dir / "vmaf_command.log")

    return parse_metric_value(result.stderr + result.stdout, VMAF_PATTERN)


def calculate_metrics(
    distorted: Path,
    reference: Path,
    output_dir: Path,
    vmaf_enabled: bool = True,
    vmaf_subsample: int = 1,
) -> dict[str, float | None]:
    """Calculate PSNR, SSIM, and optionally VMAF for one encoded video."""
    output_dir.mkdir(parents=True, exist_ok=True)
    values: dict[str, float | None] = {
        "psnr": _calculate_metric(distorted, reference, output_dir, "psnr", PSNR_PATTERN),
        "ssim": _calculate_metric(distorted, reference, output_dir, "ssim", SSIM_PATTERN),
        "vmaf": None,
    }
    should_calculate_vmaf: bool = vmaf_enabled and shutil.which("ffmpeg") is not None

    if not should_calculate_vmaf:
        return values

    try:
        values["vmaf"] = _calculate_vmaf(distorted, reference, output_dir, vmaf_subsample)
    except (ExperimentError, OSError):
        values["vmaf"] = None

    return values


def parse_last_float(text: str, key: str) -> float | None:
    """Parse the final value for a legacy metric key."""
    pattern: str = rf"{re.escape(key)}:([0-9.+-]+)"
    return parse_metric_value(text, pattern)