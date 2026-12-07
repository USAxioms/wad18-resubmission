#!/usr/bin/env python3
"""Independent exact division audit at the scale of the capsule's 11.9M-case comparison.
Reference: exact integer arithmetic in Python: round-half-away-from-zero of |A|*S/|B|, saturating to +-INT64_MAX with the flag; A/0 -> flag, sign(A)*MAX.
Classes (per chunk of n vectors, seed = base_seed + chunk): random bit length; operands near powers of 2 and 10; B a divisor of 10^18 (exact quotients);
B = 2*S*u with A = u*(2m+1) (exact ties); results near +-INT64_MAX.   Usage: division_independent.py <driver> <chunk> <n> <out.json>"""
import sys, json, random, subprocess, hashlib
S=10**18; MAX=2**63-1; MIN=-2**63
drv,chunk,n,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
rng=random.Random(20260602+chunk)
divs=[2**i*5**j for i in range(0,19) for j in range(0,19) if 2**i*5**j<=MAX and S%(2**i*5**j)==0]
near=[]
for k in range(1,64): near+= [2**k+d for d in (-3,-2,-1,0,1,2,3)]
for k in range(0,19): near+= [10**k+d for d in (-3,-2,-1,0,1,2,3)]
near=[x for x in near if 0<x<=MAX]
def sg(x): return -x if rng.random()<.5 else x
def clamp(x): return max(MIN,min(MAX,x))
def rb(): 
    k=rng.randint(1,63); return rng.getrandbits(k)
V=[]; cls=[]
q=n//5
for _ in range(q): V.append((clamp(sg(rb())),clamp(sg(rb())))); cls.append('random_bit_length')
for _ in range(q): V.append((clamp(sg(rb())),clamp(sg(rng.choice(near))))) ; cls.append('divisor_near_2k_10k')
for _ in range(q): V.append((clamp(sg(rb())),sg(rng.choice(divs)))); cls.append('divisor_of_10^18_exact')
for _ in range(q):
    u=rng.randint(1,4); m=rng.randrange(0,MAX//(2*u)); V.append((sg(u*(2*m+1)),sg(2*S*u))); cls.append('exact_tie')
for _ in range(n-4*q):
    b=sg(rng.randrange(1,MAX)); a=(MAX*abs(b))//S+rng.randint(-5,5); V.append((clamp(sg(max(a,0))),b)); cls.append('near_overflow_result')
assert all(MIN<=a<=MAX and MIN<=b<=MAX for a,b in V)
inp=''.join('D %d %d\n'%(a,b) for a,b in V)
res=subprocess.run([drv],input=inp,capture_output=True,text=True,check=True).stdout.split('\n')
by={}; mism=0; ties=0; ovf=0
def want(a,b):
    if b==0: return (MAX if a>=0 else -MAX),1
    nn=abs(a)*S; d=abs(b); q,r=divmod(nn,d); q+=1 if 2*r>=d else 0
    neg=(a<0)!=(b<0); v=-q if neg else q
    if abs(v)>MAX: return (-MAX if neg else MAX),1
    return v,0
for (a,b),c,line in zip(V,cls,res):
    g=tuple(int(x) for x in line.split()); w=want(a,b)
    d=by.setdefault(c,[0,0]); d[0]+=1
    if g!=w: d[1]+=1; mism+=1
    ovf+=w[1]
    nn=abs(a)*S; dd=abs(b)
    if dd and (2*(nn%dd))==dd: ties+=1
json.dump({'chunk':chunk,'n':len(V),'mismatches':mism,'exact_ties':ties,'overflow_expected':ovf,'by_class':by,'input_sha256':hashlib.sha256(inp.encode()).hexdigest()},open(out,'w'),indent=1)
print('chunk',chunk,'n',len(V),'mismatches',mism,'ties',ties,'ovf',ovf,{k:tuple(v) for k,v in by.items()})
