# WAD-18 adversarial verification kit
Run `./run_all.sh <capsule_dir>` (needs gcc, python3, bash, bc; ~25 min on 1 vCPU). Does not modify the capsule (all work in temp copies).
src/wad18_driver.c   driver linking unmodified core/wad18.c
src/oracle_check.py  independent exact-integer oracle + vector classes (seeded)
src/extra_mutants.py 12 added mutants, judged by capsule `make gates` AND the oracle
src/tamper_experiments.sh  7 tamper scenarios (T0-T6) on fresh capsule copies
src/timing_30.sh, timeshell.sh, aggregate_timing.py  30-rep timing with per-stage breakdown
src/div_equiv_count.c  instrumented COPY of div_equiv.c (phase counters only)
results/  logs actually produced in the authoring environment (1 vCPU Xeon 2.3GHz KVM, Ubuntu 24.04.5, gcc 13.3.0)
Known limits: no MSan (no clang); no cross-platform run; environment is NOT Code Ocean.

Revision: results/ = run against the FIXED core (oracle 0 mismatches in 731,146 vectors, -O0/-O3/ASan+UBSan); results_pre_fix_v1/ = the original run that exposed wad_sub_f(a, INT64_MIN) (26 mismatches) and the 3 gate-surviving mutants. extra_mutants.py X06 now targets the fixed guard text. tamper/ and timing/ in results/ were re-run on the fixed capsule (1 vCPU Xeon 2.30GHz, Ubuntu 24.04.5, gcc 13.3.0); the pre-fix copies live in results_pre_fix_v1/. The new boundary gate is not a separate row in the timing stage table; its time falls in 'other'.
