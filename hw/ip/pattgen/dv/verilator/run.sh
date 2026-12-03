#!/usr/bin/env bash
# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

if [[ $# != 1 ]]; then
  echo "Usage: bash $0 <results-directory>" >&2
  exit 2
fi

test_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo_dir=$(git -C "$test_dir" rev-parse --show-toplevel)
rtl_dir="$repo_dir/hw/ip/pattgen/rtl"
prim_dir="$repo_dir/hw/ip/prim/rtl"
verilator=$(command -v "${VERILATOR:-verilator}")
verilator=$(realpath -- "$verilator")
mkdir -p -- "$1"
cd -- "$1"

export MAKEFLAGS=-j1
sources=(
  "$rtl_dir/pattgen_ctrl_pkg.sv"
  "$rtl_dir/pattgen_reg_pkg.sv"
  "$prim_dir/prim_intr_hw.sv"
  "$rtl_dir/pattgen_chan.sv"
  "$rtl_dir/pattgen_core.sv"
  "$test_dir/pattgen_regression_tb.sv"
)
{
  git -C "$repo_dir" rev-parse HEAD
  "$verilator" --version
  sha256sum "${sources[@]}"
} > versions.log

nice -n 15 ionice -c 3 "$verilator" --binary --timing --trace --assert \
  --timescale 1ns/1ps --top-module pattgen_regression_tb -j 1 --threads 1 \
  -CFLAGS -O0 -I"$prim_dir" "${sources[@]}" 2>&1 | tee build.log

status=0
for suite in abort normal boundary restart reset; do
  mkdir -p "$suite"
  if ! (cd "$suite" && nice -n 15 ionice -c 3 ../obj_dir/Vpattgen_regression_tb \
      "+suite=$suite" > simulation.log 2>&1); then
    status=1
  fi
  if ! grep '^RESULT ' "$suite/simulation.log"; then
    tail -n 20 "$suite/simulation.log"
  fi
  if ! grep -Eq "^RESULT $suite PASS scenarios=[1-9][0-9]* errors=0$" \
      "$suite/simulation.log" || [[ ! -s "$suite/pattgen.vcd" ]]; then
    status=1
  fi
done > summary.log
cat summary.log
exit "$status"
