#!/usr/bin/env python3
"""Execute the two mutants argued equivalent against every 128-bit judge and the independent oracle; write EQUIVALENT_MUTANTS.md.
Usage: equivalent_mutants.py <capsule_code_dir>"""
import sys, subprocess, shutil, tempfile, os
C=os.path.abspath(sys.argv[1]); K=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EQ=[('E1_mul256_p1hi_p2hi_carry','core/wad128.c','t=p1.hi; s=t+p2.hi; if(s<t)c2++;','t=p1.hi; s=t+p2.hi;'),
    ('E2_udiv_shift_carry','core/wad128.c','if(carry||u128_cmp(r,d)>=0){','if(u128_cmp(r,d)>=0){')]
FL=['-std=c99','-O2','-w','-Icore','-Ibreakthrough']; rows=[]
for name,f,old,new in EQ:
    W=tempfile.mkdtemp(); shutil.copytree(C,W+'/c',ignore=shutil.ignore_patterns('build','adversarial_kit')); shutil.copytree(K+'/src',W+'/c/kit_src')
    p=W+'/c/'+f; s=open(p).read(); assert old in s,name; open(p,'w').write(s.replace(old,new,1)); c=W+'/c'; res={}
    judges={'bignum oracle':['benchmark/wad128_bigoracle.c','core/wad18.c','core/wad128.c'],'int128 oracle':['benchmark/wad128_oracle.c','core/wad18.c','core/wad128.c'],
            '128-bit boundary gate':['benchmark/wad128_boundary.c','core/wad18.c','core/wad128.c'],'128-bit test':['benchmark/wad128_test.c','core/wad18.c','core/wad128.c','core/sha256.c','breakthrough/r3.c','breakthrough/r3_128.c']}
    for j,srcs in judges.items():
        b=subprocess.run(['gcc']+FL+srcs+['-o',W+'/j'],cwd=c,capture_output=True,text=True)
        r=subprocess.run([W+'/j'],capture_output=True,text=True,cwd=c) if b.returncode==0 else None
        res[j]='build_failed' if b.returncode else ('survived' if r.returncode==0 else 'killed')
    subprocess.run(['gcc']+FL+['kit_src/wad128_driver.c','core/wad18.c','core/wad128.c','-o',W+'/d'],cwd=c,capture_output=True,text=True)
    r=subprocess.run(['python3',K+'/src/oracle128_check.py',W+'/d','20260601','400000'],capture_output=True,text=True)
    res['independent Python oracle (831,400 vectors)']='survived' if r.returncode==0 else 'killed'
    rows.append((name,res)); shutil.rmtree(W,ignore_errors=True)
L=['# Mutants classed equivalent: executed','','Both were argued equivalent in the source; here each was also executed against every 128-bit judge. Equivalence is argued by the proofs below; the survival of every judge is consistent with it but does not prove it.','',
 '| Mutant | Change | '+' | '.join(rows[0][1].keys())+' |','|---|---|'+'---|'*len(rows[0][1])]
for (name,res),(n,f,o,nw) in zip(rows,EQ): L.append('| %s | `%s` -> `%s` | '%(name,o,nw)+' | '.join(res.values())+' |')
L+=['','## Proof sketches','',
 '**E1 (carry of p1.hi + p2.hi in the 256-bit product).** Operands are magnitudes of at most 2^127, so each 64-bit-limb pair product p1 = a0*b1 and p2 = a1*b0 has one factor that is a high limb of at most 2^63 and the other below 2^64. Hence p < 2^63 * 2^64 = 2^127 and p.hi < 2^63, so p1.hi + p2.hi < 2^64 and no carry out is possible.',
 '','**E2 (shift-out bit in the 128-bit long division).** The divisor d is a magnitude of at most 2^127 and the running remainder satisfies r < d at the top of each iteration, so r <= 2^127 - 1 and r.hi <= 2^63 - 1. Therefore bit 63 of r.hi (the bit shifted out by the left shift) is 0 and `carry` is always 0.','']
open(K+'/EQUIVALENT_MUTANTS.md','w').write('\n'.join(L)); [print(n,r) for n,r in rows]
