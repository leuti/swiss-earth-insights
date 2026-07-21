from __future__ import annotations

import argparse
import json
from dataclasses import replace

from dotenv import load_dotenv

from .config import default_settings
from .experiment import run_experiment_1
from .experiment_1_5 import run_experiment_1_5


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="swiss-earth-insights")
    subcommands = result.add_subparsers(dest="command", required=True)
    experiment = subcommands.add_parser("experiment-1")
    experiment.add_argument("--start")
    experiment.add_argument("--end")
    experiment.add_argument("--max-cloud-cover", type=float)
    experiment.add_argument("--limit", type=int)
    subcommands.add_parser("experiment-1-5")
    return result


def main() -> None:
    settings = default_settings()
    load_dotenv(settings.root / ".env")
    args = parser().parse_args()
    overrides = {
        key: value
        for key, value in vars(args).items()
        if key != "command" and value is not None
    }
    settings = replace(settings, **overrides)
    if args.command == "experiment-1":
        print(json.dumps(run_experiment_1(settings), indent=2))
    elif args.command == "experiment-1-5":
        print(json.dumps(run_experiment_1_5(settings), indent=2))


if __name__ == "__main__":
    main()
