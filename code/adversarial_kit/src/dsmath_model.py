#!/usr/bin/env python3
"""Model-based comparison with the ds-math WAD convention (dapphub/ds-math, math.sol): NOT an execution of the Solidity library.
Modeled from the published source:  wmul(x,y) = add(mul(x,y), WAD/2) / WAD ;  wdiv(x,y) = add(mul(x,WAD), y/2) / y ;  uint256 operands; mul/add overflow and
division by zero revert.  Compared with WAD-18 (64-bit driver) on the oracle vectors for multiplication and division.
(1) Non-negative operands: WAD-18 must equal the ds-math model unless WAD-18 saturates (width) or ds-math reverts (division by zero).
(2) HYPOTHETICAL naive signed port of the ds-math formula (int256, truncating division) vs the WAD-18 contract: shows why the contract states its rounding rule.
Usage: dsmath_model.py <driver> <vectors 'op a b'> <out.json>"""
import sys, json, subprocess
WAD=10**18; U256=2**256
drv,vecf,out=sys.argv[1:4]
V=[]; 
for ln in open(vecf):
    t=ln.split()
    if len(t)==3 and t[0] in 'MD': V.append((t[0],int(t[1]),int(t[2])))
res=subprocess.run([drv],input=''.join('%s %d %d\n'%v for v in V),capture_output=True,text=True,check=True).stdout.split('\n')
def ds(op,x,y):
    if op=='M':
        p=x*y
        if p>=U256 or p+WAD//2>=U256: return None
        return (p+WAD//2)//WAD
    if y==0: return None
    p=x*WAD
    if p>=U256 or p+y//2>=U256: return None
    return (p+y//2)//y
def tdiv(a,b): q=abs(a)//abs(b); return q if (a<0)==(b<0) else -q
def naive(op,x,y):
    if op=='M': return tdiv(x*y+WAD//2,WAD)
    if y==0: return None
    return tdiv(x*WAD+y//2,y)
C={k:{'compared':0,'equal':0,'mismatch':0,'wad_saturated':0,'ds_reverts':0} for k in ('M_nonneg','D_nonneg')}
N={k:{'compared':0,'equal':0,'mismatch':0} for k in ('M_signed_negative_result_or_operand','D_signed_negative_result_or_operand')}
MX=2**63-1
for (op,a,b),line in zip(V,res):
    g=tuple(int(t) for t in line.split())
    if a>=0 and b>=0:
        k=op+'_nonneg'; d=ds(op,a,b); C[k]['compared']+=1
        if d is None: C[k]['ds_reverts']+=1; continue
        if g[1]==1: C[k]['wad_saturated']+=1; assert d>MX or b==0; continue
        if g[0]==d: C[k]['equal']+=1
        else: C[k]['mismatch']+=1
    elif g[1]==0 and not (op=='D' and b==0):
        k=op+'_signed_negative_result_or_operand'; d=naive(op,a,b); N[k]['compared']+=1
        if d==g[0]: N[k]['equal']+=1
        else: N[k]['mismatch']+=1
json.dump({'nonnegative_vs_ds_math_model':C,'hypothetical_naive_signed_port_vs_wad18_contract':N},open(out,'w'),indent=1)
for k,v in C.items(): print('ds-math model vs WAD-18',k,v)
for k,v in N.items(): print('naive signed port vs WAD-18',k,v,'mismatch rate %.1f%%'%(100*v['mismatch']/max(1,v['compared'])))
