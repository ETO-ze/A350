/* Deterministic core. All timers are in 10 ms quanta. No implicit homing,
 * automatic restart, streaming of raw movements or software safety reset. */
#include "a350.h"
#include <math.h>
#include <string.h>
uint16_t rd16(const uint8_t *p){return (uint16_t)(p[0]+(p[1]<<8));}
uint32_t rd32(const uint8_t *p){return rd16(p)|((uint32_t)rd16(p+2)<<16);}
void wr16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
void wr32(uint8_t *p,uint32_t v){wr16(p,(uint16_t)v);wr16(p+2,(uint16_t)(v>>16));}
uint16_t check16(const uint8_t *p,unsigned n){
    uint16_t v=0xffff;
    while(n--){
        v^=(uint16_t)(*p++)<<8;
        for(unsigned j=0;j<8;j++)v=(uint16_t)((v&0x8000)?(v<<1)^0x1021:v<<1);
    }
    return v;
}
void begin(Control *c){
    memset(c,0,sizeof(*c));
    c->mode=site.active?IDLE:BENCH;
    plan_begin(c);
    if(!site.active)return;
    if(!site.tag||site.slow<2||site.slow>8){fail(c,E_CONFIG,0);return;}
    for(unsigned a=0;a<AXES;a++)
        if(!(fabsf(site.zero[a])<=6.29f&&fabsf(site.sign[a])==1.0f&&
            site.nm[a]>0&&site.nm[a]<axis_torque[a]&&site.amps[a]>0)){
            fail(c,E_CONFIG,a+1);return;
        }
}
void fail(Control *c,uint8_t code,uint8_t axis){
    if(c->mode==TRIPPED)return;
    c->origin=c->mode;
    c->stop_count=c->mode>=CONFIGURE&&c->mode<=HOLD?5:0;
    c->mode=TRIPPED;c->error=code;c->outputs=0;c->culprit=axis;c->ready=0;
    c->need_tx=c->expected=c->pending=0;
}
static bool valid_job(const int16_t *v,unsigned mask){
    if(mask<1||mask>3)return false;
    for(unsigned i=0;i<2;i++){
        int32_t x=v[3*i],y=v[3*i+1],r=v[3*i+2],a=v[6+2*i],b=v[7+2*i];
        if(r>800||r< -800||x>750||x< -750||y>750||y< -750||
           a>400||a< -400||b>400||b< -400)return false;
        /* Maximum movement of a corner = translation plus a conservative
           small-angle bound. Radius 50 / 41.24 mm. Round upward in microns. */
        int32_t radius=750-((r<0?-r:r)*(i?721:873)+999)/1000;
        if(x*x+y*y>radius*radius||a*a+b*b>400*400)return false;
        if(!(mask&(1u<<i))&&(x||y||r||a||b))return false;
    }
    return true;
}
static bool good(Inputs in){
    return in.good_echo&&in.good_power&&!in.user_stop&&neutral(&in);
}
void command(Control *c,const uint8_t *p){
    if(p[0]!=0xa5||p[1]!=0x35||p[2]!=1||rd16(p+38)!=check16(p,38)){
        c->rejects++;
        if(c->mode>=PHOTO&&c->mode<=HOLD)fail(c,E_CMD,0);
        return;
    }
    if(!site.active||c->mode==TRIPPED)return;
    unsigned op=p[3];uint32_t cookie=rd32(p+4);
    uint16_t seq=rd16(p+8),recipe=rd16(p+10);
    if(op==OP_STOP){fail(c,E_STOP,0);return;}
    if(!cookie||rd32(p+12)!=site.tag||rd16(p+36)){
        if(c->mode!=IDLE)fail(c,E_CMD,0);
        c->rejects++;return;
    }
    if(c->mode==IDLE){
        if(op!=OP_PHOTO||seq||!c->ready||!good(c->in)){c->rejects++;return;}
        c->mode=PHOTO;c->outputs=O_LAMP;c->received=c->ready=0;
        c->cookie=cookie;c->seq=seq;c->age=0;c->photo_age=0;return;
    }
    if(c->cookie!=cookie||seq!=(uint16_t)(c->seq+1)){fail(c,E_STALE,0);return;}
    c->seq=seq;c->age=0;
    if(op==OP_PING)return;
    if((op==OP_VERIFY||op==OP_DARK)&&c->mode==HOLD&&good(c->in)&&parked(c)){
        c->outputs=op==OP_VERIFY?O_LAMP:0;
        c->photo_age=0;return;
    }
    if(op!=OP_RUN||c->mode!=PHOTO||!c->ready||!good(c->in)||!parked(c)){
        fail(c,E_CMD,0);return;
    }
    for(unsigned k=0;k<10;k++)c->point[k]=(int16_t)rd16(p+16+k*2);
    if(!valid_job(c->point,recipe)){fail(c,E_RANGE,0);return;}
    c->recipe=(uint8_t)recipe;c->outputs=0;c->mode=CONFIGURE;c->ready=0;
    plan_begin(c);
}
void tick(Control *c,Inputs in){
    c->in=in;c->tick++;c->acked=c->received;
    if(c->mode==BENCH){c->ready=good(in);return;}
    if(c->mode==IDLE){
        if(good(in)){if(c->pre<100)c->pre++;}else c->pre=0;
        c->ready=c->pre>=40;
        return;
    }
    if(c->mode!=TRIPPED){
        if(in.user_stop)fail(c,E_STOP,0);
        else if(!in.good_power)fail(c,E_POWER,0);
        else if(!in.good_echo)fail(c,E_FIO,0);
        else if(!(in.di&D_OK))fail(c,E_PERMIT,0);
        else if(!(in.di&D_AIR))fail(c,E_AIR,0);
        else if(++c->age>18)fail(c,E_LINK,0);
        else if(c->expected&&c->received!=63){
            unsigned a=0;
            while(a<6&&(c->received&(1u<<a)))a++;
            fail(c,E_FEEDBACK,a+1);
        }else if(c->mode!=EXECUTE&&!neutral(&in))fail(c,E_INPUT,0);
        else if(c->mode==PHOTO){
            if(++c->photo_age>2000)fail(c,E_CAMERA,0);
            else c->ready=c->photo_age>=42&&c->received==63&&parked(c);
        }else if(c->mode==EXECUTE)plan_advance(c);
        else if(c->mode==HOLD&&c->outputs&&++c->photo_age>=400)c->outputs=0;
    }
    motors(c);
}
static int16_t scaled(float v){
    if(!isfinite(v))return 0;
    if(v>32767)return 32767;
    if(v< -32767)return -32767;
    return (int16_t)(v>=0?v+.5f:v-.5f);
}
void status(const Control *c,uint8_t *p){
    memset(p,0,RESPONSE);p[0]=0xa6;p[1]=0x35;p[2]=1;p[3]=c->mode;
    wr32(p+4,c->cookie);wr16(p+8,c->seq);p[10]=c->error;p[11]=c->culprit;
    wr32(p+12,site.tag);wr32(p+16,c->tick);p[20]=c->stage;p[21]=c->recipe;
    p[22]=c->in.fio;p[23]=c->in.di;p[24]=c->outputs;
    p[25]=(c->in.good_echo?1:0)|(c->in.good_power?2:0)|(c->ready?4:0)|
          (site.active?8:0)|(c->in.user_stop?16:0);
    p[26]=c->mode<=IDLE?c->received:c->acked;p[27]=c->origin;
    wr16(p+28,c->subtick);wr16(p+30,c->rejects);
    for(unsigned a=0;a<6;a++){
        wr16(p+32+a*2,(uint16_t)scaled(c->observed[a]*(site.active?100:10)));
        wr16(p+44+a*2,(uint16_t)scaled(c->q[a]*100));
        wr16(p+56+a*2,(uint16_t)scaled(c->torque[a]*100));
    }
    p[68]=c->config;
    for(unsigned a=0;a<6;a++)if(c->temp[a]/10>p[69])p[69]=c->temp[a]/10>255?255:(uint8_t)(c->temp[a]/10);
    wr16(p+70,check16(p,70));
}
