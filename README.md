# Video Quality Experiment

A reproducible CLI pipeline for preprocessing source videos, encoding them with H.264, H.265, and AV1, and calculating PSNR, SSIM, and optional VMAF metrics.

## Supported source formats

Place source videos in video-tests/. Automatic discovery accepts only:

- .mp4
- .avi
- .webm
- .mov

Other source formats are ignored. The pipeline may use other containers internally for generated artifacts.

## Requirements

Use either Docker or a local Python installation.

Docker requires Docker Desktop with Linux containers and Docker Compose.

Local execution requires Python 3.11 or newer plus FFmpeg and ffprobe on PATH. FFmpeg must provide the encoders configured in config/experiment.json. VMAF additionally requires an FFmpeg build with libvmaf.

## Configuration

The active configuration is config/experiment.json. The preserved dataset/manifest.csv file is used when auto_discover is disabled.

Important settings:

- auto_discover scans dataset_dir when enabled.
- dataset_dir and output_dir are resolved relative to the configuration file.
- dataset_manifest is used when automatic discovery is disabled.
- resume skips runs whose result already has status success.
- metrics.vmaf enables VMAF.
- metrics.vmaf_subsample evaluates every Nth frame; use 1 for final measurements.
- preprocessing defines baseline, gamma, and contrast transformations.
- encoders defines FFmpeg encoder names and options.

Review encoder availability and replace every VERIFY_LICENSE value with the actual source license before producing final research results.

## Run with Docker

Open PowerShell in the repository root and verify Docker:

    docker --version
    docker compose version
    docker info

Build the image:

    docker compose build

Check FFmpeg, ffprobe, and the active configuration:

    docker compose run --rm video-quality python -m video_quality.cli check --config config/experiment.json

Run the experiment:

    docker compose run --rm video-quality

Stop a run with Ctrl+C. When resume is enabled, running the same command again skips completed combinations.

## Run locally

Create and activate a virtual environment:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --editable .

Check the environment:

    python -m video_quality.cli check --config config/experiment.json

Run the experiment:

    python -m video_quality.cli run --config config/experiment.json

## Results

The current configuration writes to results_all/. Each experiment produces:

- config.json: exact snapshot of the supplied configuration.
- results.csv: one summary row per video, preprocessing mode, and encoder.
- a result.json file for each run.
- an internal encoded.mkv result for each successful run.
- command and metric logs for diagnostics.

Inspect status counts in PowerShell:

    Import-Csv results_all\results.csv | Group-Object status

## VMAF

VMAF is optional. Enable it under metrics in config/experiment.json and use vmaf_subsample 1 for final measurements. Use a separate output_dir when comparing runs with different metric settings. If FFmpeg lacks libvmaf, PSNR and SSIM continue and VMAF is recorded as unavailable.

## Troubleshooting

If Docker is unavailable, start Docker Desktop and wait for docker info to succeed.

Encoding AV1 or 4K video can take a long time. Check active processes with:

    Get-Process ffmpeg,python -ErrorAction SilentlyContinue

Do not start a second experiment against the same output directory.

When a video fails, inspect its result.json and command logs. A failed combination is recorded without stopping the remaining batch.

To rebuild the image:

    docker compose down
    docker compose build --no-cache