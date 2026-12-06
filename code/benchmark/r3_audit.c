/* R3 audit gate: r3_min_s / r3_design_damper_f vs an independent exact reference (test-only; the core never uses __int128).
 * Contract: r3_min_s(w) = smallest s >= 0 with s^2 >= 4*w*1e18, for every uint64 w (s = 0 iff w = 0).
 * Reference: ceil(sqrt(N)) by integer Newton iteration on unsigned __int128 (no bisection, shares nothing with r3.c).
 * Added after the independent oracle found r3_min_s wrong for w = 0 and for every w > 1/4 (bisection range capped at 1e18). */
#include <stdio.h>
#include <stdint.h>
#include "../breakthrough/r3.h"
#ifndef __SIZEOF_INT128__
int main(void){ puts("R3 AUDIT SKIPPED: no native __int128 on this compiler"); return 0; }
#else
__extension__ typedef unsigned __int128 U;
static uint64_t isqrt128(U n){            /* floor(sqrt(n)), n < 2^128 */
    U x,y; if(n==0) return 0; x=n; y=(x+1)/2; while(y<x){ x=y; y=(x+n/x)/2; } return (uint64_t)x; }
static uint64_t ref_min_s(uint64_t w){    /* ceil(sqrt(4*w*1e18)) */
    U N=(U)w*(U)4000000000000000000ULL; uint64_t f; if(N==0) return 0; f=isqrt128(N); return ((U)f*f==N)?f:f+1u; }
static long n=0,mism=0;
static void chk(uint64_t w){ uint64_t s=r3_min_s(w),e=ref_min_s(w); n++;
    if(s!=e||r3_pred_s(w,s)!=1){ mism++; if(mism<=5) printf("MISMATCH w=%llu got=%llu want=%llu\n",(unsigned long long)w,(unsigned long long)s,(unsigned long long)e); } }
static uint64_t st=0x9E3779B97F4A7C15ULL; static uint64_t r64(void){ st^=st<<13; st^=st>>7; st^=st<<17; return st; }
int main(void){
    uint64_t w,k; int i; long above=0,dn=0,dm=0; const uint64_t S=1000000000000000000ULL;
    for(w=0;w<=(1u<<20);w++) chk(w);                                   /* exhaustive small w */
    for(k=0;k<64;k++){ chk((1ULL<<k)-1u); chk(1ULL<<k); chk((1ULL<<k)+1u); }
    for(k=1;k<=1000000000000000000ULL;k*=10){ chk(k-1u); chk(k); chk(k+1u); if(k==S) break; }
    for(i=-4;i<=4;i++){ uint64_t d=(uint64_t)(int64_t)i; chk(S/4u+d); chk(S+d); chk((uint64_t)INT64_MAX+d); }   /* unsigned wrap is well defined */
    for(i=0;i<200000;i++){ uint64_t nn=1u+r64()%3037000500ULL; chk(nn*nn-1u); chk(nn*nn); chk(nn*nn+1u); }   /* 4wS is a perfect square iff w is */
    for(i=0;i<100000;i++){ w=S/4u+r64()%(S*2u); chk(w); above++; }       /* w from 1/4 up to ~2.25 */
    for(i=0;i<100000;i++){ int b=1+(int)(r64()%64); chk(r64()>>(64-b)); }
    /* design pipeline for w in (1/4,1): returned fields must be self-consistent and s must equal the reference */
    for(i=0;i<20000;i++){ wad_t m=(wad_t)S, kk=(wad_t)(S/4u+1u+r64()%(S*3u/4u-2u)), dt=(wad_t)S; int f=0; r3_design d=r3_design_damper_f(m,kk,dt,&f); dn++;
        if(d.s<0||(uint64_t)d.s!=ref_min_s((uint64_t)d.w)||!d.ok_feas||!d.ok_min||!d.ok_range||f){ dm++; if(dm<=5) printf("DESIGN MISMATCH k=%lld w=%lld s=%lld ok=%d%d%d f=%d\n",(long long)kk,(long long)d.w,(long long)d.s,d.ok_min,d.ok_feas,d.ok_range,f); } }
    { int f=0; r3_design d=r3_design_damper_f((wad_t)S,(wad_t)S,(wad_t)S,&f); dn++;     /* w=1.0: s=2e18, a=1e18 exactly: the ok_range upper bound */
      if(d.w!=(wad_t)S||d.s!=(wad_t)(2u*S)||d.a!=(wad_t)S||!d.ok_feas||!d.ok_min||!d.ok_range||f){ dm++; printf("DESIGN MISMATCH w=1.0\n"); } }
    { int f=0; r3_design d=r3_design_damper_f((wad_t)S,0,(wad_t)S,&f); dn++;            /* w=0: s=0 is minimal and feasible, a=0 is out of range */
      if(d.s!=0||!d.ok_feas||!d.ok_min||d.ok_range){ dm++; printf("DESIGN MISMATCH w=0\n"); } }
    printf("R3 AUDIT min_s cases=%ld (above_quarter=%ld) design cases=%ld mismatches=%ld design_mismatches=%ld %s\n",n,above,dn,mism,dm,(mism||dm)?"FAIL":"PASS");
    return (mism||dm)!=0; }
#endif
