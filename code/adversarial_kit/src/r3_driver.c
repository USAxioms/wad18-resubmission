/* Thin driver for the R3 audit. Reads: "M w" (r3_min_s) or "D m k dt" (r3_design_damper_f). Prints results; shares no code with the oracle. */
#include <stdio.h>
#include <stdlib.h>
#include "r3.h"
int main(void){
    char op; char a[40],b[40],c[40];
    while(scanf(" %c",&op)==1){
        if(op=='M'){ unsigned long long w,s; if(scanf("%39s",a)!=1) return 2; w=strtoull(a,0,10); s=r3_min_s(w);
            printf("%llu %d\n",s,r3_pred_s(w,s)); }
        else { long long m,k,dt; int f=0; r3_design d; if(scanf("%39s %39s %39s",a,b,c)!=3) return 2;
            m=strtoll(a,0,10); k=strtoll(b,0,10); dt=strtoll(c,0,10); d=r3_design_damper_f(m,k,dt,&f);
            printf("%lld %lld %lld %lld %d %d %d %d\n",(long long)d.w,(long long)d.s,(long long)d.a,(long long)d.c,d.ok_min,d.ok_feas,d.ok_range,f); } }
    return 0; }
