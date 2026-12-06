#!/usr/bin/env python3
"""Independent exact-integer oracle for WAD-18/128 (int128, S=10^18). Written from the numerical contract, NOT from wad128.c.
Same contract as the 64-bit layer with MAX=2^127-1, MIN=-2^127:
  add/sub: exact integer; outside [MIN,MAX] -> ovf=1, saturate to sign(exact)*MAX.
  mul/div: exact rational A*B/S | A*S/B rounded half away from zero; |r|>MAX -> ovf=1, sign*MAX. x/0 -> ovf=1, (A<0?-MAX:+MAX).
Usage: oracle128_check.py <driver_binary> <seed> <n_random> [--report out.json]"""
import sys, subprocess, json, random, hashlib
from fractions import Fraction
S=10**18; MAX=2**127-1; MIN=-2**127; M64=2**64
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
def rnd128(rng):
    k=rng.randint(0,127); v=rng.getrandbits(k) if k else 0
    return max(MIN,min(MAX,-v if rng.random()<.5 else v))
def vectors(seed,nrand):
    rng=random.Random(seed); V=[]
    pw=[10**k for k in range(0,39)]
    base=[0,1,-1,2,-2,MAX,MAX-1,MIN,MIN+1,2**63,-2**63,2**63-1,-2**63+1,2**64,-2**64,2**64-1,2**64+1,2**126,-2**126,2**126-1,
          S,-S,S-1,S+1,-(S-1),-(S+1),S//2,-(S//2),MAX//2,MIN//2,MAX//S,-(MAX//S),MAX//S+1,-(MAX//S)-1]
    special=sorted(set(v for v in base+[x+d for x in pw for d in(-1,0,1)]+[-x for x in pw] if MIN<=v<=MAX))
    for op in 'ASMD':
        for a in special:
            for b in special: V.append(('special_x_special',op,a,b))
    for a in special:
        for b in (0,1,-1,2,-2): V.append(('zero_nearzero_div','D',a,b)); V.append(('zero_nearzero_mul','M',a,b))
    for _ in range(nrand//8):   # constructed ties; mul: a=(S/2)*odd, b odd -> a*b/S is a half-integer. div: b=2*S*u, a=u*(2n+1) -> a*S/b = (2n+1)/2.
        sg=lambda: 1 if rng.random()<.5 else -1
        a=sg()*(S//2)*(2*rng.randrange(0,2**60)+1); b=sg()*(2*rng.randrange(0,2**65)+1); V.append(('tie_mul','M',a,b))
        u=rng.randrange(1,2**60); n=rng.randrange(0,2**64); V.append(('tie_div','D',sg()*u*(2*n+1),sg()*2*S*u))
    for _ in range(nrand//4):
        for op in 'AS':
            a=rng.choice([MAX,MIN,MAX//2,MIN//2])+rng.randint(-10**6,10**6); b=rng.choice([MAX,MIN,MAX//2,MIN//2])+rng.randint(-10**6,10**6)
            V.append(('near_overflow',op,max(MIN,min(MAX,a)),max(MIN,min(MAX,b))))
        a=rng.randrange(MAX//S-10**6,MAX//S+10**6)*rng.choice([1,-1]); b=rng.randrange(S-10**3,S+10**3); V.append(('near_overflow','M',a*S//1 if abs(a*S)<=MAX else a,b))
        V.append(('near_overflow','D',rnd128(rng)//S,rng.randrange(1,2**64)*rng.choice([1,-1])))
    for _ in range(nrand//2):
        op=rng.choice('ASMD'); V.append(('random',op,rnd128(rng),rnd128(rng)))
    assert all(MIN<=a<=MAX and MIN<=b<=MAX for _,_,a,b in V), 'generator produced an out-of-range operand'
    return V
def h(x): return '%016x %016x'%((x>>64)&(M64-1),x&(M64-1))
def parse(hi,lo):
    v=(int(hi,16)<<64)|int(lo,16); return v-(1<<128) if v>=(1<<127) else v
def main():
    drv,seed,nr=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); rep=sys.argv[sys.argv.index('--report')+1] if '--report' in sys.argv else None
    V=vectors(seed,nr); inp=''.join('%s %s %s\n'%(op,h(a),h(b)) for _,op,a,b in V)
    out=subprocess.run([drv],input=inp,capture_output=True,text=True,check=True).stdout.strip().split('\n')
    assert len(out)==len(V)
    by={}; mism=[]; 
    for (cls,op,a,b),line in zip(V,out):
        hi,lo,f=line.split(); got=(parse(hi,lo),int(f)); want=oracle(op,a,b)
        k=cls+'|'+op; d=by.setdefault(k,{'n':0,'mismatch':0,'ovf_expected':0}); d['n']+=1; d['ovf_expected']+=want[1]
        if got!=want:
            d['mismatch']+=1; mism.append((cls,op,a,b,got,want))
    r={'seed':seed,'n_total':len(V),'n_mismatch':len(mism),'vectors_sha256':hashlib.sha256(inp.encode()).hexdigest(),
       'driver_output_sha256':hashlib.sha256(('\n'.join(out)+'\n').encode()).hexdigest(),'by_class_op':by,
       'first_mismatches':[{'class':c,'op':o,'a':str(a),'b':str(b),'got':[str(g[0]),g[1]],'want':[str(w[0]),w[1]]} for c,o,a,b,g,w in mism[:10]]}
    if rep: json.dump(r,open(rep,'w'),indent=1)
    print('total=%d mismatches=%d vectors_sha256=%s out_sha256=%s'%(len(V),len(mism),r['vectors_sha256'][:16],r['driver_output_sha256'][:16]))
    for k,v in sorted(by.items()):
        if v['mismatch']: print('  ',k,v)
    for m in r['first_mismatches'][:4]: print('  ',m)
    return 1 if mism else 0
sys.exit(main())
