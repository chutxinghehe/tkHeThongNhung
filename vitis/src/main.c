#include "minmax.h"
#include "xil_printf.h"
#include "xil_io.h"
#include "xparameters.h"
#include <string.h>
/* xil_printf does not portably support %llu: print uint64_t explicitly. */
static void print_u64(uint64_t x){
 char b[21];unsigned n=0;
 do{b[n++]=(char)('0'+x%10u);x/=10u;}while(x);
 while(n)outbyte(b[--n]);
}
static void show(void){
 minmax_stats s=minmax_read(MINMAX_BASE);
 xil_printf("MIN=");print_u64(s.min);xil_printf(" MAX=");print_u64(s.max);
 xil_printf(" SUM=");print_u64(s.sum);xil_printf(" COUNT=");print_u64(s.count);
 xil_printf(" VALID=%d SUM_OVF=%d COUNT_OVF=%d\r\n",s.status&1u,(s.status>>1)&1u,(s.status>>2)&1u);
}
static void help(void){xil_printf("add <uint32 decimal or 0xHEX> | show | clear | test | help\r\n");}
static void command(char *line){
 uint32_t value;
 size_t n=strlen(line);
 while(n && (line[n-1]==' ' || line[n-1]=='\t'))line[--n]=0;
 while(*line==' ' || *line=='\t')line++;
 if(!*line)return;
 if(!strcmp(line,"help"))help();
 else if(!strcmp(line,"show"))show();
 else if(!strcmp(line,"clear")){minmax_reset(MINMAX_BASE);xil_printf("CLEARED\r\n");show();}
 else if(!strcmp(line,"test")){
  xil_printf("SELFTEST %s (statistics cleared)\r\n",minmax_selftest(MINMAX_BASE)?"PASS":"FAIL");
 }
 else if(!strncmp(line,"add ",4) && parse_u32(line+4,&value)){minmax_push(MINMAX_BASE,value);show();}
 else xil_printf("ERROR: invalid command/value; uint32 range 0..4294967295\r\n");
}
int main(void){
 char line[80];unsigned n=0;int c,discard=0,last_cr=0;
 xil_printf("\r\nMINMAX_IP - Arty A7-35T - 115200 8N1\r\n");
 if(Xil_In32(MINMAX_BASE+MM_ID)!=MINMAX_ID){xil_printf("ERROR: IP identity mismatch\r\n");return 1;}
 minmax_reset(MINMAX_BASE);help();xil_printf("> ");
 for(;;){
  c=(unsigned char)inbyte();
  if(c=='\n' && last_cr){last_cr=0;continue;}
  last_cr=(c=='\r');
  if(c=='\r' || c=='\n'){
   xil_printf("\r\n");line[n]=0;
   if(discard)xil_printf("ERROR: line too long; entire line ignored\r\n");else command(line);
   n=0;discard=0;xil_printf("> ");
  }else if(!discard && (c==8 || c==127)){
   if(n){n--;xil_printf("\b \b");}
  }else if(c>=32 && c<=126){
   if(n<sizeof(line)-1 && !discard){line[n++]=(char)c;outbyte((char)c);}else discard=1;
  }
 }
}
