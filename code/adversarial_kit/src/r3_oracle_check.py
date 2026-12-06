#!/usr/bin/env python3
"""Independent exact oracle for R3 (exact discrete critical damping over WAD-18), written from the R3 contract, NOT from r3.c.
Contract:  S=10^18.  For a plant with w = dt^2 k / m (WAD arithmetic), the design step needs
  s = r3_min_s(w) = the smallest integer s >= 0 with s^2 >= 4*w*S      (exact ceiling square root; s=0 iff w=0), for every w in [0, 2^64).
  Pipeline (m,k,dt > 0, all WAD): kom=div(k,m); dt2=mul(dt,dt); w=mul(dt2,kom); s=min_s(w); a=sub(s,w); c=div(mul(a,m),dt),
  with div/mul/sub the WAD-18 contract operations (round half away from zero, saturating to +-INT64_MAX with the flag).
  ok_feas = (s^2 >= 4wS); ok_min = (s==0 or (s-1)^2 < 4wS), i.e. s is minimal; ok_range = (a>0 and a<=S); ovf = OR of the operation flags.
Usage: r3_oracle_check.py <driver> <seed> <n_random> [--report out.json]"""
import sys, subprocess, json, random, hashlib
from math import isqrt
from fractions import Fraction
S=10**18; MAX=2**63-1; MIN=-2**63
def rha(fr):
    n,d=fr.numerator,fr.denominator; sg=-1 if n<0 else 1; n=abs(n); q,r=divmod(n,d); q+=1 if 2*r>=d else 0; return sg*q
def wop(op,a,b):
    if op in 'AS':
        e=a+b if op=='A' else a-b
        return (MAX,1) if e>MAX else ((-MAX,1) if e<MIN else (e,0))
    if op=='D' and b==0: return (-MAX if a<0 else MAX),1
    r=rha(Fraction(a*b,S) if op=='M' else Fraction(a*S,b))
    return ((MAX if r>0 else -MAX),1) if abs(r)>MAX else (r,0)
def min_s(w):
    N=4*w*S
    return 0 if N==0 else isqrt(N-1)+1
def design(m,k,dt):
    kom,o1=wop('D',k,m); dt2,o2=wop('M',dt,dt); w,o3=wop('M',dt2,kom); s=min_s(w)
    a,o4=wop('S',s,w) if s<=MAX else (None,1)
    am,o5=wop('M',a,m); c,o6=wop('D',am,dt); N=4*w*S; 
    return (w,s,a,c,int(s==0 or (s-1)*(s-1)<N),int(s*s>=N),int(a>0 and a<=S),int(any((o1,o2,o3,o4,o5,o6))))
def vectors(seed,nrand):
    rng=random.Random(seed); V=[]
    for w in range(0,2**20+1): V.append(('exhaustive_small_w',('M',w)))
    sp=set([0,1,2,3,MAX,MAX-1,2**63,2**64-1,2**64-2,S,S-1,S+1,S//4,S//4-1,S//4+1,S//4+2,S//4-2,S//2,3*S//4,2*S])
    for k in range(0,64): sp|={2**k-1,2**k,2**k+1}
    for k in range(0,20): sp|={10**k-1,10**k,10**k+1}
    for w in sorted(x for x in sp if 0<=x<2**64): V.append(('boundary_w',('M',w)))
    for _ in range(nrand//4):                       # perfect squares and neighbours: 4wS is a perfect square iff w is
        n=int(10**rng.uniform(0,9.48)); 
        for d in(-1,0,1):
            w=n*n+d
            if 0<=w<2**64: V.append(('square_neighbour_w',('M',w)))
    for _ in range(nrand//4):
        k=rng.randint(1,64); V.append(('random_w',('M',rng.getrandbits(k))))
    for _ in range(nrand//8):                       # around the 1/4 boundary and up to w ~ 1 and beyond
        V.append(('w_above_quarter',('M',rng.randrange(S//4-1000,S*2))))
    pos=sorted(x for x in ({1,2,3,10,S//1000,S//2,S,2*S,3*S//2,10*S,S//4,MAX,MAX-1,S+1,S-1}|{10**k for k in range(0,19)}) if 0<x<=MAX)
    for m in pos:
        for k in pos:
            for dt in pos: V.append(('design_special',('D',m,k,dt)))
    for _ in range(nrand//4):                       # typical small-w regime (dt=1e-3): the regime the capsule's own tests use
        V.append(('design_typical',('D',rng.randrange(S//10,9*S),rng.randrange(S//10,9*S),S//1000)))
    for _ in range(nrand//4):                       # w near 1/4: dt=1, k/m = 1/4 +- tiny
        m=rng.choice([S,2*S,4*S,S//2]); k=m//4+rng.randint(-3,3); V.append(('design_w_near_quarter',('D',m,max(k,1),S)))
    for _ in range(nrand//4):
        V.append(('design_w_0.25_to_1',('D',S,rng.randrange(S//4,S),S)))
    for _ in range(nrand//4):
        b=lambda: max(1,min(MAX,rng.getrandbits(rng.randint(1,63)))); V.append(('design_random',('D',b(),b(),b())))
    assert all(all(0<=x<(2**64 if v[1][0]=='M' else MAX+1) for x in v[1][1:]) for v in V), 'out-of-domain vector'
    return V
def main():
    drv,seed,nr=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); rep=sys.argv[sys.argv.index('--report')+1] if '--report' in sys.argv else None
    V=vectors(seed,nr); inp=''.join(' '.join(str(x) for x in v[1])+'\n' for v in V)
    out=subprocess.run([drv],input=inp,capture_output=True,text=True,check=True).stdout.strip().split('\n'); assert len(out)==len(V)
    by={}; bad=[]
    for (cls,v),line in zip(V,out):
        got=tuple(int(x) for x in line.split())
        if v[0]=='M': w=v[1]; s=min_s(w); want=(s,int(s*s>=4*w*S))
        else: want=design(*v[1:])
        d=by.setdefault(cls,{'n':0,'mismatch':0}); d['n']+=1
        if got!=want: d['mismatch']+=1; bad.append((cls,v,got,want))
    r={'seed':seed,'n_total':len(V),'n_mismatch':len(bad),'vectors_sha256':hashlib.sha256(inp.encode()).hexdigest(),
       'driver_output_sha256':hashlib.sha256(('\n'.join(out)+'\n').encode()).hexdigest(),'by_class':by,
       'first_mismatches':[{'class':c,'in':list(v),'got':list(g),'want':list(w)} for c,v,g,w in bad[:10]]}
    if rep: json.dump(r,open(rep,'w'),indent=1)
    print('total=%d mismatches=%d vectors_sha256=%s out_sha256=%s'%(len(V),len(bad),r['vectors_sha256'][:16],r['driver_output_sha256'][:16]))
    for k,v in sorted(by.items()): print('  %-24s n=%-8d mismatches=%d'%(k,v['n'],v['mismatch']))
    for m in r['first_mismatches'][:3]: print('  ',m)
    return 1 if bad else 0
sys.exit(main())
