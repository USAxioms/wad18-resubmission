#!/usr/bin/env python3
"""Structured coverage of the 64-bit oracle vector set: counts per operation of sign combinations, exact powers of ten, extreme operands,
overflow-flag expectations, exact rounding ties, results that round to zero (underflow), and division by zero. Uses the contract (Eq. 1).
Usage: structured_coverage.py <vectors_file 'op a b' lines> <out.json>"""
import sys, json
from fractions import Fraction
S=10**18; MAX=2**63-1; MIN=-2**63
P10={10**k for k in range(0,19)}
def exact(op,a,b):
    if op=='A': return Fraction(a+b)
    if op=='S': return Fraction(a-b)
    if op=='M': return Fraction(a*b,S)
    return None if b==0 else Fraction(a*S,b)
def sat(op,a,b):
    e=exact(op,a,b)
    if e is None: return True
    n,d=e.numerator,e.denominator; q,r=divmod(abs(n),d); q+=1 if 2*r>=d else 0
    r_=(1 if n>=0 else -1)*q
    return not (MIN<=r_<=MAX) if op in 'AS' else abs(r_)>MAX
def sgn(x): return '0' if x==0 else ('+' if x>0 else '-')
C={}
def bump(op,k): C.setdefault(op,{}); C[op][k]=C[op].get(k,0)+1
for ln in open(sys.argv[1]):
    t=ln.split()
    if len(t)!=3: continue
    op=t[0]; a=int(t[1]); b=int(t[2]); bump(op,'total')
    bump(op,'signs '+sgn(a)+sgn(b))
    if abs(a) in P10 or abs(b) in P10: bump(op,'operand is +-10^k (k<=18)')
    if a in(MIN,MAX) or b in(MIN,MAX): bump(op,'operand is INT64_MIN or INT64_MAX')
    if b==MIN: bump(op,'B is INT64_MIN')
    e=exact(op,a,b)
    if sat(op,a,b): bump(op,'overflow flag expected')
    if op in 'MD' and e is not None:
        if e.denominator==2: bump(op,'exact rounding tie (x.5)')
        if e!=0 and abs(e)<Fraction(1,2): bump(op,'rounds to zero (underflow), no flag')
    if op=='D' and b==0: bump(op,'division by zero')
json.dump(C,open(sys.argv[2],'w'),indent=1)
names=sorted({k for v in C.values() for k in v}, key=lambda k:(k!='total',k))
print('%-42s'%'class',*['%9s'%{'A':'add','S':'sub','M':'mul','D':'div'}[o] for o in 'ASMD'])
for k in names: print('%-42s'%k,*['%9s'%('{:,}'.format(C.get(o,{}).get(k,0))) for o in 'ASMD'])
