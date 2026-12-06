#!/usr/bin/env python3
"""Aggregate results/timing: totals + per-stage (by recipe-line content) medians, MAD, bootstrap 95% CI of the median."""
import glob, re, statistics as st, random, json, sys
d=sys.argv[1]; rows=[l.split('\t') for l in open(f'{d}/totals.tsv').read().strip().split('\n')]
tot=sorted((int(r[0]),int(r[2])/1000.0) for r in rows); T=[t for _,t in tot]; assert all(r[1]=='0' for r in rows)
def boot(x,B=10000,seed=1):
    rng=random.Random(seed); m=sorted(st.median([rng.choice(x) for _ in x]) for _ in range(B)); return m[int(.025*B)],m[int(.975*B)]
def summ(x): 
    lo,hi=boot(x); return dict(n=len(x),median=st.median(x),mean=st.mean(x),sd=st.stdev(x),min=min(x),max=max(x),median_ci95=[lo,hi])
STAGES=[('build/ma_O','multiaxis'),('"O0:-O0"','floatbase'),('build/w128','wad128_test'),('build/osc','osc'),('build/oracle','oracle_int128'),('tools/mutate','mutation'),('tamper_test','tamper_selftest'),('claims_selftest','claims_selftest'),('check_claims','claims_check'),('mutate.sh','mutation'),
 ('div_equiv','divequiv'),('bigoracle','bigoracle'),('wad128_oracle','oracle_int128'),('wad128_test','wad128_test'),('multiaxis','multiaxis'),
 ('reentrant','reentrant'),('claims_math','claims_math'),('floatbase','floatbase'),('benchmark/osc','osc'),('sens','sensitivity'),('emb_','embedded'),('ng_','embedded'),
 ('verify_ledger','verify_ledger'),('bench_O','bench_O0_O3')]
per={}
for f in glob.glob(f'{d}/stages_*.tsv'):
    i=int(re.search(r'stages_(\d+)',f).group(1)); acc={}
    for l in open(f):
        ns,cmd=l.rstrip('\n').split('\t',1); name='other'
        for k,v in STAGES:
            if k in cmd: name=v; break
        acc[name]=acc.get(name,0)+int(ns)/1e9
    per[i]=acc
names=sorted({n for a in per.values() for n in a}); out={'total_s':summ(T),'runs_s':T,'stages_s':{}}
for n in names: out['stages_s'][n]=summ([per[i].get(n,0.0) for i in sorted(per)])
json.dump(out,open(f'{d}/summary.json','w'),indent=1)
s=out['total_s']; print(f"TOTAL n={s['n']} median={s['median']:.2f}s mean={s['mean']:.2f} sd={s['sd']:.2f} min={s['min']:.2f} max={s['max']:.2f} CI95(median)=[{s['median_ci95'][0]:.2f},{s['median_ci95'][1]:.2f}]")
for n,v in sorted(out['stages_s'].items(),key=lambda kv:-kv[1]['median']): print(f"{n:16s} median={v['median']:7.3f}s sd={v['sd']:.3f}  ({100*v['median']/s['median']:.1f}%)")
print('run order totals:',' '.join(f'{t:.1f}' for _,t in tot))
