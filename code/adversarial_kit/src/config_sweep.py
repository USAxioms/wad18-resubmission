#!/usr/bin/env python3
"""Output invariance across a wider compiler-configuration sweep (same gcc; this is NOT a multi-compiler or multi-architecture test).
For each configuration build and run: oscillator (1e6 cycles), three-axis, 128-bit test, and the three oracle drivers on the oracle vector sets.
Reports the trace SHA-256 and driver-output SHA-256 per configuration and whether all configurations agree.
Usage: config_sweep.py <capsule_code_dir> <kit_results_dir> <vectors64.txt> <out.json>"""
import sys, os, re, subprocess, hashlib, json
C,R,V64,out=sys.argv[1:5]; K=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE=['-std=c99','-Wall','-Wextra','-pedantic','-Werror','-fno-fast-math']
CFG=['-O0','-O1','-O2','-O3','-Os','-Og','-O3 -march=native','-O2 -funroll-loops','-O3 -fno-inline','-O3 -flto','-O2 -fwrapv','-O0 -ftrapv']
def cc(flags,srcs,exe,extra=(),base=BASE):
    return subprocess.run(['gcc']+base+flags.split()+list(srcs)+['-I'+C+'/core','-I'+C+'/breakthrough','-o',exe]+list(extra),capture_output=True,text=True,cwd=C)
def run(exe,inp=None):
    return subprocess.run([exe],input=inp,capture_output=True,text=True,cwd=C)
# vector inputs
sys.argv=['x']
src=open(K+'/src/oracle128_check.py').read().split('def main')[0]; g={}; exec(src,g); V=g['vectors'](20260601,400000)
in128=''.join('%s %s %s\n'%(op,g['h'](a),g['h'](b)) for _,op,a,b in V)
src=open(K+'/src/r3_oracle_check.py').read().split('def main')[0]; g2={}; exec(src,g2); V2=g2['vectors'](20260601,200000)
inr3=''.join(' '.join(str(x) for x in v[1])+'\n' for v in V2)
in64=open(V64).read()
ref={'oracle64':json.load(open(R+'/oracle_O0.json'))['driver_output_sha256'],'oracle128':json.load(open(R+'/oracle128_O0.json'))['driver_output_sha256'],'r3':json.load(open(R+'/r3_oracle_O0.json'))['driver_output_sha256']}
def dig(o): return hashlib.sha256((o.strip()+'\n').encode()).hexdigest()
rows=[]
for f in CFG:
    row={'config':f}; t='/tmp/sw'; os.makedirs(t,exist_ok=True)
    jobs={'oscillator':(['benchmark/bench.c','core/wad18.c','core/sha256.c','breakthrough/r3.c'],r'TRACE_SHA256 (\w+)',None,()),
          'threeaxis':(['benchmark/multiaxis.c','core/wad18.c','core/sha256.c','breakthrough/r3.c'],r'MULTI_TRACE_SHA256 (\w+)',None,()),
          'w128':(['benchmark/wad128_test.c','core/wad18.c','core/wad128.c','core/sha256.c','breakthrough/r3.c','breakthrough/r3_128.c'],r'WAD128_TRACE_SHA256 (\w+)',None,())}
    for name,(srcs,pat,_,ex) in jobs.items():
        r=cc(f,srcs,t+'/'+name); 
        if r.returncode: row[name]='BUILD_FAILED'; continue
        o=run(t+'/'+name); m=re.search(pat,o.stdout); row[name]=m.group(1) if (m and o.returncode==0) else 'RUN_FAILED'
    for name,srcs,inp,key in (('oracle64',['adversarial_kit/src/wad18_driver.c','core/wad18.c'],in64,'oracle64'),('oracle128',['adversarial_kit/src/wad128_driver.c','core/wad18.c','core/wad128.c'],in128,'oracle128'),('r3',['adversarial_kit/src/r3_driver.c','breakthrough/r3.c','core/wad18.c'],inr3,'r3')):
        r=cc(f,srcs,t+'/'+name,base=['-std=c99'])
        if r.returncode: row[name]='BUILD_FAILED'; continue
        o=run(t+'/'+name,inp); row[name]=dig(o.stdout) if o.returncode==0 else 'RUN_FAILED'
    rows.append(row); print(f.ljust(22),{k:(v[:10] if isinstance(v,str) else v) for k,v in row.items() if k!='config'},flush=True)
cols=['oscillator','threeaxis','w128','oracle64','oracle128','r3']
ok=[c for c in cols if len({r[c] for r in rows if r[c] not in('BUILD_FAILED','RUN_FAILED')})==1]
res={'configs':CFG,'rows':rows,'columns_identical_across_all_successful_configs':ok,'recorded_oracle_digests_match':{k:all(r[k]==ref[k] for r in rows if r[k] not in('BUILD_FAILED','RUN_FAILED')) for k in ref}}
json.dump(res,open(out,'w'),indent=1); print('identical across configs:',ok); print('match recorded oracle digests:',res['recorded_oracle_digests_match'])
