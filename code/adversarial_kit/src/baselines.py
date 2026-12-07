#!/usr/bin/env python3
"""Baseline comparison on the PRE-FIX sources: do standard tools find the three defects that the exact oracles found?
Tools: ASan+UBSan (recovery off), -ftrapv, gcc -fanalyzer, and -Wconversion -Wsign-conversion -Wshadow. Pre-fix = the three source files before this audit's fixes, vendored in adversarial_kit/prefix_sources (64-bit wad_sub_f without the INT64_MIN fix,
128-bit and R3 sources as in the 44-entry archive), placed over a copy of the current capsule.  Usage: baselines.py <code_dir> <kit_dir> <out.json>"""
import sys, os, re, subprocess, shutil, json
ORIG,K,OUT=sys.argv[1:4]; PF='/tmp/pf'; shutil.rmtree(PF,ignore_errors=True); shutil.copytree(ORIG,PF,ignore=shutil.ignore_patterns('build','adversarial_kit'))
for f in ('core/wad18.c','core/wad128.c','breakthrough/r3.c'): shutil.copy(K+'/prefix_sources/'+f,PF+'/'+f)
comp={'64-bit (wad_sub_f)':{'srcs':['adversarial_kit/src/wad18_driver.c','core/wad18.c'],'oracle':'oracle_check.py','args':['20260601','400000'],'files':['core/wad18.c']},
      '128-bit (w128_sub_f)':{'srcs':['adversarial_kit/src/wad128_driver.c','core/wad18.c','core/wad128.c'],'oracle':'oracle128_check.py','args':['20260601','400000'],'files':['core/wad128.c']},
      'R3 (r3_min_s)':{'srcs':['adversarial_kit/src/r3_driver.c','breakthrough/r3.c','core/wad18.c'],'oracle':'r3_oracle_check.py','args':['20260601','200000'],'files':['breakthrough/r3.c']}}
os.makedirs(PF+'/adversarial_kit/src',exist_ok=True)
for f in ('wad18_driver.c','wad128_driver.c','r3_driver.c'): shutil.copy(K+'/src/'+f,PF+'/adversarial_kit/src/'+f)
def build(srcs,flags,exe):
    return subprocess.run(['gcc','-std=c99']+flags+['-Icore','-Ibreakthrough']+srcs+['-o',exe],cwd=PF,capture_output=True,text=True)
def oracle(exe,c):
    r=subprocess.run(['python3',K+'/src/'+c['oracle'],exe]+c['args'],capture_output=True,text=True)
    m=re.search(r'total=(\d+) mismatches=(\d+)',r.stdout); return (int(m.group(1)),int(m.group(2))) if m else (None,r.stderr[-300:])
res={}
TOOLS={'ASan+UBSan (recover off)':['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all'],'-O0 -ftrapv':['-O0','-ftrapv'],'plain -O2 (reference run)':['-O2']}
for name,c in comp.items():
    res[name]={}
    for tn,fl in TOOLS.items():
        b=build(c['srcs'],fl,'/tmp/bl_exe')
        if b.returncode: res[name][tn]={'build':'failed'}; continue
        n,m=oracle('/tmp/bl_exe',c)
        res[name][tn]={'driver_ran_clean':isinstance(m,int),'vectors':n,'oracle_mismatches':m}
    # static analysis
    st={}
    for tn,fl in (('gcc -fanalyzer',['-fanalyzer','-O2','-Wall','-Wextra']),('-Wconversion -Wsign-conversion -Wshadow',['-O2','-Wconversion','-Wsign-conversion','-Wshadow'])):
        warns=0; where=[]
        for f in c['files']:
            r=subprocess.run(['gcc','-std=c99']+fl+['-Icore','-Ibreakthrough','-c',f,'-o','/tmp/bl.o'],cwd=PF,capture_output=True,text=True)
            for ln in r.stderr.split('\n'):
                m=re.match(r'(\S+?):(\d+):\d+: warning: (.*)',ln)
                if m: warns+=1; where.append((m.group(1),int(m.group(2)),m.group(3)[:80]))
        st[tn]={'warnings':warns,'locations':where[:12]}
    res[name]['static']=st
json.dump(res,open(OUT,'w'),indent=1)
for n,v in res.items():
    print(n)
    for tn in TOOLS: print('   %-28s %s'%(tn,v[tn]))
    for tn,x in v['static'].items(): print('   %-38s warnings=%d'%(tn,x['warnings']))
