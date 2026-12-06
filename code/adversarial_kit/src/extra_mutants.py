#!/usr/bin/env python3
"""Expanded mutants of core/wad18.c (signed WAD-18 layer). Each is judged by (A) the capsule's own `make gates` and (B) the independent oracle (oracle_check.py).
Usage: extra_mutants.py <pristine_capsule_dir> <first_idx> <last_idx> <out.tsv>
Status: invalid = does not compile under the capsule's -Werror flags; killed_by = which suite(s) detected it; survived = neither."""
import sys, subprocess, shutil, tempfile, os, re
P=os.path.abspath(sys.argv[1]); a,b=int(sys.argv[2]),int(sys.argv[3]); out=sys.argv[4]
KIT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M=[ # id, old, new, occurrence(1-based), description
('X01_mul_sign_flip','(a<0)!=(b<0),ovf','(a<0)==(b<0),ovf',1,'wad_mul_f: result sign rule inverted'),
('X02_div_sign_flip','(a<0)!=(b<0),ovf','(a<0)==(b<0),ovf',2,'wad_div_f: result sign rule inverted'),
('X03_finish_neg_sat_sign','*ovf=1; return neg?-WMAX:WMAX; }','*ovf=1; return WMAX; }',1,'finish(): negative saturation returns +MAX'),
('X04_finish_boundary','q.lo>(uint64_t)WMAX','q.lo>=(uint64_t)WMAX',1,'finish(): saturate when |q| == INT64_MAX (off-by-one)'),
('X05_add_sat_sign','return a<0?-WMAX:WMAX; } return r;','return WMAX; } return r;',1,'wad_add_f: negative overflow saturates to +MAX'),
('X06_sub_min_guard_removed','if(b==INT64_MIN){                                  /* -b is unrepresentable; the exact result is a+2^63 */\n        if(a<0) return (wad_t)((uint64_t)a+0x8000000000000000ULL); /* in [0,WMAX]: exact, no overflow */\n        *ovf=1; return WMAX;                           /* a>=0: exact result >= 2^63 > WMAX */\n    }','',1,'wad_sub_f: INT64_MIN guard removed (-b is then signed-overflow UB)'),
('X07_div0_sign','if(b==0){ *ovf=1; return a<0?-WMAX:WMAX; }','if(b==0){ *ovf=1; return WMAX; }',1,'wad_div_f: x/0 with x<0 returns +MAX'),
('X08_mag_off_by_one','a<0?(uint64_t)0-(uint64_t)a:(uint64_t)a','a<0?(uint64_t)(-(a+1)):(uint64_t)a',1,'mag(): |a| off by one for negatives'),
('X09_mul_scale','wad_udivround(p,(uint64_t)WAD_ONE)','wad_udivround(p,(uint64_t)WAD_ONE-1u)',1,'wad_mul_f: scale divisor 10^18-1'),
('X10_div_scale','u128_mul64(mag(a),(uint64_t)WAD_ONE)','u128_mul64(mag(a),(uint64_t)WAD_ONE+1u)',1,'wad_div_f: scale multiplier 10^18+1'),
('X11_mul64_drop_carry','+(p10>>32)+(mid>>32);','+(p10>>32);',1,'u128_mul64: drops mid carry into hi word'),
('X12_add_ovf_flag_dropped_sat_ok','if(((a^r)&(b^r))<0){ *ovf=1; return a<0?-WMAX:WMAX; }','if(((a^r)&(b^r))<0){ *ovf=1; return a<0?-WMAX:(wad_t)(WMAX-1); }',1,'wad_add_f: positive saturation returns MAX-1'),
]
rows=[]
for (mid,old,new,occ,desc) in M[a:b+1]:
    src=open(f'{P}/code/core/wad18.c').read(); idx=-1
    for _ in range(occ): idx=src.find(old,idx+1); 
    if idx<0: rows.append((mid,desc,'NOT_APPLIED','','')); continue
    mut=src[:idx]+new+src[idx+len(old):]; W=tempfile.mkdtemp(); shutil.copytree(P,f'{W}/c'); 
    open(f'{W}/c/code/core/wad18.c','w').write(mut); shutil.rmtree(f'{W}/c/code/build',ignore_errors=True)
    # (A) capsule gates
    g=subprocess.run(['make','gates'],cwd=f'{W}/c/code',capture_output=True,text=True); gl=(g.stdout+g.stderr)
    if g.returncode!=0 and re.search(r'error:',gl) and not re.search(r'(FAIL|MISMATCH|SURVIVED)',gl): A='invalid_or_build_error'
    else: A='killed' if g.returncode!=0 else 'survived'
    firstfail=' ; '.join(re.findall(r'(?:MUTANT.*SURVIVED.*|.*GATE FAIL.*|.*FAIL.*|.*MISMATCH.*)',gl)[:2])[:160]
    # (B) independent oracle
    c=subprocess.run(['gcc','-std=c99','-O2','-w','-I',f'{W}/c/code/core',f'{KIT}/src/wad18_driver.c',f'{W}/c/code/core/wad18.c','-o',f'{W}/drv'],capture_output=True,text=True)
    if c.returncode!=0: B='invalid_or_build_error'; ob=''
    else:
        r=subprocess.run(['python3',f'{KIT}/src/oracle_check.py',f'{W}/drv','20260601','100000','--vectors',f'{W}/v.txt'],capture_output=True,text=True)
        B='killed' if r.returncode!=0 else 'survived'; ob=(r.stdout.strip()+r.stderr.strip()[-80:]).replace('\n',' ')
    rows.append((mid,desc,'capsule:'+A,'oracle:'+B,firstfail+' | '+ob)); shutil.rmtree(W,ignore_errors=True)
    print('\t'.join(rows[-1]),flush=True)
open(out,'a').write('\n'.join('\t'.join(r) for r in rows)+'\n')
