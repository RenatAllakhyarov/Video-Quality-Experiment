from __future__ import annotations

from dataclasses import dataclass
from typing import NotRequired, TypedDict


class VideoRecord(TypedDict):
    id: str
    path: str
    license: str
    content_type: str


class PreprocessingSpec(TypedDict):
    id: str
    kind: str
    gamma: NotRequired[float]
    x_min: NotRequired[int]
    x_max: NotRequired[int]


class EncoderSpec(TypedDict):
    id: str
    name: str
    options: dict[str, str | int | float]


class MetricsConfig(TypedDict):
    vmaf: bool
    vmaf_subsample: int


class ExperimentConfig(TypedDict):
    dataset_manifest: NotRequired[str]
    dataset_dir: NotRequired[str]
    auto_discover: bool
    default_license: str
    output_dir: str
    resume: bool
    metrics: MetricsConfig
    preprocessing: list[PreprocessingSpec]
    encoders: list[EncoderSpec]


@dataclass(frozen=True, slots=True)
class RunResult:
    run_id: str
    status: str
    values: dict[str, object]
