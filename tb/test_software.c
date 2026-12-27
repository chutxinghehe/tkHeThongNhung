#include "minmax.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static minmax_stats live,snap;
static unsigned reads,writes,snapshots;static int mutate;
void mock_write(uintptr_t a,uint32_t x){
 assert(a>=MINMAX_BASE);writes++;
 if(a==MINMAX_BASE+MM_CTRL){
  if(x&1u){memset(&live,0,sizeof live);memset(&snap,0,sizeof snap);}
  else if(x&2u){snap=live;snapshots++;}
 }else if(a==MINMAX_BASE+MM_DATA){
  if(!(live.status&1u) || x<live.min)live.min=x;
  if(!(live.status&1u) || x>live.max)live.max=x;
  uint64_t old=live.sum;live.sum+=x;live.count++;
  live.status|=1u;if(live.sum<old)live.status|=2u;if(!live.count)live.status|=4u;
 }else assert(0);
}
uint32_t mock_read(uintptr_t a){
 reads++;
 if(mutate){live.sum+=UINT32_MAX;live.count++;}
 switch(a-MINMAX_BASE){
 case MM_MIN:return snap.min;case MM_MAX:return snap.max;case MM_COUNT:return snap.count;
 case MM_SUM_LO:return (uint32_t)snap.sum;case MM_SUM_HI:return (uint32_t)(snap.sum>>32);
 case MM_SNAP_STATUS:return snap.status;default:assert(0);return 0;
 }
}
int main(void){
 uint32_t v=9;unsigned cases=0;
 struct {const char *s;int ok;uint32_t v;} tests[]={
 {"0",1,0},{"4294967295",1,UINT32_MAX},{"4294967296",0,0},
 {"0xFFFFFFFF",1,UINT32_MAX},{"0x100000000",0,0},{"-1",0,0},{"+1",0,0},
 {"",0,0},{"  ",0,0},{"0x",0,0},{"123x",0,0},{"12 13",0,0},
 {"  17\t",1,17},{"0X80",1,128},{"0xg",0,0},{"9999999999999999999999999999999999999999",0,0}};
 for(unsigned i=0;i<sizeof tests/sizeof *tests;i++){
  assert(parse_u32(tests[i].s,&v)==tests[i].ok);
  if(tests[i].ok){assert(v==tests[i].v);}
  cases++;
 }
 assert(!parse_u32(NULL,&v));assert(!parse_u32("1",NULL));cases+=2;
 assert(minmax_selftest(MINMAX_BASE));cases++;
 minmax_reset(MINMAX_BASE);minmax_push(MINMAX_BASE,UINT32_MAX);minmax_push(MINMAX_BASE,UINT32_MAX);
 mutate=1;minmax_stats s=minmax_read(MINMAX_BASE);mutate=0;
 assert(s.sum==UINT64_C(8589934590) && s.count==2);cases++;
 assert(snapshots>1024 && reads>6000 && writes>2000);
 printf("SOFTWARE_PASS cases=%u driver_reads=%u driver_writes=%u snapshots=%u (host mock, not FPGA)\n",cases,reads,writes,snapshots);
 return 0;
}
