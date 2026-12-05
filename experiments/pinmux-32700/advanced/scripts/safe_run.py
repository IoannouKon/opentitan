# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

"""Sequential local jobs with a conservative resource watchdog and durable checkpoints."""
import argparse
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "checkpoints"
STATE.mkdir(exist_ok=True)
MIB = 1024**2


def atomic(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w") as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def procstat(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return {
            "pid": int(pid),
            "pgrp": int(fields[2]),
            "session": int(fields[3]),
            "start_ticks": int(fields[19]),
            "rss": int(fields[21]) * os.sysconf("SC_PAGE_SIZE"),
        }
    except (OSError, ValueError, IndexError):
        return None


def group_members(pgid):
    result = []
    for path in Path("/proc").iterdir():
        if path.name.isdigit():
            data = procstat(path.name)
            if data and data["pgrp"] == pgid and data["session"] == pgid:
                result.append(data)
    return result


def sample(pgid=None):
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        memory[key] = int(value.split()[0]) * 1024
    cpu = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:]))
    return {
        "time": time.time(),
        "available_bytes": memory["MemAvailable"],
        "swap_used_bytes": memory["SwapTotal"] - memory["SwapFree"],
        "loadavg": list(map(float, Path("/proc/loadavg").read_text().split()[:3])),
        "cpu_total_ticks": sum(cpu[:8]),
        "cpu_idle_ticks": cpu[3] + cpu[4],
        "linux_disk_free": shutil.disk_usage(ROOT).free,
        "host_disk_free": shutil.disk_usage(
            os.environ.get(
                "PINMUX_HOST_DISK", "/mnt/c" if Path("/mnt/c").exists() else str(ROOT)
            )
        ).free,
        "job_rss_bytes": sum(x["rss"] for x in group_members(pgid)) if pgid else 0,
    }


def run_stage(
    name,
    args,
    cwd,
    log,
    env=None,
    output=None,
    timeout=1800,
    address_limit_mb=2048,
    rss_limit_mb=1536,
):
    # Check every previously recorded job before starting another expensive task.
    for file in STATE.glob("*.json"):
        try:
            old = json.loads(file.read_text())
        except (ValueError, OSError):
            continue
        if old.get("status") == "running" and group_members(old.get("pgid", -1)):
            raise RuntimeError(
                "A recorded verification job is already running: " + str(file)
            )
    record = {
        "name": name,
        "args": list(map(str, args)),
        "cwd": str(cwd),
        "started": time.time(),
        "status": "starting",
        "memory_floor_MiB": 2048,
        "group_rss_limit_MiB": rss_limit_mb,
        "address_space_limit_MiB": address_limit_mb,
        "swap_growth_limit": "32 MiB in a 10-second window",
        "command_sha256": hashlib.sha256(
            repr(list(map(str, args))).encode()
        ).hexdigest(),
    }
    target = STATE / (name + ".json")
    atomic(target, record)
    first = sample()
    if (
        first["available_bytes"] < 2048 * MIB
        or min(first["linux_disk_free"], first["host_disk_free"]) < 5120 * MIB
    ):
        record.update(
            status="stopped",
            reason="Insufficient RAM or disk space before start",
            exit="RESOURCE_STOP",
        )
        atomic(target, record)
        return record

    def limits():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if address_limit_mb:
            limit = address_limit_mb * MIB
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    window = deque([first])
    reason = None
    stop_started = None
    peak = 0
    previous = first
    with (
        Path(log).open("w") as err,
        (STATE / (name + ".resources.jsonl")).open("a") as monitor,
    ):
        err.write("COMMAND " + repr(record["args"]) + "\n")
        err.flush()
        stdout = Path(output).open("w") if output else err
        try:
            jobenv = dict(
                os.environ if env is None else env,
                OMP_NUM_THREADS="1",
                OPENBLAS_NUM_THREADS="1",
                MKL_NUM_THREADS="1",
                NUMEXPR_NUM_THREADS="1",
                MAKEFLAGS="-j1",
                MAX_JOBS="1",
            )
            proc = subprocess.Popen(
                ["nice", "-n", "19", "ionice", "-c", "3", *record["args"]],
                cwd=cwd,
                env=jobenv,
                stdout=stdout,
                stderr=err,
                start_new_session=True,
                preexec_fn=limits,
            )
            record.update(
                status="running",
                pid=proc.pid,
                pgid=proc.pid,
                process_start=procstat(proc.pid),
                watchdog_pid=os.getpid(),
            )
            atomic(target, record)
            while True:
                current = sample(proc.pid)
                peak = max(peak, current["job_rss_bytes"])
                total = current["cpu_total_ticks"] - previous["cpu_total_ticks"]
                idle = current["cpu_idle_ticks"] - previous["cpu_idle_ticks"]
                current["cpu_busy_percent"] = (
                    round(100 * (total - idle) / total, 2) if total else 0
                )
                window.append(current)
                while len(window) > 1 and current["time"] - window[0]["time"] > 10:
                    window.popleft()
                monitor.write(json.dumps(current) + "\n")
                monitor.flush()
                if int(current["time"]) % 5 == 0:
                    os.fsync(monitor.fileno())
                if reason is None:
                    if current["available_bytes"] < 2048 * MIB:
                        reason = "Available RAM below 2 GiB"
                    elif (
                        current["swap_used_bytes"]
                        - min(x["swap_used_bytes"] for x in window)
                        > 32 * MIB
                    ):
                        reason = "Swap increased by more than 32 MiB within 10 seconds"
                    elif current["job_rss_bytes"] > rss_limit_mb * MIB:
                        reason = "Conservative job RSS cap exceeded"
                    elif (
                        min(current["linux_disk_free"], current["host_disk_free"])
                        < 5120 * MIB
                    ):
                        reason = "Available disk below 5 GiB"
                    elif current["time"] - record["started"] > timeout:
                        reason = "Stage timeout"
                    if reason:
                        stop_started = time.monotonic()
                        err.write("\nWATCHDOG graceful stop: " + reason + "\n")
                        err.flush()
                        if group_members(proc.pid):
                            os.killpg(proc.pid, signal.SIGTERM)
                if (
                    reason
                    and time.monotonic() - stop_started > 10
                    and group_members(proc.pid)
                ):
                    os.killpg(proc.pid, signal.SIGKILL)
                code = proc.poll()
                if code is not None and not group_members(proc.pid):
                    break
                previous = current
                time.sleep(1)
            record.update(
                status="stopped" if reason else ("passed" if code == 0 else "failed"),
                exit="RESOURCE_STOP" if reason else code,
                reason=reason,
                finished=time.time(),
                peak_job_rss_bytes=peak,
                seconds=round(time.time() - record["started"], 3),
            )
            err.flush()
            os.fsync(err.fileno())
            monitor.flush()
            os.fsync(monitor.fileno())
            if output:
                stdout.flush()
                os.fsync(stdout.fileno())
        finally:
            if output:
                stdout.close()
    atomic(target, record)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--cwd", type=Path, default=ROOT)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    result = run_stage(args.name, command, args.cwd, args.log, env=os.environ.copy())
    print(json.dumps(result, indent=2))
