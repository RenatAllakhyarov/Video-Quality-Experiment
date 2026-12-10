"""Compatibility facade for the video-quality experiment public API."""

from __future__ import annotations

from .commands import ffprobe, filter_path, require_tool, run_command
from .config import load_json
from .dataset import discover_videos, load_manifest
from .encoding import encode
from .errors import ExperimentError
from .metrics import calculate_metrics, parse_last_float, parse_metric_value
from .models import RunResult
from .pipeline import run_experiment
from .preprocessing import contrast_expression, gamma_expression, preprocessing_filter

__all__: tuple[str, ...] = (
    "ExperimentError",
    "RunResult",
    "calculate_metrics",
    "contrast_expression",
    "discover_videos",
    "encode",
    "ffprobe",
    "filter_path",
    "gamma_expression",
    "load_json",
    "load_manifest",
    "parse_last_float",
    "parse_metric_value",
    "preprocessing_filter",
    "require_tool",
    "run_command",
    "run_experiment",
)