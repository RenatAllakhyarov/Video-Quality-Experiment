from __future__ import annotations

import csv
from collections.abc import Mapping, Sequence
from pathlib import Path

from .models import RunResult

RESULT_FIELDS: tuple[str, ...] = (
    "run_id",
    "status",
    "video_id",
    "preprocessing_id",
    "encoder_id",
    "psnr",
    "ssim",
    "vmaf",
)


def _mapping_value(values: Mapping[str, object], section: str, field: str) -> object:
    nested: object | None = values.get(section)

    if not isinstance(nested, Mapping):
        return ""

    return nested.get(field, "")


def write_results_csv(path: Path, results: Sequence[RunResult]) -> None:
    """Write the stable experiment summary schema to a CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer: csv.DictWriter[str] = csv.DictWriter(handle, fieldnames=RESULT_FIELDS)
        writer.writeheader()

        for item in results:
            row: dict[str, object] = {
                "run_id": item.run_id,
                "status": item.status,
                "video_id": _mapping_value(item.values, "video", "id"),
                "preprocessing_id": _mapping_value(item.values, "preprocessing", "id"),
                "encoder_id": _mapping_value(item.values, "encoder", "id"),
                "psnr": _mapping_value(item.values, "metrics", "psnr"),
                "ssim": _mapping_value(item.values, "metrics", "ssim"),
                "vmaf": _mapping_value(item.values, "metrics", "vmaf"),
            }
            writer.writerow(row)