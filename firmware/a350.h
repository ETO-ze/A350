/* Shared logic for the physical G474 board and the test plant.  SI units
 * on the wire to the drives. Robot coordinates in mm and degrees internally. */
#ifndef A350_H
#define A350_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

enum {BENCH=0,IDLE,PHOTO,CONFIGURE,EXECUTE,HOLD,TRIPPED};
enum {E_OK=0,E_STOP,E_POWER,E_FIO,E_AIR,E_PERMIT,E_LINK,E_CMD,E_CAMERA,E_RANGE,
      E_CAN,E_REPLY,E_DRIVE,E_FEEDBACK,E_TRACK,E_HEAT,E_RATE,E_INPUT,E_STAND,
      E_TIMEOUT,E_MATH,E_STALE,E_UART,E_TIMING,E_CLOCK,E_CONFIG,E_POSITION,E_TORQUE};
enum {S_LOCK=1,S_OUT=2,S_ID1=4,S_ID2=8,S_CLOSED=16,S_VAC=32,S_OPEN=64,S_BALL=128};
enum {D_T1=1,D_T2=2,D_AIR=4,D_OK=8};
enum {O_FREE=1,O_OPEN=2,O_VAC=4,O_LAMP=8};
enum {OP_PHOTO=0x11,OP_RUN=0x12,OP_PING=0x13,OP_STOP=0x14,OP_VERIFY=0x15,OP_DARK=0x16};
enum {REQUEST=40,RESPONSE=72};
enum {HOST_ID=0xfd, AXES=6};
typedef struct {uint32_t id; uint8_t data[8];} Frame;
typedef struct {
    float zero[AXES], sign[AXES], nm[AXES], amps[AXES];
    uint32_t tag;
    uint8_t active, slow;
} Site;
typedef struct {
    uint8_t fio,di,good_echo,good_power,user_stop;
} Inputs;
typedef struct {
    float xyz[3]; uint16_t n;
    uint8_t action,path,station,wrist,do_bits,correction;
} Motion;
typedef struct {
    uint32_t cookie,tick;
    uint16_t seq,subtick,wait,quiet,age,photo_age;
    uint8_t mode,error,origin,culprit,stage,recipe,outputs,received,expected;
    uint8_t ready,config,stable,acked,pre,settled;
    uint8_t pending,expect_mode,need_tx,stop_count,stand_changed;
    uint16_t reg;
    Inputs in;
    int16_t point[10];
    float q[AXES],prev_dq[AXES],observed[AXES],speed[AXES],torque[AXES];
    uint16_t temp[AXES];
    uint16_t rejects;
} Control;

extern const Site site;
extern const float axis_speed[6],axis_torque[6];
void begin(Control *c);
void fail(Control *c,uint8_t code,uint8_t axis);
void command(Control *c,const uint8_t *packet);
void tick(Control *c,Inputs in);
void status(const Control *c,uint8_t *r);
uint16_t check16(const uint8_t *p,unsigned n);
uint16_t rd16(const uint8_t *p);
uint32_t rd32(const uint8_t *p);
void wr16(uint8_t *p,uint16_t v);
void wr32(uint8_t *p,uint32_t v);
void plan_begin(Control *c);
void plan_advance(Control *c);
void plan_check(Control *c);
bool neutral(const Inputs *in);
bool parked(const Control *c);
const Motion *motion(const Control *c);
bool target(const Control *c,unsigned stage,float u,float *q);
unsigned count(const Control *c);
void request_frame(const Control *c,unsigned a,Frame *tx);
void feedback(Control *c,unsigned bus,const Frame *rx);
void motors(Control *c);
#endif
