from __future__ import annotations

import json
import time
from pathlib import Path

from .config import load_config, load_json
from .dataset import discover_videos, load_manifest
from .encoding import encode
from .metrics import calculate_metrics
from .models import EncoderSpec, ExperimentConfig, PreprocessingSpec, RunResult, VideoRecord
from .preprocessing import preprocessing_filter
from .reporting import write_results_csv

ENCODED_FILE_NAME: str = "encoded.mkv"
RESULT_FILE_NAME: str = "result.json"


def _load_videos(config: ExperimentConfig, root: Path) -> list[VideoRecord]:
    if config["auto_discover"]:
        dataset_directory: Path = (root / config["dataset_dir"]).resolve()
        return discover_videos(dataset_directory, config["default_license"])

    manifest_path: Path = (root / config["dataset_manifest"]).resolve()
    return load_manifest(manifest_path)


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _successful_previous_result(
    result_file: Path,
    should_resume: bool,
) -> dict[str, object] | None:
    if not should_resume or not result_file.exists():
        return None

    try:
        payload: object = json.loads(result_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    if not isinstance(payload, dict) or payload.get("status") != "success":
        return None

    return payload


def _run_once(
    video: VideoRecord,
    preprocessing: PreprocessingSpec,
    encoder: EncoderSpec,
    run_dir: Path,
    metrics_config: dict[str, object],
) -> RunResult:
    run_id: str = f"{video['id']}__{preprocessing['id']}__{encoder['id']}"
    result_file: Path = run_dir / RESULT_FILE_NAME
    run_dir.mkdir(parents=True, exist_ok=True)

    try:
        encoded_path: Path = run_dir / ENCODED_FILE_NAME
        encode(
            Path(video["path"]).resolve(),
            encoded_path,
            encoder,
            preprocessing_filter(preprocessing),
            run_dir / "encode.log",
        )
        metrics: dict[str, float | None] = calculate_metrics(
            encoded_path,
            Path(video["path"]).resolve(),
            run_dir / "metrics",
            vmaf_enabled=bool(metrics_config["vmaf"]),
            vmaf_subsample=int(metrics_config["vmaf_subsample"]),
        )
        payload: dict[str, object] = {
            "run_id": run_id,
            "status": "success",
            "video": video,
            "preprocessing": preprocessing,
            "encoder": encoder,
            "metrics": metrics,
        }
        _write_json(result_file, payload)

        return RunResult(run_id, "success", payload)
    except Exception as error:  # Batch isolation boundary: one failed run must not stop the experiment.
        payload = {
            "run_id": run_id,
            "status": "error",
            "error": str(error),
            "video": video,
            "preprocessing": preprocessing,
            "encoder": encoder,
        }
        _write_json(result_file, payload)

        return RunResult(run_id, "error", payload)


def run_experiment(config_path: Path) -> list[RunResult]:
    """Execute every configured video/preprocessing/encoder combination."""
    raw_config: dict[str, object] = load_json(config_path)
    config: ExperimentConfig = load_config(config_path)
    root: Path = config_path.parent
    videos: list[VideoRecord] = _load_videos(config, root)
    output_root: Path = (root / config["output_dir"]).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    _write_json(output_root / "config.json", raw_config)

    results: list[RunResult] = []
    total_runs: int = len(videos) * len(config["preprocessing"]) * len(config["encoders"])
    completed_runs: int = 0
    started_at: float = time.monotonic()
    print(
        f"Эксперимент: {len(videos)} видео × {len(config['preprocessing'])} "
        f"предобработки × {len(config['encoders'])} кодека = {total_runs} запусков",
        flush=True,
    )

    for video in videos:
        for preprocessing in config["preprocessing"]:
            for encoder in config["encoders"]:
                run_id: str = f"{video['id']}__{preprocessing['id']}__{encoder['id']}"
                run_dir: Path = output_root / run_id
                previous: dict[str, object] | None = _successful_previous_result(
                    run_dir / RESULT_FILE_NAME,
                    config["resume"],
                )

                if previous is not None:
                    completed_runs += 1
                    print(f"[{completed_runs}/{total_runs}] SKIP {run_id} (уже готово)", flush=True)
                    results.append(RunResult(run_id, "skipped", previous))
                    continue

                print(f"[{completed_runs + 1}/{total_runs}] START {run_id}", flush=True)
                result: RunResult = _run_once(
                    video,
                    preprocessing,
                    encoder,
                    run_dir,
                    dict(config["metrics"]),
                )
                results.append(result)
                completed_runs += 1

                if result.status == "success":
                    elapsed_seconds: float = time.monotonic() - started_at
                    print(f"[{completed_runs}/{total_runs}] OK {run_id} ({elapsed_seconds:.1f} s)", flush=True)
                else:
                    print(
                        f"[{completed_runs}/{total_runs}] ERROR {run_id}: {result.values.get('error', '')}",
                        flush=True,
                    )

    write_results_csv(output_root / "results.csv", results)

    return results