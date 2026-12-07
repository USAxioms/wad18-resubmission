#!/bin/bash
# Reproduce every artifact cited in the manuscript.  Usage: bash adversarial_kit/run_all.sh <extracted_capsule_dir_containing_code/>
# Needs: gcc, python3, make.  No network.  The 30 timing runs take about 24 minutes; the whole kit takes roughly an hour on one vCPU.
set -eu; C=$(readlink -f "$1"); K=$(cd "$(dirname "$0")" && pwd); R=$K/results; mkdir -p "$R"; CODE=$C/code; CORE=$CODE/core; BT=$CODE/breakthrough; T=$(mktemp -d)
SAN="-std=c99 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined"
for v in O0 O3; do
  gcc -std=c99 -$v -I$CORE $K/src/wad18_driver.c $CORE/wad18.c -o $T/d64_$v
  gcc -std=c99 -$v -I$CORE $K/src/wad128_driver.c $CORE/wad18.c $CORE/wad128.c -o $T/d128_$v
  gcc -std=c99 -$v -I$CORE -I$BT $K/src/r3_driver.c $BT/r3.c $CORE/wad18.c -o $T/dr3_$v
done
gcc $SAN -I$CORE $K/src/wad18_driver.c $CORE/wad18.c -o $T/d64_san
gcc $SAN -I$CORE $K/src/wad128_driver.c $CORE/wad18.c $CORE/wad128.c -o $T/d128_san
gcc $SAN -I$CORE -I$BT $K/src/r3_driver.c $BT/r3.c $CORE/wad18.c -o $T/dr3_san
# 1. independent oracles (64-bit, 128-bit, R3) on O0, O3, ASan+UBSan; structured coverage of the 64-bit vector set
for v in O0 O3 san; do
  python3 $K/src/oracle_check.py $T/d64_$v 20260601 400000 --report $R/oracle_$v.json --vectors $T/vec_$v.txt || true
  python3 $K/src/oracle128_check.py $T/d128_$v 20260601 400000 --report $R/oracle128_$v.json || true
  python3 $K/src/r3_oracle_check.py $T/dr3_$v 20260601 200000 --report $R/r3_oracle_$v.json || true
done
python3 $K/src/structured_coverage.py $T/vec_O0.txt $R/structured_coverage.json
# 2. independent division audit, 4 x 3,000,000 vectors (seeds 20260602..20260605)
mkdir -p $R/division_independent; for c in 0 1 2 3; do python3 $K/src/division_independent.py $T/d64_O3 $c 3000000 $R/division_independent/chunk$c.json; done
# 3. configuration sweep, baselines on the pre-fix sources, ds-math model, mutants
python3 $K/src/config_sweep.py $CODE $R $T/vec_O0.txt $R/config_sweep.json
python3 $K/src/baselines.py $CODE $K $R/baselines.json
python3 $K/src/dsmath_model.py $T/d64_O3 $T/vec_O0.txt $R/dsmath_model.json
python3 $K/src/gen_mutants_md.py $CODE
python3 $K/src/new_mutants.py $CODE $R/new_mutants.tsv
python3 $K/src/equivalent_mutants.py $CODE
# 4. scaling, tamper matrix, extra mutants X01-X12, 30-run timing and its variance analysis
python3 $K/src/scaling.py $CODE $R/scaling/scaling.json 7 2>/dev/null || { mkdir -p $R/scaling; python3 $K/src/scaling.py $CODE $R/scaling/scaling.json 7; }
bash $K/src/tamper_experiments.sh "$C" $R/tamper
for i in 0 6; do python3 $K/src/extra_mutants.py "$C" $i $((i+5)) $R/extra_mutants.tsv; done
bash $K/src/timing_30.sh "$C" $R/timing 1 30; python3 $K/src/aggregate_timing.py $R/timing | tee $R/timing/summary.txt; python3 $K/src/variance.py $R/timing $R/timing/variance.json
