#!/usr/bin/env python3
"""Collect bounded, opt-in GPU node metadata without exposing device identifiers."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from datetime import datetime, timezone
import json
import math
import platform
import subprocess
import sys


def probe_gpu_node(
    *,
    enabled: bool = False,
    timeout_seconds: float = 5.0,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    hostname: Callable[[], str] = platform.node,
    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
) -> dict[str, object]:
    """Return safe GPU metadata; never execute nvidia-smi unless explicitly enabled."""
    if not enabled:
        return {"reason": "probe_is_opt_in", "status": "skipped"}
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or not 0 < timeout_seconds <= 30
    ):
        raise ValueError("timeout_seconds must be finite, greater than zero, and at most 30")

    command = [
        "nvidia-smi",
        "--query-gpu=driver_version,name",
        "--format=csv,noheader,nounits",
    ]
    try:
        result = runner(
            command,
            capture_output=True,
            check=False,
            text=True,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        return {"error_type": "TimeoutExpired", "status": "unavailable"}
    except OSError as error:
        return {"error_type": type(error).__name__, "status": "unavailable"}

    if result.returncode != 0:
        return {
            "error_type": "CommandFailed",
            "exit_code": result.returncode,
            "status": "unavailable",
        }

    devices: list[dict[str, str]] = []
    for line in result.stdout.splitlines():
        fields = [field.strip() for field in line.split(",", maxsplit=1)]
        if len(fields) != 2 or not all(fields):
            return {"error_type": "MalformedOutput", "status": "invalid"}
        devices.append({"driver_version": fields[0], "model": fields[1]})
    if not devices:
        return {"error_type": "NoGpuDevices", "status": "invalid"}

    observed_at = clock()
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError("clock must return a timezone-aware datetime")
    return {
        "driver_versions": sorted({device["driver_version"] for device in devices}),
        "gpu_count": len(devices),
        "gpu_models": [device["model"] for device in devices],
        "node": hostname(),
        "observed_at": observed_at.isoformat().replace("+00:00", "Z"),
        "status": "healthy",
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect bounded GPU node metadata; probing is opt-in."
    )
    parser.add_argument("--enabled", action="store_true", help="execute nvidia-smi")
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = probe_gpu_node(enabled=args.enabled, timeout_seconds=args.timeout_seconds)
    except ValueError as error:
        print(json.dumps({"error": str(error), "status": "error"}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] in {"healthy", "skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
