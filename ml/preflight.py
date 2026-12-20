"""Offline planning only. No training, network, weight loading or promotion."""
import argparse
import json
from pathlib import Path

from app.evaluation import PIN


def plan(config, report):
    limits = dict(seed=2**31, epochs=100, max_windows=100000, batch_size=128,
                  timeout_seconds=3600, cpu_threads=8)
    if config.keys() != limits.keys() or any(
        type(config[k]) is not int or not 1 <= config[k] <= v for k, v in limits.items()
    ):
        raise ValueError("invalid job budget")
    manifest = report["manifest"]
    split = manifest["split"]
    if (manifest["sha256"] != PIN or not split["train"] or not split["held"]
            or set(split["train"]).intersection(split["held"])):
        raise ValueError("unrecognized dataset or leakage")
    return dict(config=config, revision=report["revision"], dataset=manifest,
                comparison=report["metrics"], status="blocked_pending_authorization",
                checkpoint=dict(path="candidate.pt", sha256=None, runtime=None),
                evaluation_path="candidate-metrics.json", pretrained=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("config", "report", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    metadata = plan(json.loads(args.config.read_text()), json.loads(args.report.read_text()))
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "plan.json").write_text(json.dumps(metadata, sort_keys=True, indent=2))
