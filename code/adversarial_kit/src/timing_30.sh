#!/bin/bash
# Usage: timing_30.sh <pristine_capsule_dir> <outdir> <first_rep> <last_rep>
# Full `make verify` from a clean tree per repetition; per-recipe-line timing via make SHELL wrapper (src/timeshell.sh).
set -u; P=$(readlink -f "$1"); O=$(readlink -f "$2"); A=$3; N=$4; mkdir -p "$O"; [ -f "$O/totals.tsv" ] || : > "$O/totals.tsv"
for i in $(seq $A $N); do
  W=$(mktemp -d); cp -r "$P" "$W/c"; cd "$W/c/code"; rm -rf build; export TLOG="$O/stages_$i.tsv"; : > "$TLOG"
  s=$(date +%s%N); make SHELL=$(dirname "$(readlink -f "$0")")/timeshell.sh verify > "$O/run_$i.log" 2>&1; rc=$?; e=$(date +%s%N)
  printf '%s\t%s\t%s\n' "$i" "$rc" "$(( (e-s)/1000000 ))" >> "$O/totals.tsv"; cd /; rm -rf "$W"
done
