#!/usr/bin/env python3
"""Mutants of the 128-bit layer (core/wad128.c) and of R3 (breakthrough/r3.c), each judged twice, quickly (no `make gates`):
 (A) the capsule's own C gate for that component (benchmark/wad128_boundary.c or benchmark/r3_audit.c), as tools/mutate.sh does;
 (B) the independent Python oracle (oracle128_check.py or r3_oracle_check.py).
Usage: new_mutants.py <capsule_code_dir> <out.tsv>.  NOTE: these mutants were written after the defects they target were known (see paper)."""
import sys, os, subprocess, tempfile, shutil
C=os.path.abspath(sys.argv[1]); out=sys.argv[2]; KIT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FL=['-std=c99','-O2','-w']
M=[ # id, component, file, old, new, description
('S01_sub128_min_regression','128','core/wad128.c','if(isneg(a)){ a.hi&=0x7FFFFFFFFFFFFFFFULL; return a; }','','restore the original w128_sub_f(a,MIN128) behaviour'),
('S02_sub128_min_pos_no_ovf','128','core/wad128.c','*ovf=1; return wmax(0); }                                /* a>=0','return wmax(0); }                                /* a>=0','no flag for a>=0, b=MIN128'),
('S03_sub128_clear_wrong_bit','128','core/wad128.c','a.hi&=0x7FFFFFFFFFFFFFFFULL; return a;','a.hi&=0xBFFFFFFFFFFFFFFFULL; return a;','a+2^127 computed by clearing bit 126 instead of 127'),
('S04_finish128_neg_sat_sign','128','core/wad128.c','if(q[2]||q[3]||(q[1]>>63)){ *ovf=1; return wmax(neg); }','if(q[2]||q[3]||(q[1]>>63)){ *ovf=1; return wmax(0); }','mul/div negative saturation returns +MAX'),
('S05_add128_neg_sat_sign','128','core/wad128.c','isneg(r)!=isneg(a)){ *ovf=1; return wmax(isneg(a)); }','isneg(r)!=isneg(a)){ *ovf=1; return wmax(0); }','add negative overflow saturates to +MAX'),
('S06_div128_zero_sign','128','core/wad128.c','if(b.hi==0u&&b.lo==0u){ *ovf=1; return wmax(isneg(a)); }','if(b.hi==0u&&b.lo==0u){ *ovf=1; return wmax(0); }','x/0 with x<0 returns +MAX'),
('S07_finish128_range_2_126','128','core/wad128.c','(q[1]>>63)){ *ovf=1; return wmax(neg); }','(q[1]>>62)){ *ovf=1; return wmax(neg); }','mul/div saturate when |q| >= 2^126'),
('R01_r3_hi_cap_regression','r3','breakthrough/r3.c','refine(0u,UINT64_MAX,tgt(w))','refine(0u,(uint64_t)WAD_ONE,tgt(w))','restore bisection range hi=1e18'),
('R02_r3_w0_guard_removed','r3','breakthrough/r3.c','return w==0u ? 0u : refine','return refine','remove the w==0 guard'),
('R03_r3_pred_strict','r3','breakthrough/r3.c','u128_mul64(s,s),target)>=0','u128_mul64(s,s),target)>0','predicate s^2 > target instead of >='),
('R04_r3_refine_base_lo','r3','breakthrough/r3.c','if(hi-lo<=1u){ return hi; }','if(hi-lo<=1u){ return lo; }','bisection returns lo instead of hi'),
('R05_r3_tgt_scale','r3','breakthrough/r3.c','4u*(uint64_t)WAD_ONE','2u*(uint64_t)WAD_ONE','target 2wS instead of 4wS'),
('R06_r3_a_sub_swapped','r3','breakthrough/r3.c','wad_sub_f(d.s,d.w,ovf)','wad_sub_f(d.w,d.s,ovf)','a = w - s instead of s - w'),
('R07_r3_range_bound','r3','breakthrough/r3.c','d.a<=WAD_ONE','d.a<WAD_ONE','ok_range upper bound strict'),
('R08_r3_ok_feas_inverted','r3','breakthrough/r3.c','d.ok_feas=pred(','d.ok_feas=!pred(','ok_feas inverted'),
('R09_r3_ok_min_wrap_regression','r3','breakthrough/r3.c','(d.s==0)||!pred(','!pred(','ok_min wraps for s==0'),
]
rows=[]
for mid,comp,f,old,new,desc in M:
    W=tempfile.mkdtemp(); shutil.copytree(C,W+'/c',ignore=shutil.ignore_patterns('build')); src=open(f'{W}/c/{f}').read()
    if old not in src: rows.append((mid,desc,'NOT_APPLIED','','')); continue
    open(f'{W}/c/{f}','w').write(src.replace(old,new,1)); c=W+'/c'
    if comp=='128':
        gate=['benchmark/wad128_boundary.c','core/wad18.c','core/wad128.c']; drv=[KIT+'/src/wad128_driver.c','core/wad18.c','core/wad128.c']; orc='oracle128_check.py'; inc=['-Icore']
    else:
        gate=['benchmark/r3_audit.c','breakthrough/r3.c','core/wad18.c']; drv=[KIT+'/src/r3_driver.c','breakthrough/r3.c','core/wad18.c']; orc='r3_oracle_check.py'; inc=['-Icore','-Ibreakthrough']
    g=subprocess.run(['gcc']+FL+inc+gate+['-o',W+'/gate'],cwd=c,capture_output=True,text=True)
    A='build_error' if g.returncode else ('killed' if subprocess.run([W+'/gate'],capture_output=True).returncode else 'survived')
    d=subprocess.run(['gcc']+FL+inc+drv+['-o',W+'/drv'],cwd=c,capture_output=True,text=True)
    if d.returncode: B,ob='build_error',''
    else:
        r=subprocess.run(['python3',f'{KIT}/src/{orc}',W+'/drv','20260601','100000'],capture_output=True,text=True)
        B='killed' if r.returncode else 'survived'; ob=r.stdout.strip().split('\n')[0]
    rows.append((mid,desc,'gate:'+A,'oracle:'+B,ob)); shutil.rmtree(W,ignore_errors=True)
with open(out,'w') as fo:
    fo.write('id\tdescription\tcapsule_gate\tindependent_oracle\toracle_summary\n')
    for r in rows: fo.write('\t'.join(r)+'\n')
for r in rows: print(r[0],r[2],r[3])
