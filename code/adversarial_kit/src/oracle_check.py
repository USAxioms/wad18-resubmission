#!/usr/bin/env python3
"""Independent exact-integer oracle for WAD-18 (int64, S=10^18). Written from the numerical contract, NOT from wad18.c.
Contract (symmetric saturation, round-half-away-from-zero on the exact rational result):
  exact(op) = A+B | A-B | A*B/S | A*S/B  as an exact rational (Python unbounded int / Fraction).
  r = round_half_away(exact); if |r| > INT64_MAX -> ovf=1, result = sign*INT64_MAX.
  div by zero -> ovf=1, result = (A<0 ? -MAX : +MAX).
  add/sub: exact integer; outside [INT64_MIN, INT64_MAX] -> ovf=1, saturate by sign of exact result.
Usage: oracle_check.py <driver_binary> <seed> <n_random> [--report out.json] [--vectors out.txt]"""
import sys, subprocess, json, random, hashlib
from fractions import Fraction
S=10**18; MAX=2**63-1; MIN=-2**63
def rha(fr):
    n,d=fr.numerator,fr.denominator; sgn=-1 if n<0 else 1; n=abs(n)
    q,r=divmod(n,d); q+= 1 if 2*r>=d else 0; return sgn*q
def oracle(op,a,b):
    if op in 'AS':
        e=a+b if op=='A' else a-b
        if e>MAX: return MAX,1
        if e<MIN: return -MAX,1
        return e,0
    if op=='D' and b==0: return (-MAX if a<0 else MAX),1
    e=Fraction(a*b,S) if op=='M' else Fraction(a*S,b)
    r=rha(e)
    if abs(r)>MAX: return (MAX if r>0 else -MAX),1
    return r,0
def s64(rng):
    k=rng.randint(0,63); v=rng.getrandbits(k) if k else 0
    return max(MIN,min(MAX,-v if rng.random()<.5 else v))
def vectors(seed,nrand):
    rng=random.Random(seed); V=[]
    pw=[10**k for k in range(0,19)]
    special=[0,1,-1,2,-2,MAX,MAX-1,MIN,MIN+1,S,-S,S-1,S+1,-(S-1),-(S+1),S//2,-(S//2),MAX//2,MIN//2]+[x+d for x in pw for d in(-1,0,1)]+[-x for x in pw]
    special=sorted(set(v for v in special if MIN<=v<=MAX))
    for op in 'ASMD':
        for a in special:
            for b in special: V.append(('special_x_special',op,a,b))
    for a in special:
        for b in (0,1,-1,2,-2): V.append(('zero_nearzero_div','D',a,b)); V.append(('zero_nearzero_mul','M',a,b))
    for _ in range(nrand//8):
        a=rng.choice([S//2,-(S//2),3*S//2,-(3*S//2)]); b=rng.randrange(-10**9,10**9)|1; V.append(('tie_mul','M',a,b))
        b=rng.choice([2*S,-2*S,4*S,-4*S]); a=rng.randrange(-10**12,10**12)|1; V.append(('tie_div','D',a,b))
    for _ in range(nrand//8):
        b=rng.randint(S-1000,S+1000); a=rng.randint(MAX-5000,MAX); V.append(('near_ovf_mul','M',a,b)); V.append(('near_ovf_mul','M',-a,b))
        a=rng.randint(MAX//2-1000,MAX//2+1000)
        V.append(('near_ovf_div','D',a,rng.randint(max(1,S//2-3),S//2+3)))
        V.append(('near_ovf_add',rng.choice('AS'),MAX-rng.randint(0,3),rng.randint(-3,3)))
    for _ in range(nrand):
        op=rng.choice('ASMD'); V.append(('random_bitlen',op,s64(rng),s64(rng)))
    return V
def main():
    drv,seed,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    rep=sys.argv[sys.argv.index('--report')+1] if '--report' in sys.argv else None
    vec=sys.argv[sys.argv.index('--vectors')+1] if '--vectors' in sys.argv else '/tmp/vectors.txt'
    V=vectors(seed,n)
    with open(vec,'w') as f:
        for c,op,a,b in V: f.write(f"{op} {a} {b}\n")
    out=subprocess.run([drv,vec],capture_output=True,text=True,check=True).stdout.split('\n')[:-1]
    assert len(out)==len(V),(len(out),len(V))
    tab={}; mism=[]
    for (c,op,a,b),line in zip(V,out):
        r,o=map(int,line.split()); er,eo=oracle(op,a,b)
        key=f"{c}|{op}"; t=tab.setdefault(key,{'n':0,'mismatch':0,'ovf_expected':0})
        t['n']+=1; t['ovf_expected']+=eo
        if (r,o)!=(er,eo):
            t['mismatch']+=1
            if len(mism)<50: mism.append({'class':c,'op':op,'a':a,'b':b,'driver':[r,o],'oracle':[er,eo]})
    tot=len(V); mm=sum(t['mismatch'] for t in tab.values())
    res={'seed':seed,'n_total':tot,'n_mismatch':mm,'vectors_sha256':hashlib.sha256(open(vec,'rb').read()).hexdigest(),
         'driver_output_sha256':hashlib.sha256(('\n'.join(out)+'\n').encode()).hexdigest(),'by_class_op':tab,'first_mismatches':mism}
    if rep: json.dump(res,open(rep,'w'),indent=1)
    print(f"total={tot} mismatches={mm} vectors_sha256={res['vectors_sha256'][:16]} out_sha256={res['driver_output_sha256'][:16]}")
    return 1 if mm else 0
sys.exit(main())
