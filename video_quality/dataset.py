from __future__ import annotations

import csv
from pathlib import Path

from .errors import ExperimentError
from .models import VideoRecord

DEFAULT_LICENSE: str = "VERIFY_LICENSE"
REQUIRED_MANIFEST_COLUMNS: frozenset[str] = frozenset({"id", "path", "license", "content_type"})
SUPPORTED_VIDEO_EXTENSIONS: frozenset[str] = frozenset({".mp4", ".avi", ".webm", ".mov"})


def _validate_manifest_row(row: dict[str, str | None]) -> VideoRecord:
    video_id: str = (row.get("id") or "").strip()
    video_path: str = (row.get("path") or "").strip()
    license_name: str = (row.get("license") or "").strip()
    content_type: str = (row.get("content_type") or "").strip()

    if not video_id:
        raise ExperimentError("Manifest содержит строку без id")

    if not Path(video_path).is_file():
        raise ExperimentError(f"Видео не найдено: {video_path}")

    if not license_name:
        raise ExperimentError(f"Не указана лицензия для {video_id}")

    return {
        "id": video_id,
        "path": video_path,
        "license": license_name,
        "content_type": content_type,
    }


def load_manifest(path: Path) -> list[VideoRecord]:
    """Load and validate video metadata from a CSV manifest."""
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader: csv.DictReader[str] = csv.DictReader(handle)
            columns: set[str] = set(reader.fieldnames or [])

            if not REQUIRED_MANIFEST_COLUMNS.issubset(columns):
                required: str = ", ".join(sorted(REQUIRED_MANIFEST_COLUMNS))
                raise ExperimentError(f"Manifest должен содержать столбцы: {required}")

            rows: list[VideoRecord] = [_validate_manifest_row(row) for row in reader]
    except OSError as error:
        raise ExperimentError(f"Не удалось прочитать manifest: {path}") from error

    if not rows:
        raise ExperimentError("Manifest не содержит видео")

    return rows


def discover_videos(directory: Path, default_license: str = DEFAULT_LICENSE) -> list[VideoRecord]:
    """Discover supported video files recursively in deterministic order."""
    rows: list[VideoRecord] = []

    for path in sorted(directory.glob("**/*")):
        is_supported_video: bool = path.is_file() and path.suffix.lower() in SUPPORTED_VIDEO_EXTENSIONS

        if not is_supported_video:
            continue

        rows.append(
            {
                "id": path.stem,
                "path": str(path),
                "license": default_license,
                "content_type": "unknown",
            }
        )

    if not rows:
        raise ExperimentError(f"В папке не найдено поддерживаемых видео: {directory}")

    return rows
