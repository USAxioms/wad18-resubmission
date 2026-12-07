#!/bin/bash
# Usage: tamper_experiments.sh <pristine_capsule_dir> <outdir>.  Each scenario: fresh copy, one modification, `make verify`, record rc + verdict lines.
set -u; P=$(readlink -f "$1"); O=$(readlink -f "$2"); mkdir -p "$O"; export LC_ALL=C
run(){ id=$1; desc=$2; mod=$3; if [ -n "${ONLY:-}" ]; then case ",$ONLY," in *",$id,"*) ;; *) return;; esac; fi; W=$(mktemp -d); cp -r "$P" "$W/c"; cd "$W/c/code"; rm -rf build
  ( eval "$mod" ) ; chg=$(cd "$W/c" && diff -rq "$P" . 2>/dev/null | grep -v build | wc -l)
  s=$(date +%s.%N); make verify > "$O/$id.log" 2>&1; rc=$?; e=$(date +%s.%N)
  gates=$(grep -c "ALL GATES PASS" "$O/$id.log"); ledger=$(grep -E "SRC HASH MISMATCH|CHAIN BREAK|FILE HASH MISMATCH|EVIDENCE MISMATCH|chain_ok=" "$O/$id.log" | tr '\n' ';')
  fail=$(grep -E "FAIL|SURVIVED|MISMATCH" "$O/$id.log" | head -3 | tr '\n' ';')
  printf '%s\trc=%s\tfiles_changed_vs_pristine=%s\tgates_all_pass=%s\tledger_verdict=%s\tfirst_failures=%s\twall_s=%.1f\t%s\n' "$id" "$rc" "$chg" "$gates" "$ledger" "$fail" "$(echo "$e-$s"|bc)" "$desc" | tee -a "$O/summary.tsv"
  cd /; rm -rf "$W"; }
[ -n "${ONLY:-}" ] || : > "$O/summary.tsv"
run T0 "pristine copy (control)" ":"
run T1 "append comment to core/wad18.c (behaviour-neutral source edit)" "echo '/* x */' >> core/wad18.c"
run T2 "semantic edit core/wad18.c: rounding tie '>=' -> '>' in wad_udivround" "sed -i 's|if(rem>=d-rem)|if(rem>d-rem)|' core/wad18.c"
run T3 "behaviour-neutral source edit THEN 'make seal' (attacker with write access re-seals)" "echo '/* x */' >> core/wad18.c; (make seal >/dev/null 2>&1)"
run T4 "edit README.md (documentation file)" "echo 'tampered' >> README.md"
run T5 "edit claims.tsv (claim registry) by appending a blank-safe comment line" "printf '\n' >> claims.tsv"
run T6 "history forgery: change ledger seq 21 t1_mismatches 0->1, recompute prev chain for later entries" "python3 - <<'PY'
import hashlib
L=open('ledger.jsonl').read().split('\n')[:-1]
assert '\"t1_mismatches\":0' in L[20]; L[20]=L[20].replace('\"t1_mismatches\":0','\"t1_mismatches\":1')
import re
for i in range(21,len(L)):
    prev=hashlib.sha256((L[i-1]+'\n').encode()).hexdigest(); L[i]=re.sub(r'\"prev\":\"[0-9a-f]+\"','\"prev\":\"'+prev+'\"',L[i])
open('ledger.jsonl','w').write('\n'.join(L)+'\n')
PY"
