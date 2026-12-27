#include "minmax.h"
int parse_u32(const char *p,uint32_t *value){
 uint32_t v=0,d,base=10;unsigned digits=0;
 if(!p || !value)return 0;
 while(*p==' ' || *p=='\t')p++;
 if(p[0]=='0' && (p[1]=='x' || p[1]=='X')){base=16;p+=2;}
 while(*p){
  if(*p>='0' && *p<='9')d=(uint32_t)(*p-'0');
  else if(*p>='a' && *p<='f')d=(uint32_t)(*p-'a'+10);
  else if(*p>='A' && *p<='F')d=(uint32_t)(*p-'A'+10);
  else break;
  if(d>=base || v>(UINT32_MAX-d)/base)return 0;
  v=v*base+d;p++;digits++;
 }
 while(*p==' ' || *p=='\t')p++;
 if(*p || !digits)return 0;
 *value=v;return 1;
}
