# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
"""Materialize an independent native workspace; never alter this source checkout."""
import argparse
import pathlib
import shutil
import subprocess
import os
import json

BASE = "b0ab9e95ffd20a2affdefee4f257d8c516879b81"
PROTO = "c37018721cb5991a8984f42d19fd0d1916f0035d"
p = argparse.ArgumentParser()
p.add_argument("--workspace", type=pathlib.Path, required=True)
p.add_argument("--local-repository", type=pathlib.Path)
a = p.parse_args()
source = pathlib.Path(__file__).resolve().parent
out = a.workspace.resolve()
if out.exists():
    p.error("Choose a new workspace: existing results are never overwritten.")
mem = {
    line.split(":")[0]: int(line.split()[1])
    for line in pathlib.Path("/proc/meminfo").read_text().splitlines()
}
if (
    mem["MemAvailable"] < 2 * 1024**2
    or shutil.disk_usage(out.parent).free < 5 * 1024**3
):
    p.error("Need at least 2 GiB available RAM and 5 GiB free disk.")
shutil.copytree(source, out, ignore=shutil.ignore_patterns("__pycache__", ".git"))
for d in [
    "repositories",
    "worktrees",
    "investigation",
    "logs",
    "results",
    "verification",
    "synthesis/baseline",
    "synthesis/optimized",
    "advanced/logs",
    "advanced/results",
    "advanced/formal",
    "advanced/verification",
    "advanced/variants",
    "advanced/plots",
]:
    (out / d).mkdir(parents=True, exist_ok=True)
repo = out / "repositories/opentitan.git"


def git(*args):
    subprocess.run(
        [
            "nice",
            "-n",
            "19",
            "ionice",
            "-c",
            "3",
            "git",
            "-c",
            "pack.threads=1",
            *map(str, args),
        ],
        check=True,
    )


git("init", "--bare", repo)
if a.local_repository:
    common = subprocess.check_output(
        [
            "git",
            "-C",
            str(a.local_repository.resolve()),
            "rev-parse",
            "--path-format=absolute",
            "--git-common-dir",
        ],
        text=True,
    ).strip()
    (repo / "objects/info/alternates").write_text(
        str(pathlib.Path(common) / "objects") + "\n"
    )
    git("--git-dir", repo, "cat-file", "-e", PROTO + "^{commit}")
else:
    git(
        "--git-dir",
        repo,
        "fetch",
        "--depth=2",
        "https://github.com/gautschimi/opentitan.git",
        PROTO,
    )
for label, sha in [("baseline", BASE), ("optimized", PROTO)]:
    git("--git-dir", repo, "cat-file", "-e", sha + "^{commit}")
    git(
        "--git-dir", repo, "worktree", "add", "--detach", out / "worktrees" / label, sha
    )
git("--git-dir", repo, "update-ref", "refs/heads/prototype", PROTO)
shutil.copy2(
    out / "reference_results/initial/selector_storage.csv",
    out / "results/selector_storage.csv",
)
(out / "investigation/bootstrap.json").write_text(
    json.dumps(
        {
            "baseline": BASE,
            "prototype": PROTO,
            "method": "isolated cache and detached source worktrees; optional read-only local object alternate",
        },
        indent=2,
    )
)
print("Prepared:", out)
print("Set PINMUX_TOOLS/PINMUX_VERIBLE_BIN and use the README commands sequentially.")
