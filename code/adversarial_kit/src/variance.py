#!/usr/bin/env python3
"""Run-to-run variance analysis of the 30 timing runs: which stage explains the variance of the total, and is there a drift across runs?
Decomposition: Var(T) = sum_i Cov(S_i, T) (T ~ sum of stage times + unattributed), so share_i = Cov(S_i,T)/Var(T).  Usage: variance.py <timing_dir> <out.json>"""
import sys, re, glob, json, statistics as st
d,out=sys.argv[1:3]; sys.argv=['x',d]
src=open(__file__.replace('variance.py','aggregate_timing.py')).read().split('per={}')[0]; g={}; exec(src,g)
STAGES=g['STAGES']; T=g['T']
per={}
for f in glob.glob(f'{d}/stages_*.tsv'):
    i=int(re.search(r'stages_(\d+)',f).group(1)); acc={}
    for l in open(f):
        ns,cmd=l.rstrip('\n').split('\t',1); name='other'
        for k,v in STAGES:
            if k in cmd: name=v; break
        acc[name]=acc.get(name,0)+int(ns)/1e9
    per[i]=acc
idx=sorted(per); names=sorted({n for a in per.values() for n in a})
def cov(x,y): mx,my=st.mean(x),st.mean(y); return sum((a-mx)*(b-my) for a,b in zip(x,y))/(len(x)-1)
vT=st.variance(T); rows=[]
for n in names:
    s=[per[i].get(n,0.0) for i in idx]; rows.append({'stage':n,'median_s':st.median(s),'sd_s':st.stdev(s),'cov_share_of_total_variance':cov(s,T)/vT})
rows.sort(key=lambda r:-abs(r['cov_share_of_total_variance']))
# drift: least-squares slope of total vs run index
x=list(range(1,len(T)+1)); mx=st.mean(x); my=st.mean(T); slope=sum((a-mx)*(b-my) for a,b in zip(x,T))/sum((a-mx)**2 for a in x)
r=cov(x,T)/(st.stdev(x)*st.stdev(T))
# outlier
mean=st.mean(T); sd=st.stdev(T); outl=[(i+1,round(t,2)) for i,t in enumerate(T) if abs(t-mean)>2*sd]
# without the largest run
T2=sorted(T)[:-1]
res={'n':len(T),'total_sd_s':sd,'total_cv_pct':100*sd/mean,'drift_slope_s_per_run':slope,'drift_pearson_r':r,'runs_beyond_2sd':outl,'sd_without_max_run_s':st.stdev(T2),'stages_ranked_by_variance_share':rows[:8]}
json.dump(res,open(out,'w'),indent=1)
print('n=%d SD=%.3f s CV=%.2f%%  drift slope=%.4f s/run (r=%.2f)  runs beyond 2 SD: %s  SD without max run=%.3f'%(len(T),sd,100*sd/mean,slope,r,outl,st.stdev(T2)))
for q in rows[:6]: print('  %-16s median=%.2fs sd=%.3fs  variance share=%.1f%%'%(q['stage'],q['median_s'],q['sd_s'],100*q['cov_share_of_total_variance']))
