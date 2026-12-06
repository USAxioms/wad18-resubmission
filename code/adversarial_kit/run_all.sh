#!/bin/bash
# Reproduce every artifact cited in the manuscript. Usage: ./run_all.sh [extracted_capsule_dir_containing_code/]
set -eu

K=$(cd "$(dirname "$0")" && pwd)
DEFAULT_CAPSULE=$(cd "$K/../.." && pwd)
C=$(readlink -f "${1:-$DEFAULT_CAPSULE}")
R=$K/results
mkdir -p "$R"
CORE=$C/code/core

for v in O0 O3; do
  gcc -std=c99 -$v -I$CORE $K/src/wad18_driver.c $CORE/wad18.c -o /tmp/drv_$v
done
gcc -std=c99 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -I$CORE $K/src/wad18_driver.c $CORE/wad18.c -o /tmp/drv_san

for v in O0 O3 san; do
  python3 $K/src/oracle_check.py /tmp/drv_$v 20260601 400000 --report $R/oracle_$v.json --vectors /tmp/vec_$v.txt || true
done

$K/src/tamper_experiments.sh "$C" $R/tamper
for i in 0 6; do
  python3 $K/src/extra_mutants.py "$C" $i $((i+5)) $R/extra_mutants.tsv
done
$K/src/timing_30.sh "$C" $R/timing 1 30
python3 $K/src/aggregate_timing.py $R/timing | tee $R/timing/summary.txt
