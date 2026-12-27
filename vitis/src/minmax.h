#ifndef MINMAX_H
#define MINMAX_H
#include <stdint.h>
#include <stddef.h>
enum {
 MM_CTRL=0x00, MM_STATUS=0x04, MM_DATA=0x08,
 MM_MIN=0x10, MM_MAX=0x14, MM_SUM_LO=0x18, MM_SUM_HI=0x1c,
 MM_COUNT=0x20, MM_SNAP_STATUS=0x24, MM_ID=0x28
};
#define MINMAX_BASE ((uintptr_t)0x44A00000u)
#define MINMAX_ID 0x4d4d0100u
typedef struct {uint32_t min,max,count,status; uint64_t sum;} minmax_stats;
void minmax_reset(uintptr_t base);
void minmax_push(uintptr_t base,uint32_t value);
void minmax_snapshot(uintptr_t base);
uint32_t minmax_read_min(uintptr_t base);
uint32_t minmax_read_max(uintptr_t base);
uint64_t minmax_read_sum(uintptr_t base);
uint32_t minmax_read_count(uintptr_t base);
minmax_stats minmax_read(uintptr_t base);
int minmax_selftest(uintptr_t base);
int parse_u32(const char *text,uint32_t *value);
#endif
