/* One interval summary per 40 ms, by axis. All time stamps are for CPU
 * observation of the CAN FIFO, never for the motor's time of acquisition.
 * Counts and extrema reset on emission, even when the next interval is empty. */
#include "trace.h"
#include <string.h>
enum {HEADER=34, STRIDE=36};
_Static_assert(HEADER+STRIDE*AXES+2==TRACE_LEN,"trace wire format");
_Static_assert(TRACE_LEN<256,"serial cursor width");

enum {FORMAT,OTHER,ADDRESS,WRONG_BUS,HOST,REASONS};
typedef struct {
    uint32_t first,last,gap;
    uint16_t lo,hi,hot;
    uint8_t info,automatic,alarm,flags,modes,type,status;
    uint8_t value[8],fault[8];
} Interval;
static Interval span[AXES];
static uint8_t rejected[2][REASONS];
static uint32_t boundary;
static uint16_t missed;
static void inc(uint8_t *x){if(*x<255)(*x)++;}
static uint16_t sat(uint32_t n){return n>65535?65535:(uint16_t)n;}
static uint16_t be16(const uint8_t *p){return (uint16_t)((p[0]<<8)|p[1]);}
void trace_late(void){if(missed<65535)missed++;}
void trace_bad_frame(unsigned bus){if(bus<2)inc(&rejected[bus][FORMAT]);}

void trace_rx(unsigned bus,const Frame *f,uint32_t now){
    if(bus>=2)return;
    unsigned type=f->id>>24,a=(f->id>>8)&255;
    uint8_t *stats=rejected[bus];
    if(type!=2&&type!=24&&type!=21){inc(stats+OTHER);return;}
    if(a==0||a>AXES){inc(stats+ADDRESS);return;}
    if((a-1)/3!=bus){inc(stats+WRONG_BUS);return;}
    if((f->id&255)!=HOST_ID){inc(stats+HOST);return;}
    Interval *r=&span[a-1];
    if(type==21){
        inc(&r->alarm);
        for(unsigned i=0;i<8;i++)r->fault[i]|=f->data[i];
        return;
    }
    uint8_t status=(uint8_t)(f->id>>16);
    uint16_t torque=be16(f->data+4),temp=be16(f->data+6);
    if(!r->type){
        r->first=now;
        r->lo=r->hi=torque;
    }else{
        uint32_t gap=now-r->last;
        if(gap>r->gap)r->gap=gap;
        if(torque<r->lo)r->lo=torque;
        if(torque>r->hi)r->hi=torque;
    }
    r->last=now;
    inc(type==2?&r->info:&r->automatic);
    r->type=(uint8_t)type;
    r->status=status;r->flags|=status&63u;
    r->modes|=1u<<(status>>6);
    memcpy(r->value,f->data,8);
    if(temp>r->hot)r->hot=temp;
}
void trace_report(const Control *c,uint8_t *p,uint32_t now,bool can_up){
    memset(p,0,TRACE_LEN);
    p[0]=0xa6;p[1]=0x35;p[2]=2;p[3]=TRACE_LEN;
    wr32(p+4,c->tick);wr32(p+8,now);
    p[12]=c->in.fio;p[13]=c->in.di;
    p[14]=c->in.good_echo|(c->in.good_power<<1)|(c->in.user_stop<<2)|(can_up<<3);
    p[15]=c->error;
    memcpy(p+16,rejected,sizeof(rejected));
    wr32(p+26,now-boundary);wr16(p+30,missed);boundary=now;
    for(unsigned a=0;a<AXES;a++){
        const Interval *r=&span[a];
        uint8_t *q=p+HEADER+a*STRIDE;
        q[0]=r->info;q[1]=r->automatic;q[2]=r->alarm;
        if(r->alarm)p[33]|=1u<<a;
        memcpy(q+26,r->fault,8);
        if(!r->type)continue;
        p[32]|=1u<<a;
        q[3]=r->flags;q[4]=r->modes;q[5]=r->type;q[6]=r->status;
        memcpy(q+8,r->value,8);
        wr16(q+16,sat(now-r->first));wr16(q+18,sat(now-r->last));
        wr16(q+20,r->hot);wr16(q+22,r->lo);wr16(q+24,r->hi);
        wr16(q+34,sat(r->gap));
    }
    memset(span,0,sizeof(span));memset(rejected,0,sizeof(rejected));
    wr16(p+TRACE_LEN-2,check16(p,TRACE_LEN-2));
}
