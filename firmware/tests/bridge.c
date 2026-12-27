/* ABI used only by the Python plant. Exercise the same command, drive and FSM
   code as the board. No simulation hooks are compiled into the board target. */
#include "a350.h"
#if defined(_WIN32)
#define API __declspec(dllexport)
#else
#define API
#endif
static Control c;
API void start(void){begin(&c);}
API void cmd(const uint8_t *s){command(&c,s);}
API void step(uint8_t f,uint8_t d,uint8_t flags){
    tick(&c,(Inputs){f,d,flags&1,(flags>>1)&1,(flags>>2)&1});
}
API void info(uint8_t *s){status(&c,s);}
API void read_request(unsigned a,Frame *o){request_frame(&c,a,o);}
API void reply(unsigned b,const Frame *f){feedback(&c,b,f);}
API int current(void){return c.mode;}
API int point(unsigned recipe,unsigned stage,float u,const int16_t *v,float *q){
    Control temp={0};temp.recipe=(uint8_t)recipe;
    for(unsigned i=0;i<10;i++)temp.point[i]=v[i];
    return target(&temp,stage,u,q);
}
