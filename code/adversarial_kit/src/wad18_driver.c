/* Test driver: reads "op a b" lines (op in A,S,M,D; a,b int64 decimal), prints "result ovf" per line.
 * Links against the capsule's core/wad18.c UNMODIFIED. Used under -O0, -O3, and ASan+UBSan. */
#include <stdio.h>
#include <stdlib.h>
#include "wad18.h"
int main(int argc,char**argv){
    FILE*f=argc>1?fopen(argv[1],"r"):stdin; char op; long long a,b;
    if(!f){ perror("open"); return 2; }
    while(fscanf(f," %c %lld %lld",&op,&a,&b)==3){
        int ovf=0; wad_t r=0;
        switch(op){case 'A':r=wad_add_f(a,b,&ovf);break;case 'S':r=wad_sub_f(a,b,&ovf);break;
                   case 'M':r=wad_mul_f(a,b,&ovf);break;case 'D':r=wad_div_f(a,b,&ovf);break;default:return 3;}
        printf("%lld %d\n",(long long)r,ovf);
    }
    return 0; }
