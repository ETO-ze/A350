#include "a350.h"
#include "recipe.h"
#include <math.h>

#define DEG 57.2957795131f
#define RAD 0.01745329252f

unsigned count(const Control *c){
    return (c->recipe>=1&&c->recipe<=3)?lengths[c->recipe-1]:0;
}
const Motion *motion(const Control *c){
    return c->stage<count(c)?&programs[c->recipe-1][c->stage]:NULL;
}
void plan_begin(Control *c){
    for(unsigned i=0;i<6;i++){c->q[i]=park_deg[i]; c->prev_dq[i]=0;}
    c->subtick=c->wait=c->stage=c->stable=c->settled=c->stand_changed=0;
}
bool parked(const Control *c){
    for(unsigned i=0;i<6;i++){
        if(!(fabsf(c->observed[i]-park_deg[i])<0.10f))return false;
    }
    return true;
}

/* Offset = pickup 1, pickup 2, drop 1, drop 2.  Never alter a dock. */
static void endpoint(const Control *c,const Motion *m,float p[4]){
    for(unsigned i=0;i<3;i++)p[i]=m?m->xyz[i]:park_xyz[i];
    p[3]=0;
    if(!m||!m->correction)return;
    const int16_t *d=c->point+(m->correction<3?(m->correction-1)*3:6+2*(m->correction-3));
    p[0]+=d[0]*0.001f; p[1]+=d[1]*0.001f;
    if(m->correction<3)p[3]=d[2]*0.001f;
}

bool target(const Control *c,unsigned stage,float u,float *q){
    if(stage>=count(c)||!(u>=0&&u<=1))return false;
    const Motion *m=&programs[c->recipe-1][stage];
    float a[4],b[4];
    endpoint(c,stage?m-1:NULL,a);endpoint(c,m,b);
    /* Evaluate the polynomial from the nearer end to avoid loss of precision. */
    float v=u>.5f?1-u:u;
    float t=v*v*v*(10+v*(-15+6*v));
    if(u>.5f)t=1-t;
    float h=a[2]+t*(b[2]-a[2])-H0;
    float yaw=a[3]+t*(b[3]-a[3]),r,base;
    if(m->path==2){
        float r0=sqrtf(a[0]*a[0]+a[1]*a[1]),r1=sqrtf(b[0]*b[0]+b[1]*b[1]);
        float w=atan2f(a[0],a[1]);
        r=r0+t*(r1-r0);base=w+t*(atan2f(b[0],b[1])-w);
    }else{
        float x=a[0]+t*(b[0]-a[0]),y=a[1]+t*(b[1]-a[1]);
        r=sqrtf(x*x+y*y);base=atan2f(x,y);
    }
    float d2=r*r+h*h;
    if(!(r>1&&r<=350&&d2>101&&d2<(UPPER+LOWER)*(UPPER+LOWER)))return false;
    q[0]=base*DEG;
    q[1]=(atan2f(h,r)+acosf((d2+UPPER*UPPER-LOWER*LOWER)/(2*UPPER*sqrtf(d2))))*DEG;
    q[2]=-acosf((d2-UPPER*UPPER-LOWER*LOWER)/(2*UPPER*LOWER))*DEG;
    q[3]=0; q[4]=-90-q[1]-q[2]; q[5]=yaw-q[0];
    for(unsigned i=0;i<6;i++){
        if(!(q[i]>=low[i]&&q[i]<=high[i]))return false;
        if(!(fabsf(site.zero[i]+q[i]*site.sign[i]*RAD)<12.0f))return false;
    }
    return true;
}

bool neutral(const Inputs *in){
    /* An empty master may reach the lock end stop, but neither tool can be
       identified and no process feedback may be present. */
    return in->di==15&&(in->fio&~S_BALL)==S_LOCK;
}
static uint8_t proof(const Motion *m){
    if(m->do_bits&O_FREE)return S_OUT;
    unsigned tool=m->wrist;
    if(m->action==A_seat)tool=m->station;
    if(tool==1)return S_LOCK|S_BALL|S_ID1|((m->do_bits&O_OPEN)?S_OPEN:S_CLOSED);
    if(tool==2)return S_LOCK|S_BALL|S_ID2|((m->do_bits&O_VAC)?S_VAC:0);
    return S_LOCK;
}
static bool seats(const Motion *m,unsigned d,bool final){
    d&=3;
    uint8_t other=m->station==1?D_T2:D_T1;
    if(!m->wrist||m->action==A_confirm_id||m->action==A_check_stand||
        m->action==A_uncouple)return d==3;
    if(m->action==A_proof_lift||m->action==A_lower_stand){
        if(!final)return (d&other)!=0;
        return d==(m->action==A_lower_stand?3:other);
    }
    return d==other;
}
static bool agrees(const Motion *m,uint8_t f){
    uint8_t p=proof(m);
    if(p==S_LOCK)f&=(uint8_t)~S_BALL;
    return p==f;
}
static bool slow_and_near(const Control *c){
    for(unsigned i=0;i<6;i++)
        if(!(fabsf(c->observed[i]-c->q[i])<0.055f&&fabsf(c->speed[i])<.025f))return false;
    return true;
}
void plan_check(Control *c){
    const Motion *m=motion(c);
    if(!m){fail(c,E_MATH,0);return;}
    uint8_t f=c->in.fio;
    /* IN2 combines unlock pressure with LS7. At this point lock
       pressure, LS8, tool code and tool signals must all be absent.
       On seating, the K8 relay feeding the tool is driven from LS8.
       An input arriving ahead of that proof needs a wiring check.
       These are sampled interlocks, not measurements of contact power. */
    if(((f&S_ID1)&&(f&S_ID2))||((f&S_OPEN)&&(f&S_CLOSED))||
        ((f&S_OUT)&&f!=S_OUT)||
        (m->action==A_seat&&!(f&S_BALL)&&(f&(S_ID1|S_ID2|S_OPEN|S_CLOSED)))){
        fail(c,E_INPUT,0);return;
    }
    if(!seats(m,c->in.di,false)){fail(c,E_STAND,0);return;}
    /* Departing or approaching one rack is monotonic. Never accept a
       reversed detector edge just because a later endpoint looks OK. */
    if(m->action==A_proof_lift||m->action==A_lower_stand){
        if(seats(m,c->in.di,true))c->stand_changed=1;
        else if(c->stand_changed){fail(c,E_STAND,0);return;}
    }
    if(!c->subtick){
        if(c->stage==0?!neutral(&c->in):
            (!agrees(m-1,f)||!seats(m-1,c->in.di,true))){
            fail(c,E_INPUT,0);return;
        }
        /* A change of output is legal only at a validated dwell boundary. */
        if(c->outputs!=m->do_bits&&(m->path||!slow_and_near(c))){
            fail(c,E_POSITION,0);return;
        }
        c->outputs=m->do_bits;
    }
    bool ok=agrees(m,f);
    if(!ok){
        /* During a transition only the relevant proof may change. Never allow
           a missing coupling while actuating gripper or vacuum. */
        bool transition=m->action==A_seat||m->action==A_unlock_empty||
            m->action==A_uncouple||m->action==A_reset_lock;
        bool process=m->action==A_open||m->action==A_close||m->action==A_release||
            m->action==A_close_empty||m->action==A_vac_on||m->action==A_vent;
        uint8_t vary=m->wrist==1?(S_CLOSED|S_OPEN):S_VAC;
        if(transition){
            if(m->station==1?(f&(S_ID2|S_VAC|S_OPEN)):(f&(S_ID1|S_CLOSED|S_OPEN|S_VAC))){
                fail(c,E_INPUT,0);return;
            }
            if((m->action==A_unlock_empty||m->action==A_reset_lock)&&
               (f&(S_ID1|S_ID2|S_OPEN|S_CLOSED|S_VAC))){fail(c,E_INPUT,0);return;}
        }else if(!process||((f^proof(m))&~vary)){
            fail(c,E_INPUT,0);return;
        }
        if(c->settled){fail(c,E_INPUT,0);return;}
    }
    if(ok){
        if(c->stable<255)c->stable++;
        if(c->stable>=4)c->settled=1;
    }else c->stable=0;
}

void plan_advance(Control *c){
    plan_check(c);
    if(c->mode!=EXECUTE)return;
    const Motion *m=motion(c);
    uint16_t ticks=m->n*(m->path?site.slow:1u);
    if(c->subtick<ticks){
        float q[6];
        c->subtick++;
        if(!target(c,c->stage,(float)c->subtick/ticks,q)){fail(c,E_MATH,0);return;}
        for(unsigned i=0;i<6;i++){
            float d=q[i]-c->q[i];
            /* One count of roundoff per float operation at worst near 120 deg. */
            if(!(fabsf(d)<=vmax[i]*.0101f&&fabsf(d-c->prev_dq[i])<=amax[i]*.0001f+.00024f)){
                fail(c,E_RATE,i+1);return;
            }
            c->prev_dq[i]=d;
        }
        for(unsigned i=0;i<6;i++)c->q[i]=q[i];
        return;
    }
    /* Arrival: four good readings at the endpoint. An extra wait only extends
       an existing dwell or settles a stopped segment. No clock catch-up. */
    if(slow_and_near(c)&&c->settled&&seats(m,c->in.di,true)){
        if(++c->quiet>=4){
            c->stage++; c->subtick=c->quiet=c->wait=c->stable=c->settled=c->stand_changed=0;
            for(unsigned i=0;i<6;i++)c->prev_dq[i]=0;
            if(c->stage==count(c)){
                if(!neutral(&c->in)||!parked(c)||c->outputs){fail(c,E_POSITION,0);return;}
                c->mode=HOLD;
            }
            return;
        }
    }else c->quiet=0;
    if(++c->wait>(m->path?65u:140u))fail(c,E_TIMEOUT,0);
}
