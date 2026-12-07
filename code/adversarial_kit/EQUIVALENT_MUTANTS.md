# Mutants classed equivalent: executed

Both were argued equivalent in the source; here each was also executed against every 128-bit judge. Equivalence is argued by the proofs below; the survival of every judge is consistent with it but does not prove it.

| Mutant | Change | bignum oracle | int128 oracle | 128-bit boundary gate | 128-bit test | independent Python oracle (831,400 vectors) |
|---|---|---|---|---|---|---|
| E1_mul256_p1hi_p2hi_carry | `t=p1.hi; s=t+p2.hi; if(s<t)c2++;` -> `t=p1.hi; s=t+p2.hi;` | survived | survived | survived | survived | survived |
| E2_udiv_shift_carry | `if(carry||u128_cmp(r,d)>=0){` -> `if(u128_cmp(r,d)>=0){` | survived | survived | survived | survived | survived |

## Proof sketches

**E1 (carry of p1.hi + p2.hi in the 256-bit product).** Operands are magnitudes of at most 2^127, so each 64-bit-limb pair product p1 = a0*b1 and p2 = a1*b0 has one factor that is a high limb of at most 2^63 and the other below 2^64. Hence p < 2^63 * 2^64 = 2^127 and p.hi < 2^63, so p1.hi + p2.hi < 2^64 and no carry out is possible.

**E2 (shift-out bit in the 128-bit long division).** The divisor d is a magnitude of at most 2^127 and the running remainder satisfies r < d at the top of each iteration, so r <= 2^127 - 1 and r.hi <= 2^63 - 1. Therefore bit 63 of r.hi (the bit shifted out by the left shift) is 0 and `carry` is always 0.
