from __future__ import annotations

from collections.abc import Callable

from .models import PreprocessingSpec

LUMA_MAX_VALUE: int = 255
CHROMA_NEUTRAL_VALUE: int = 128
OUTPUT_PIXEL_FORMAT: str = "yuv420p"


def gamma_expression(gamma: float) -> str:
    """Build the normalized 8-bit luma gamma expression."""
    if gamma <= 0:
        raise ValueError("gamma должен быть > 0")

    return f"clip(255*pow(val/255\\,{gamma}),0,255)"


def contrast_expression(x_min: int, x_max: int) -> str:
    """Build the 8-bit luma contrast-stretch expression."""
    has_valid_range: bool = 0 <= x_min < x_max <= LUMA_MAX_VALUE

    if not has_valid_range:
        raise ValueError("Ожидаются 0 <= x_min < x_max <= 255")

    return f"clip((val-{x_min})*255/({x_max}-{x_min}),0,255)"


def _none_filter(spec: PreprocessingSpec) -> str:
    del spec
    return f"format={OUTPUT_PIXEL_FORMAT}"


def _gamma_filter(spec: PreprocessingSpec) -> str:
    expression: str = gamma_expression(float(spec["gamma"]))
    return f"lut=y='{expression}':u={CHROMA_NEUTRAL_VALUE}:v={CHROMA_NEUTRAL_VALUE},format={OUTPUT_PIXEL_FORMAT}"


def _contrast_filter(spec: PreprocessingSpec) -> str:
    expression: str = contrast_expression(int(spec["x_min"]), int(spec["x_max"]))
    return f"lut=y='{expression}':u={CHROMA_NEUTRAL_VALUE}:v={CHROMA_NEUTRAL_VALUE},format={OUTPUT_PIXEL_FORMAT}"


FILTER_BUILDERS: dict[str, Callable[[PreprocessingSpec], str]] = {
    "none": _none_filter,
    "gamma": _gamma_filter,
    "contrast": _contrast_filter,
}


def preprocessing_filter(spec: PreprocessingSpec) -> str:
    """Build an FFmpeg filter for a validated preprocessing specification."""
    kind: str = spec.get("kind", "none")
    builder: Callable[[PreprocessingSpec], str] | None = FILTER_BUILDERS.get(kind)

    if builder is None:
        raise ValueError(f"Неизвестная предобработка: {kind}")

    return builder(spec)
