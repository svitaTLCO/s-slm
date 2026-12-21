#!/usr/bin/env python3
"""Capture exact peak RAM per model into results/ram.json.

Method (pinned in the plan): exact peak, no sampling.
  - host processes:  VmHWM from /proc/<pid>/status  (high-water mark, exact)
  - containers:      cgroup v2 memory.peak at /sys/fs/cgroup/docker/<cid>
                     (high-water mark since container start, exact)

Writes results/ram.json as {"<tag>": {"peak_mb": <int|null>, "source": str,
"note": str}}. Merges with any existing file (previous captures preserved).

Usage:
  python capture_ram.py --container jb-rizzo --tag rizzo
  python capture_ram.py --container jb-laya-serve --tag laya-zero --note "..."
  python capture_ram.py --host-pid 29359 --tag jevk5 --note "host llama-server (model host)"
  python capture_ram.py --tag jevos --null --note "host binary, stopped; peak not captured"
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
RAM = RESULTS / "ram.json"


def container_peak_mb(container: str) -> int | None:
    cid = subprocess.run(
        ["docker", "inspect", "-f", "{{.Id}}", container],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    peak_file = Path("/sys/fs/cgroup/docker") / cid / "memory.peak"
    if peak_file.is_file():
        return int(peak_file.read_text().strip()) // (1024 * 1024)
    return None


def host_hwm_mb(pid: int) -> int | None:
    try:
        status = (Path("/proc") / str(pid) / "status").read_text()
    except OSError:
        return None
    for line in status.splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) // 1024
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--container", help="docker container name (cgroup memory.peak)")
    ap.add_argument("--host-pid", type=int, help="host PID (VmHWM)")
    ap.add_argument("--peak-mb", type=int, default=None,
                    help="pre-computed peak MB (used when the tool cannot reach the cgroup//proc itself, e.g. inside a container)")
    ap.add_argument("--source", default="", help="label for where the peak came from")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--null", action="store_true",
                    help="record null with a note (process gone / not measured)")
    args = ap.parse_args()

    data = json.loads(RAM.read_text()) if RAM.is_file() else {}

    if args.null:
        peak_mb, source = None, args.source or "none"
    elif args.peak_mb is not None:
        peak_mb = args.peak_mb
        source = args.source or "pre-computed peak"
    elif args.container:
        peak_mb = container_peak_mb(args.container)
        source = f"cgroup memory.peak ({args.container})"
    elif args.host_pid:
        peak_mb = host_hwm_mb(args.host_pid)
        source = f"VmHWM (pid {args.host_pid})"
    else:
        raise SystemExit("need --container, --host-pid, --peak-mb or --null")

    data[args.tag] = {
        "peak_mb": peak_mb,
        "source": source,
        "note": args.note,
        "captured_at": subprocess.run(
            ["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"],
            capture_output=True, text=True,
        ).stdout.strip(),
    }
    RAM.write_text(json.dumps(data, indent=2) + "\n")
    print(f"  {args.tag}: peak_mb={peak_mb} ({source}) -> {RAM}")


if __name__ == "__main__":
    main()
