from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from .errors import ExperimentError
from .models import EncoderSpec, ExperimentConfig, MetricsConfig, PreprocessingSpec

DEFAULT_LICENSE: str = "VERIFY_LICENSE"
DEFAULT_VMAF_SUBSAMPLE: int = 1
REQUIRED_CONFIG_FIELDS: tuple[str, ...] = ("output_dir", "preprocessing", "encoders")


def load_json(path: Path) -> dict[str, object]:
    """Load a generic JSON object without applying experiment validation."""
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExperimentError(f"Не удалось прочитать JSON: {path}") from error

    if not isinstance(raw, dict):
        raise ExperimentError(f"Корень JSON должен быть объектом: {path}")

    return raw


def _require_non_empty_string(payload: dict[str, object], field: str) -> str:
    value: object | None = payload.get(field)

    if not isinstance(value, str) or not value.strip():
        raise ExperimentError(f"Поле конфигурации '{field}' должно быть непустой строкой")

    return value


def _require_list(payload: dict[str, object], field: str) -> list[object]:
    value: object | None = payload.get(field)

    if not isinstance(value, list) or not value:
        raise ExperimentError(f"Поле конфигурации '{field}' должно быть непустым списком")

    return value


def _validate_preprocessing(items: list[object]) -> list[PreprocessingSpec]:
    validated: list[PreprocessingSpec] = []

    for item in items:
        if not isinstance(item, dict):
            raise ExperimentError("Каждая предобработка должна быть объектом")

        _require_non_empty_string(item, "id")
        _require_non_empty_string(item, "kind")
        validated.append(cast(PreprocessingSpec, item))

    return validated


def _validate_encoders(items: list[object]) -> list[EncoderSpec]:
    validated: list[EncoderSpec] = []

    for item in items:
        if not isinstance(item, dict):
            raise ExperimentError("Каждый энкодер должен быть объектом")

        _require_non_empty_string(item, "id")
        _require_non_empty_string(item, "name")
        options: object = item.get("options", {})

        if not isinstance(options, dict):
            raise ExperimentError("Параметры энкодера 'options' должны быть объектом")

        item["options"] = options
        validated.append(cast(EncoderSpec, item))

    return validated


def _validate_vmaf_subsample(metrics: dict[str, object]) -> int:
    value: object = metrics.get("vmaf_subsample", DEFAULT_VMAF_SUBSAMPLE)
    is_positive_integer: bool = isinstance(value, int) and not isinstance(value, bool) and value > 0

    if not is_positive_integer:
        raise ExperimentError("Поле конфигурации 'vmaf_subsample' должно быть положительным целым числом")

    return value


def load_config(path: Path) -> ExperimentConfig:
    """Load and validate an experiment configuration from JSON."""
    payload: dict[str, object] = load_json(path)

    for field in REQUIRED_CONFIG_FIELDS:
        if field not in payload:
            raise ExperimentError(f"Отсутствует обязательное поле конфигурации: {field}")

    auto_discover: bool = payload.get("auto_discover", False) is True
    dataset_field: str = "dataset_dir" if auto_discover else "dataset_manifest"
    dataset_value: str = _require_non_empty_string(payload, dataset_field)
    metrics_raw: object = payload.get("metrics", {})

    if not isinstance(metrics_raw, dict):
        raise ExperimentError("Поле конфигурации 'metrics' должно быть объектом")

    metrics: MetricsConfig = {
        "vmaf": metrics_raw.get("vmaf", True) is True,
        "vmaf_subsample": _validate_vmaf_subsample(metrics_raw),
    }
    config: ExperimentConfig = {
        "auto_discover": auto_discover,
        "default_license": str(payload.get("default_license", DEFAULT_LICENSE)),
        "output_dir": _require_non_empty_string(payload, "output_dir"),
        "resume": payload.get("resume", True) is True,
        "metrics": metrics,
        "preprocessing": _validate_preprocessing(_require_list(payload, "preprocessing")),
        "encoders": _validate_encoders(_require_list(payload, "encoders")),
    }
    config[dataset_field] = dataset_value

    return config