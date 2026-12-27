/* RobStride private extended frames. No ID/baud/zero/flash programming and
 * no clear-fault requests exist in this controller. Only a matching response
 * on each physical bus completes the preceding 10-ms exchange. */
#include "a350.h"
#include <math.h>
#include <string.h>

const float axis_speed[6]={33,20,50,33,33,50};
const float axis_torque[6]={14,60,36,14,14,5.5f};
static const float cap[6]={0.73f,0.55f,0.64f,0.76f,0.82f,1.06f};
#define RAD 0.01745329252f
#define DEG 57.2957795131f
enum {GET=17,SET=18,ENABLE=3,STOP=4,INFO=2,FAULT=21};
enum {MODE=0x7005,TORQUE=0x700b,REF=0x7016,SPEED=0x7017,CURRENT=0x7018,
      POS=0x7019,BUS=0x701c,WATCHDOG=0x7028};
typedef struct {uint8_t op,mode;uint16_t reg;} Exchange;
static const Exchange configure[]={
    {STOP,0,0},{GET,0,POS},{GET,0,BUS},
    {SET,0,WATCHDOG},{SET,0,MODE},{SET,0,TORQUE},{SET,0,CURRENT},{SET,0,SPEED},
    {SET,0,REF},{GET,0,MODE},{GET,0,TORQUE},{GET,0,CURRENT},{GET,0,SPEED},
    {GET,0,POS},{ENABLE,2,0},{SET,2,SPEED},{SET,2,REF}
};
static float ref_rad(const Control *c,unsigned a){
    return site.zero[a]+site.sign[a]*c->q[a]*RAD;
}
static float param(const Control *c,unsigned a){
    switch(c->reg){
        case TORQUE:return site.nm[a];
        case CURRENT:return site.amps[a];
        case SPEED:return cap[a]/site.slow;
        case REF:return ref_rad(c,a);
        default:return 0;
    }
}
static uint32_t bits(float x){
    uint32_t n;memcpy(&n,&x,sizeof(n));return n;
}
static float real(uint32_t n){
    float f;memcpy(&f,&n,sizeof(f));return f;
}
static float decode(const uint8_t *p,float scale){
    unsigned raw=((uint16_t)p[0]<<8)|p[1];
    return (raw*(2.0f/65535.0f)-1)*scale;
}
void request_frame(const Control *c,unsigned a,Frame *tx){
    memset(tx,0,sizeof(*tx));
    if(a>=6||!c->need_tx)return;
    tx->id=((uint32_t)c->pending<<24)|(HOST_ID<<8)|(a+1);
    if(c->pending==GET||c->pending==SET)wr16(tx->data,c->reg);
    if(c->pending!=SET)return;
    uint32_t n=c->reg==MODE?5:c->reg==WATCHDOG?2000:bits(param(c,a));
    wr32(tx->data+4,n);
}
static float joint(float raw,unsigned a){
    return (raw-site.zero[a])*site.sign[a]*DEG;
}
static void got_read(Control *c,const Frame *f,unsigned a){
    const uint8_t *p=f->data;
    unsigned i=a+1;
    if(((f->id>>16)&255)||rd16(p)!=c->reg||rd16(p+2)){
        fail(c,E_REPLY,i);return;
    }
    float v=real(rd32(p+4));
    if(c->reg==MODE){
        if(p[4]!=5)fail(c,E_CONFIG,i);
    }else if(c->reg==POS){
        if(!(fabsf(v)<12.0f)){fail(c,E_POSITION,i);return;}
        c->observed[a]=joint(v,a);
        if(!(fabsf(c->observed[a]-c->q[a])<.075f))fail(c,E_POSITION,i);
    }else if(c->reg==BUS){
        if(!(v>44&&v<51))fail(c,E_POWER,i);
    }else if(!(fabsf(v-param(c,a))<.001f))fail(c,E_CONFIG,i);
}

void feedback(Control *c,unsigned bus,const Frame *rx){
    if(c->mode==TRIPPED)return;
    unsigned id=rx->id;
    unsigned addr=(id>>8)&255,type=id>>24;
    if(c->mode==BENCH||c->mode==IDLE){
        /* Passive observation only. Never treat unsolicited frames as
           acknowledgement of the next request. */
        if(type==INFO&&addr>=1&&addr<=6&&bus==(addr-1)/3){
            unsigned a=addr-1;
            float pos=decode(rx->data,12.57f);
            c->observed[a]=site.active?joint(pos,a):pos*DEG;
            c->speed[a]=decode(rx->data+2,axis_speed[a]);
            c->torque[a]=decode(rx->data+4,axis_torque[a]);
            c->temp[a]=(uint16_t)(rx->data[6]*256+rx->data[7]);
            c->received|=1u<<a;
        }
        return;
    }
    if((id&255)!=HOST_ID||addr<1||addr>6||bus!=(addr-1)/3){
        fail(c,E_CAN,0);return;
    }
    unsigned a=addr-1;
    if(type==FAULT){fail(c,E_DRIVE,addr);return;}
    if(type!=c->expected||(c->received&(1u<<a))){fail(c,E_REPLY,addr);return;}
    c->received|=1u<<a;
    if(type==GET){
        got_read(c,rx,a);return;
    }
    if(((id>>16)&63)||((id>>22)&3)!=c->expect_mode){fail(c,E_DRIVE,addr);return;}
    float pos=decode(rx->data,12.57f);
    c->observed[a]=joint(pos,a);
    c->speed[a]=decode(rx->data+2,axis_speed[a])*site.sign[a];
    c->torque[a]=decode(rx->data+4,axis_torque[a])*site.sign[a];
    c->temp[a]=(uint16_t)(rx->data[6]*256+rx->data[7]);
    if(c->temp[a]>=750){fail(c,E_HEAT,addr);return;}
    if(fabsf(c->speed[a])>cap[a]/site.slow+.080f){fail(c,E_RATE,addr);return;}
    if(fabsf(c->torque[a])>site.nm[a]+.035f){fail(c,E_TORQUE,addr);return;}
    float tolerance=c->mode==EXECUTE?.65f:.12f;
    if(!(fabsf(c->observed[a]-c->q[a])<tolerance))fail(c,E_TRACK,addr);
}

void motors(Control *c){
    c->need_tx=0;
    if(!site.active)return;
    Exchange x={0,0,0};
    switch(c->mode){
        case PHOTO:x=(Exchange){GET,0,POS};break;
        case CONFIGURE:
            if(c->config<sizeof(configure)/sizeof(configure[0])){
                x=configure[c->config++];
                break;
            }
            c->mode=EXECUTE;
            /* fall through */
        case EXECUTE:case HOLD:x=(Exchange){SET,2,REF};break;
        case TRIPPED:
            if(c->stop_count){
                x=(Exchange){STOP,0,0};
                c->stop_count--;
            }
            break;
        default:break;
    }
    if(x.op){
        c->need_tx=1;c->pending=x.op;c->expect_mode=x.mode;c->reg=x.reg;
        c->expected=x.op==GET?GET:INFO;
        c->received=0;
    }
}
