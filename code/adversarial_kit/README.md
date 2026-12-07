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

## Scripts added in revision 2 (all invoked by `run_all.sh`)
| Script | Question it answers |
|---|---|
| `oracle128_check.py`, `wad128_driver.c` | independent exact oracle for the 128-bit layer (831,400 vectors) |
| `r3_oracle_check.py`, `r3_driver.c` | independent exact oracle for R3 (1,498,222 vectors) |
| `structured_coverage.py` | counts per operation of sign combinations, powers of ten, extremes, ties, underflow, division by zero |
| `division_independent.py` | 12,000,000 division vectors against exact Python integers (seeds 20260602 to 20260605) |
| `config_sweep.py` | output digests across 12 gcc configurations |
| `baselines.py`, `prefix_sources/` | ASan/UBSan, `-ftrapv`, `-fanalyzer`, `-Wconversion` on the pre-fix sources |
| `dsmath_model.py` | model of the published ds-math `wmul`/`wdiv` compared with WAD-18 (not an execution of Solidity) |
| `gen_mutants_md.py`, `new_mutants.py`, `equivalent_mutants.py` | exact per-mutant table, independent judging of the 16 new mutants, the two equivalent mutants |
| `scaling.py` | run time and trace digests for 10^4 to 10^8 cycles |
| `variance.py` | variance decomposition and drift of the 30 timing runs |
Results from the previous revision (44-entry ledger) are kept in `results_revision1_44entry_capsule/`.
