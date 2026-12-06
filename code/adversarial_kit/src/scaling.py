#!/usr/bin/env python3
"""Workload-scaling study for the damped-oscillator benchmark (benchmark/bench.c with CYCLES overridden).
For each N: build at -O0 and -O3, run R repetitions, record wall time (median, min, max) and the TRACE_SHA256 over all 2N state words.
Reports ns/cycle, the least-squares slope of time vs N, and whether the trace digest is identical across -O0/-O3 and across repetitions.
Usage: scaling.py <capsule_root> <out.json> [reps]"""
import sys, os, re, subprocess, time, json, statistics, tempfile, shutil
root,out=sys.argv[1],sys.argv[2]; R=int(sys.argv[3]) if len(sys.argv)>3 else 7
FLAGS='-std=c99 -Wall -Wextra -pedantic -Werror -fno-fast-math'.split()
SIZES=[10**4,10**5,10**6,10**7]; BIG=10**8
tmp=tempfile.mkdtemp(); res=[]
def build(n,opt):
    src=open(os.path.join(root,'benchmark/bench.c')).read().replace('#define CYCLES 1000000','#define CYCLES %d'%n)
    d=os.path.join(tmp,'b%d'%n); os.makedirs(d+'/benchmark',exist_ok=True)
    for sub in('core','breakthrough'): 
        if not os.path.exists(d+'/'+sub): shutil.copytree(os.path.join(root,sub),d+'/'+sub)
    open(d+'/benchmark/bench.c','w').write(src); exe='%s/bench_O%s'%(d,opt)
    subprocess.run(['cc']+FLAGS+['-O'+opt,d+'/benchmark/bench.c',d+'/core/wad18.c',d+'/core/sha256.c',d+'/breakthrough/r3.c','-o',exe],check=True); return exe
for n in SIZES+[BIG]:
    row={'cycles':n}
    for opt in('0','3'):
        reps=R if n<BIG else (1 if opt=='0' else 3); exe=build(n,opt); ts=[]; dig=set()
        for _ in range(reps):
            t=time.perf_counter(); o=subprocess.run([exe],capture_output=True,text=True); ts.append(time.perf_counter()-t)
            assert o.returncode==0 and 'ALL CERTIFICATE CHECKS PASS' in o.stdout
            dig.add(re.search(r'TRACE_SHA256 (\w+)',o.stdout).group(1))
        row['O'+opt]={'reps':reps,'median_s':statistics.median(ts),'min_s':min(ts),'max_s':max(ts),'ns_per_cycle_median':statistics.median(ts)/n*1e9,'digests':sorted(dig)}
    row['digest_identical_O0_O3']=row['O0']['digests']==row['O3']['digests'] and len(row['O0']['digests'])==1
    res.append(row); print(n,'O0 %.3fs O3 %.3fs identical=%s'%(row['O0']['median_s'],row['O3']['median_s'],row['digest_identical_O0_O3']),flush=True)
def slope(opt):
    xs=[r['cycles'] for r in res]; ys=[r[opt]['median_s'] for r in res]; mx,my=sum(xs)/len(xs),sum(ys)/len(ys)
    b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs); a=my-b*mx
    ss=sum((y-(a+b*x))**2 for x,y in zip(xs,ys)); st=sum((y-my)**2 for y in ys); return {'slope_ns_per_cycle':b*1e9,'intercept_s':a,'r2':1-ss/st}
r={'host_note':'single host; see paper Section IV-A','sizes':res,'fit_O0':slope('O0'),'fit_O3':slope('O3')}
json.dump(r,open(out,'w'),indent=1); print(json.dumps({k:r[k] for k in('fit_O0','fit_O3')}))
shutil.rmtree(tmp)
