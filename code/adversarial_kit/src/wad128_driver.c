#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "wad128.h"
/* reads: op ahi alo bhi blo (hex, 16 digits each); prints: rhi rlo flag */
int main(void){
    char op; char s[4][32];
    while(scanf(" %c %31s %31s %31s %31s",&op,s[0],s[1],s[2],s[3])==5){
        w128 a,b,r; int f=0;
        a.hi=strtoull(s[0],0,16); a.lo=strtoull(s[1],0,16);
        b.hi=strtoull(s[2],0,16); b.lo=strtoull(s[3],0,16);
        switch(op){case 'A': r=w128_add_f(a,b,&f);break; case 'S': r=w128_sub_f(a,b,&f);break;
                   case 'M': r=w128_mul_f(a,b,&f);break; default: r=w128_div_f(a,b,&f);}
        printf("%016llx %016llx %d\n",(unsigned long long)r.hi,(unsigned long long)r.lo,f);
    }
    return 0; }
