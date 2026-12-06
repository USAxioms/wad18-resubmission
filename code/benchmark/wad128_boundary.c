/* Boundary gate for the 128-bit layer: add/sub/mul/div vs independent exact references over the full cross product of a hand-built
 * boundary set (test-only). add/sub reference: compiler overflow builtins on native __int128 (exact result or overflow bit).
 * mul/div reference: schoolbook bignum on 32-bit limbs. Contract: exact result, rounded half away from zero (mul, div);
 * |r| > MAX128 saturates to sign*MAX128 with ovf=1; x/0 -> ovf=1, sign(x)*MAX128.
 * Added after the same defect class as wad_sub_f(a, INT64_MIN) was found in w128_sub_f(a, MIN128). */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "../core/wad128.h"
#if !defined(__SIZEOF_INT128__) || !defined(__GNUC__)
int main(void){ puts("BOUNDARY128 SKIPPED: no native __int128 / overflow builtins on this compiler"); return 0; }
#else
__extension__ typedef __int128 I;
__extension__ typedef unsigned __int128 U;
#define NL 9
static void bmul(const uint32_t*a,int na,const uint32_t*b,int nb,uint32_t*o){
    int i,j; for(i=0;i<na+nb;i++) o[i]=0;
    for(i=0;i<na;i++){ uint64_t c=0; for(j=0;j<nb;j++){ uint64_t t=(uint64_t)a[i]*b[j]+o[i+j]+c; o[i+j]=(uint32_t)t; c=t>>32; } o[i+nb]=(uint32_t)c; } }
static int bcmp32(const uint32_t*a,const uint32_t*b){ int i; for(i=NL-1;i>=0;i--){ if(a[i]!=b[i]) return a[i]<b[i]?-1:1; } return 0; }
static void bsub32(uint32_t*a,const uint32_t*b){ int i; uint64_t br=0; for(i=0;i<NL;i++){ uint64_t t=(uint64_t)a[i]-b[i]-br; a[i]=(uint32_t)t; br=(t>>63)&1u; } }
static void bshl1(uint32_t*a,uint32_t bit){ int i; uint32_t c=bit; for(i=0;i<NL;i++){ uint32_t n=a[i]>>31; a[i]=(a[i]<<1)|c; c=n; } }
static void bdivr(const uint32_t*n8,const uint32_t*d4,uint32_t*q){   /* q = round_half_up(n/d) */
    uint32_t r[NL]={0},d[NL]={0},r2[NL]; int i,k; for(k=0;k<4;k++) d[k]=d4[k]; for(k=0;k<8;k++) q[k]=0;
    for(i=255;i>=0;i--){ bshl1(r,(n8[i/32]>>(i%32))&1u); if(bcmp32(r,d)>=0){ bsub32(r,d); q[i/32]|=(1u<<(i%32)); } }
    memcpy(r2,r,sizeof r2); bshl1(r2,0);
    if(bcmp32(r2,d)>=0){ for(k=0;k<8;k++){ if(++q[k]!=0u) break; } } }
static void limbs(U m,uint32_t*l){ int i; for(i=0;i<4;i++) l[i]=(uint32_t)(m>>(32*i)); }
static U mag(I a){ return a<0 ? (U)0-(U)a : (U)a; }
static void muldiv(int is_mul,I a,I b,I *want,int *wovf){
    I MAXI=(I)(((U)1<<127)-1u); uint32_t la[4],lb[4],n[8],q[8],d[4],one[4]={0xA7640000u,0x0DE0B6B3u,0,0}; int neg=((a<0)!=(b<0)),i;
    *wovf=0;
    if(!is_mul && b==0){ *wovf=1; *want=a<0?-MAXI:MAXI; return; }
    limbs(mag(a),la); limbs(mag(b),lb);
    if(is_mul){ bmul(la,4,lb,4,n); bdivr(n,one,q); }
    else { for(i=0;i<8;i++) n[i]=0; bmul(la,4,one,2,n); n[6]=0; n[7]=0; for(i=0;i<4;i++) d[i]=lb[i]; bdivr(n,d,q); }
    if(q[4]|q[5]|q[6]|q[7]|(q[3]>>31)){ *wovf=1; *want=neg?-MAXI:MAXI; return; }
    { U m=((U)q[3]<<96)|((U)q[2]<<64)|((U)q[1]<<32)|q[0]; *want=neg?(I)((U)0-m):(I)m; } }
static void addsub(int sub,I a,I b,I *want,int *wovf){
    I MAXI=(I)(((U)1<<127)-1u), e; int o= sub? __builtin_sub_overflow(a,b,&e) : __builtin_add_overflow(a,b,&e);
    if(o){ *wovf=1; *want=a<0?-MAXI:MAXI; } else { *wovf=0; *want=e; } }
static w128 to_w(I v){ w128 r; r.hi=(uint64_t)((U)v>>64); r.lo=(uint64_t)(U)v; return r; }
int main(void){
    static I v[1024]; int nv=0,i,j,k; long n=0,mism=0,min_b=0; const char *ops="ASMD"; I MAXI=(I)(((U)1<<127)-1u), MINI=-MAXI-1;
    I base[]={0,1,-1,2,-2,MAXI,MAXI-1,MINI,MINI+1,(I)INT64_MAX,(I)INT64_MIN,(I)INT64_MAX+1,-((I)INT64_MAX+1)+1,((I)1)<<64,-(((I)1)<<64),(((I)1)<<64)-1,(((I)1)<<64)+1,
        ((I)1)<<126,-(((I)1)<<126),(((I)1)<<126)-1,(I)WAD_ONE,-(I)WAD_ONE,(I)WAD_ONE-1,(I)WAD_ONE+1,-((I)WAD_ONE-1),-((I)WAD_ONE+1),(I)WAD_ONE/2,-((I)WAD_ONE/2),MAXI/2,MINI/2,MAXI/WAD_ONE,-(MAXI/WAD_ONE),MAXI/WAD_ONE+1,-(MAXI/WAD_ONE)-1};
    I p10=1;
    for(i=0;i<(int)(sizeof base/sizeof base[0]);i++) v[nv++]=base[i];
    for(k=0;k<=38;k++){ for(j=-1;j<=1;j++) v[nv++]=p10+j; v[nv++]=-p10; if(k<38) p10*=10; }
    for(i=0;i<nv;i++) for(j=i+1;j<nv;j++) if(v[i]==v[j]){ v[j--]=v[--nv]; }   /* dedupe */
    for(k=0;k<4;k++) for(i=0;i<nv;i++) for(j=0;j<nv;j++){
        I a=v[i],b=v[j],want; int wo,o=0; w128 r,wr;
        if(ops[k]=='A'||ops[k]=='S') addsub(ops[k]=='S',a,b,&want,&wo); else muldiv(ops[k]=='M',a,b,&want,&wo);
        r= ops[k]=='A'?w128_add_f(to_w(a),to_w(b),&o): ops[k]=='S'?w128_sub_f(to_w(a),to_w(b),&o): ops[k]=='M'?w128_mul_f(to_w(a),to_w(b),&o): w128_div_f(to_w(a),to_w(b),&o);
        wr=to_w(want); n++; if(ops[k]=='S'&&b==MINI) min_b++;
        if(r.hi!=wr.hi||r.lo!=wr.lo||(o!=0)!=(wo!=0)){ mism++; if(mism<=5) printf("MISMATCH op=%c a=%016llx%016llx b=%016llx%016llx got=%016llx%016llx/%d want=%016llx%016llx/%d\n",ops[k],
            (unsigned long long)to_w(a).hi,(unsigned long long)to_w(a).lo,(unsigned long long)to_w(b).hi,(unsigned long long)to_w(b).lo,(unsigned long long)r.hi,(unsigned long long)r.lo,o,(unsigned long long)wr.hi,(unsigned long long)wr.lo,wo); } }
    printf("BOUNDARY128 set=%d cases=%ld sub_b_int128_min_cases=%ld mismatches=%ld %s\n",nv,n,min_b,mism,mism==0?"PASS":"FAIL");
    return mism!=0; }
#endif
