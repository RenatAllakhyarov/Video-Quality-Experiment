from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .commands import require_tool
from .config import load_config
from .errors import ExperimentError
from .pipeline import run_experiment


def _build_parser() -> argparse.ArgumentParser:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(prog="video-quality")
    subparsers = parser.add_subparsers(dest="command", required=True)
    check_parser: argparse.ArgumentParser = subparsers.add_parser(
        "check",
        help="проверить внешние инструменты и конфигурацию",
    )
    check_parser.add_argument("--config", type=Path, default=Path("config/experiment.json"))
    run_parser: argparse.ArgumentParser = subparsers.add_parser("run", help="запустить эксперимент")
    run_parser.add_argument("--config", type=Path, default=Path("config/experiment.json"))

    return parser


def _check_environment(config_path: Path) -> dict[str, object]:
    config = load_config(config_path)

    return {
        "ffmpeg": require_tool("ffmpeg"),
        "ffprobe": require_tool("ffprobe"),
        "config": str(config_path),
        "encoders": config["encoders"],
    }


def main() -> int:
    parser: argparse.ArgumentParser = _build_parser()
    args: argparse.Namespace = parser.parse_args()

    try:
        if args.command == "check":
            payload: dict[str, object] = _check_environment(args.config)
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0

        results = run_experiment(args.config)
        summary: dict[str, int] = {
            "total": len(results),
            "success": sum(result.status == "success" for result in results),
            "skipped": sum(result.status == "skipped" for result in results),
            "error": sum(result.status == "error" for result in results),
        }
        print(json.dumps(summary, ensure_ascii=False))

        return 0
    except (ExperimentError, OSError, KeyError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())