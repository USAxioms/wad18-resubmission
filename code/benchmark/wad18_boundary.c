/* Boundary gate: wad18 add/sub/mul/div vs an exact __int128 oracle over a hand-built boundary set (test-only; the core never uses __int128).
 * Contract: exact result, rounded half away from zero (mul, div); |r| > INT64_MAX saturates to sign*INT64_MAX with ovf=1; x/0 -> ovf=1, sign(x)*MAX.
 * Added after an independent oracle found wad_sub_f(a, INT64_MIN) returned +MAX/ovf=1 for a<0 (exact result is in range). */
#include <stdio.h>
#include <stdint.h>
#include "../core/wad18.h"
#ifndef __SIZEOF_INT128__
int main(void){ puts("BOUNDARY SKIPPED: no native __int128 on this compiler"); return 0; }
#else
__extension__ typedef __int128 I;
static const I MAXI=(I)INT64_MAX;
static I rha(I n,I d){ int neg=(n<0)!=(d<0); I an=n<0?-n:n, ad=d<0?-d:d; I q=an/ad, r=an%ad; if(r>=ad-r) q++; return neg?-q:q; }
static void expect(char op,int64_t a,int64_t b,int64_t *er,int *eo){
    I e; *eo=0;
    if(op=='A') e=(I)a+(I)b; else if(op=='S') e=(I)a-(I)b;
    else if(op=='M') e=rha((I)a*(I)b,(I)WAD_ONE);
    else { if(b==0){ *eo=1; *er=a<0?-INT64_MAX:INT64_MAX; return; } e=rha((I)a*(I)WAD_ONE,(I)b); }
    if(e>MAXI){ *eo=1; *er=INT64_MAX; } else if(e<-MAXI && !(op=='A'||op=='S')){ *eo=1; *er=-INT64_MAX; }
    else if(e<(I)INT64_MIN){ *eo=1; *er=-INT64_MAX; }
    else *er=(int64_t)e;
}
int main(void){
    static int64_t v[512]; int nv=0,i,j,k; long n=0,mism=0,min_b=0; const char *ops="ASMD";
    int64_t p10=1; int64_t base[]={0,1,-1,2,-2,INT64_MAX,INT64_MAX-1,INT64_MIN,INT64_MIN+1,(int64_t)WAD_ONE,-(int64_t)WAD_ONE,(int64_t)WAD_ONE-1,(int64_t)WAD_ONE+1,
        -((int64_t)WAD_ONE-1),-((int64_t)WAD_ONE+1),(int64_t)WAD_ONE/2,-((int64_t)WAD_ONE/2),INT64_MAX/2,INT64_MIN/2};
    for(i=0;i<(int)(sizeof base/sizeof base[0]);i++) v[nv++]=base[i];
    for(k=0;k<=18;k++){ for(j=-1;j<=1;j++){ v[nv++]=p10+j; } v[nv++]=-p10; if(k<18) p10*=10; }
    for(i=0;i<nv;i++){ for(j=i+1;j<nv;j++){ if(v[i]==v[j]){ v[j--]=v[--nv]; } } }   /* dedupe */
    for(k=0;k<4;k++) for(i=0;i<nv;i++) for(j=0;j<nv;j++){
        int64_t a=v[i],b=v[j],er,r; int eo,o=0;
        expect(ops[k],a,b,&er,&eo);
        r= ops[k]=='A'?wad_add_f(a,b,&o): ops[k]=='S'?wad_sub_f(a,b,&o): ops[k]=='M'?wad_mul_f(a,b,&o): wad_div_f(a,b,&o);
        n++; if(r!=er||(o!=0)!=(eo!=0)){ mism++; if(mism<=5) printf("MISMATCH op=%c a=%lld b=%lld got=%lld/%d want=%lld/%d\n",ops[k],(long long)a,(long long)b,(long long)r,o,(long long)er,eo); }
        if(ops[k]=='S'&&b==INT64_MIN) min_b++;
    }
    printf("BOUNDARY set=%d cases=%ld sub_b_int64_min_cases=%ld mismatches=%ld %s\n",nv,n,min_b,mism,mism==0?"PASS":"FAIL");
    return mism!=0;
}
#endif
