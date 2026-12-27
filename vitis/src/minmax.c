#include "minmax.h"
#ifdef MINMAX_HOST_TEST
extern void mock_write(uintptr_t addr,uint32_t value);
extern uint32_t mock_read(uintptr_t addr);
#define WRITE mock_write
#define READ mock_read
#else
#include "xil_io.h"
#define WRITE Xil_Out32
#define READ Xil_In32
#endif
void minmax_reset(uintptr_t b){WRITE(b+MM_CTRL,1u);}
void minmax_push(uintptr_t b,uint32_t x){WRITE(b+MM_DATA,x);}
void minmax_snapshot(uintptr_t b){WRITE(b+MM_CTRL,2u);}
uint32_t minmax_read_min(uintptr_t b){return READ(b+MM_MIN);}
uint32_t minmax_read_max(uintptr_t b){return READ(b+MM_MAX);}
uint32_t minmax_read_count(uintptr_t b){return READ(b+MM_COUNT);}
uint64_t minmax_read_sum(uintptr_t b){
 uint32_t lo=READ(b+MM_SUM_LO),hi=READ(b+MM_SUM_HI);
 return ((uint64_t)hi<<32)|lo;
}
minmax_stats minmax_read(uintptr_t b){
 minmax_stats s;
 minmax_snapshot(b);
 s.min=minmax_read_min(b);s.max=minmax_read_max(b);s.sum=minmax_read_sum(b);
 s.count=minmax_read_count(b);s.status=READ(b+MM_SNAP_STATUS);
 return s;
}
static int eq(minmax_stats a,minmax_stats b){
 return a.min==b.min && a.max==b.max && a.sum==b.sum && a.count==b.count && a.status==b.status;
}
int minmax_selftest(uintptr_t b){
 static const uint32_t example[]={10,20,5,8,30};
 minmax_stats ref={0,0,0,0,0},s;
 uint32_t rng=51,x;unsigned i;int ok=1;
 minmax_reset(b);s=minmax_read(b);ok &= eq(s,ref);
 for(i=0;i<5;i++)minmax_push(b,example[i]);
 ref.min=5;ref.max=30;ref.sum=73;ref.count=5;ref.status=1;
 s=minmax_read(b);ok &= eq(s,ref);
 minmax_reset(b);ref.min=0;ref.max=0;ref.sum=0;ref.count=0;ref.status=0;
 for(i=0;i<1024;i++){
  rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;
  x=i==0?0:(i<4?UINT32_MAX:(i<8?7:rng));
  minmax_push(b,x);
  if(i==0 || x<ref.min)ref.min=x;
  if(i==0 || x>ref.max)ref.max=x;
  ref.sum+=x;ref.count++;ref.status=1;
  s=minmax_read(b);ok &= eq(s,ref);
 }
 minmax_reset(b);ref.min=0;ref.max=0;ref.sum=0;ref.count=0;ref.status=0;
 s=minmax_read(b);ok &= eq(s,ref);
 return ok;
}
