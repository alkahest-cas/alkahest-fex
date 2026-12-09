"""Shared helpers for the D6 scripts: timing, JSON output, run environment."""

from __future__ import annotations

import json
import os
import platform
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
RESULTS.mkdir(exist_ok=True)


def save(name: str, obj) -> Path:
    path = RESULTS / name
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=str)
    print(f"wrote {path}", flush=True)
    return path


@contextmanager
def timed(row: dict, key: str = "seconds"):
    t0 = time.perf_counter()
    try:
        yield
    finally:
        row[key] = round(time.perf_counter() - t0, 3)


def env() -> dict:
    import alkahest as ak

    out = {
        "alkahest_version": getattr(ak, "__version__", None),
        "alkahest_file": ak.__file__,
        "python": platform.python_version(),
        "host_cpus": os.cpu_count(),
        "RAYON_NUM_THREADS": os.environ.get("RAYON_NUM_THREADS"),
        "loadavg": os.getloadavg(),
        "time": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
    }
    try:
        out["cpu"] = (
            subprocess.run(["sh", "-c", "grep -m1 'model name' /proc/cpuinfo"], capture_output=True, text=True)
            .stdout.split(":")[-1]
            .strip()
        )
    except Exception:
        pass
    return out


def log(*a):
    print(*a, flush=True)
