/* Standalone STM32G474VET6 board. HSI16 for CPU and USART2. 8 MHz crystal
 * directly clocks both FDCAN controllers. Never switch the system to HSE.
 * P1 uses external protection. Neither a CPU halt nor PD15 can isolate CAN. */
#include <stdint.h>
#include <string.h>
#include "a350.h"
#include "board_pins.h"
#if A350_TRACE
#include "trace.h"
enum {PACKET_OUT=TRACE_LEN};
#else
enum {PACKET_OUT=RESPONSE};
#endif

#define BIT(n) (1u<<(n))
#define REG(b,o) (*(volatile uint32_t *)(uintptr_t)((b)+(o)))
#define RCC 0x40021000u
#define TIM 0x40000000u
#define UART 0x40004400u
#define DOG 0x40003000u
#define CAN(i) (0x40006400u+0x400u*(i))
#define RAM(i) (0x4000a400u+848u*(i))
#define GP(p) (0x48000000u+0x400u*RB_PORT(p))
#define SPIN() __asm__ volatile ("nop")
#define BARRIER() __asm__ volatile ("dmb":::"memory")
#define ALWAYS static inline __attribute__((always_inline))
extern uint32_t _stack_top,_sdata,_edata,_sidata,_sbss,_ebss;
void Reset_Handler(void) __attribute__((noreturn));
void Fault_Handler(void) __attribute__((noreturn));
void USART2_IRQHandler(void);
typedef void (*Handler)(void);
const Handler vectors[128] __attribute__((section(".vectors"),used))={
    [0]=(Handler)&_stack_top,[1]=Reset_Handler,[2 ... 53]=Fault_Handler,
    [54]=USART2_IRQHandler,[55 ... 127]=Fault_Handler
};

static Control unit;
static const uint8_t outputs[8]={RB_DO1,RB_DO2,RB_DO3,RB_DO4,RB_DO5,RB_DO6,RB_DO7,RB_DO8};
static const uint8_t inputs[4]={RB_DI1_N,RB_DI2_N,RB_DI3_N,RB_DI4_N};
static const uint8_t hold_low[]={RB_DE485,RB_X_STEP,RB_Y_STEP,RB_Z_STEP,RB_A_STEP,
    RB_X_DIR,RB_Y_DIR,RB_Z_DIR,RB_A_DIR,RB_X_EN,RB_Y_EN,RB_Z_EN,RB_A_EN};
ALWAYS void level(unsigned p,unsigned high){
    REG(GP(p),24)=BIT(RB_BIT(p)+(high?0u:16u));
}
ALWAYS unsigned get(unsigned p){
    return (REG(GP(p),16)>>RB_BIT(p))&1u;
}
static void dir(unsigned p,unsigned m){
    uint32_t s=RB_BIT(p)*2;
    REG(GP(p),0)=(REG(GP(p),0)&~(3u<<s))|(m<<s);
}
static void out(unsigned p,unsigned h){level(p,h);dir(p,1);}
static void alternate(unsigned p,unsigned af){
    unsigned off=32+(RB_BIT(p)/8)*4,s=(RB_BIT(p)%8)*4;
    REG(GP(p),off)=(REG(GP(p),off)&~(15u<<s))|(af<<s);
    REG(GP(p),8)|=2u<<(RB_BIT(p)*2);       /* high speed */
    dir(p,2);
}
static void isolate_io(void){
    REG(RCC,0x4c)|=0x3fu;(void)REG(RCC,0x4c);
    REG(GP(RB_ARM_N),24)=BIT(14)|BIT(15);
    dir(RB_ARM_N,1);dir(RB_IO_ARM_N,1);
    for(unsigned i=0;i<8;i++)out(outputs[i],0);
    for(unsigned i=0;i<sizeof(hold_low);i++)out(hold_low[i],0);
    out(RB_FLASH_CS,1);
}
void Fault_Handler(void){
    __asm__ volatile ("cpsid i");
    isolate_io();
    dir(RB_CAN1_TX,3);dir(RB_CAN2_TX,3);
    for(;;)SPIN();
}
static void drive_io(void){
    level(RB_ARM_N,1);
#if A350_ACTIVE
    uint8_t value=(unit.mode==PHOTO||unit.mode==EXECUTE||unit.mode==HOLD)?unit.outputs:0;
    if(!value)level(RB_IO_ARM_N,1);
    for(unsigned i=0;i<4;i++)level(outputs[i],value&BIT(i));
    if(value)level(RB_IO_ARM_N,0);
#else
    level(RB_IO_ARM_N,1);
#endif
}
static uint8_t challenge;
static void tiny(void){
    for(volatile unsigned k=0;k<4;k++)SPIN();
}
static Inputs read_io(void){
    Inputs in={0};
    level(RB_CS3_N,0);tiny();level(RB_CS3_N,1);tiny();
    uint8_t echo=0;
    challenge^=255;
    for(unsigned i=0;i<16;i++){
        level(RB_MOSI3,i<8?(challenge&(1u<<(7-(i&7)))):0u);
        tiny();
        if(i<8)in.fio|=(!get(RB_MISO3))<<i;
        else echo=(uint8_t)((echo<<1)|get(RB_MISO3));
        level(RB_SCK3,1);tiny();level(RB_SCK3,0);tiny();
    }
    in.good_echo=echo==challenge;
    for(unsigned i=0;i<4;i++)in.di|=(!get(inputs[i]))<<i;
    in.good_power=get(RB_ERR_5V)&&get(RB_ERR_3V)&&get(RB_ARM_N);
    in.user_stop=!get(RB_KEY_N);
    return in;
}
static bool waitbits(uint32_t a,uint32_t mask,uint32_t want){
    for(unsigned n=0;n<300000;n++)if((REG(a,0)&mask)==want)return true;
    return false;
}
/* Fixed G4 message RAM partitions: 28 std + 8 extended filters, 3+3 RX,
   3 Tx events, then three Tx elements at relative byte 632. */
static bool setup_bus(unsigned i){
    uint32_t b=CAN(i);
    REG(b,24)&=~BIT(4);
    if(!waitbits(b+24,BIT(3),0))return false;
    REG(b,24)|=1;
    if(!waitbits(b+24,1,1))return false;
    REG(b,24)|=2;
    if(!waitbits(b+24,2,2))return false;
    if(!i)REG(0x40006500u,0)=0;
    REG(b,24)=3|(A350_ACTIVE?BIT(6):BIT(5)); /* DAR in active mode, MON otherwise */
    REG(b,28)=4u<<8|1u; /* BRP=1, SJW=1, TSEG1=5, TSEG2=2, sample 75% */
    REG(b,0x80)=0;REG(b,0xc0)=0;
    for(unsigned n=0;n<848;n+=4)REG(RAM(i),n)=0;
    REG(b,0x50)=0x00ffffff;
    if((REG(b,24)&(BIT(5)|BIT(6)))!=(A350_ACTIVE?BIT(6):BIT(5)))return false;
    REG(b,24)&=~1u;
    return waitbits(b+24,1,0);
}
static bool can_up;
static bool setup_can(void){
    if(!waitbits(RCC,BIT(17),BIT(17)))return false;
    REG(RCC,0x88)&=~(3u<<24);
    REG(RCC,0x58)|=BIT(25);(void)REG(RCC,0x58);
    alternate(RB_CAN1_RX,RB_CAN1_RX_AF);alternate(RB_CAN2_RX,RB_CAN2_RX_AF);
    if(!setup_bus(0)||!setup_bus(1))return false;
#if A350_ACTIVE
    alternate(RB_CAN1_TX,RB_CAN1_TX_AF);alternate(RB_CAN2_TX,RB_CAN2_TX_AF);
#endif
    return true;
}
static void can_rx(unsigned i){
    uint32_t b=CAN(i);
    const uint32_t errors=BIT(2)|BIT(14)|BIT(17)|BIT(19)|BIT(20)|BIT(21)|BIT(22)|BIT(23);
    uint32_t ir=REG(b,0x50);
    if(ir&errors){
        REG(b,0x50)=ir&errors;
        fail(&unit,E_CAN,0);
    }
    for(unsigned n=0;n<3;n++){
        uint32_t s=REG(b,0x90);
        unsigned f=(s>>8)&3;
        if(f>2||(s&BIT(25))){fail(&unit,E_CAN,0);return;}
        if(!(s&15))break;
        uint32_t base=RAM(i)+176u+72u*f;
        uint32_t h0=REG(base,0),h1=REG(base,4);
        Frame rx;
        rx.id=h0&0x1fffffffu;
        wr32(rx.data,REG(base,8));wr32(rx.data+4,REG(base,12));
        REG(b,0x94)=f;
        if((h0&0xe0000000u)!=BIT(30)||((h1>>16)&63u)!=8){
#if A350_TRACE
            trace_bad_frame(i);
#else
            if(unit.mode>=PHOTO)fail(&unit,E_CAN,0);
#endif
            continue;
        }
#if A350_TRACE
        trace_rx(i,&rx,REG(TIM,0x24));
#else
        feedback(&unit,i,&rx);
#endif
    }
}
#if A350_ACTIVE
static bool transmit(void){
    for(unsigned b=0;b<2;b++){
        uint32_t base=CAN(b);
        if(REG(base,0xc8)&7u){
            REG(base,0xd0)=7;
            return false;
        }
    }
    for(unsigned a=0;a<6;a++){
        unsigned i=a/3;
        uint32_t b=CAN(i),s=REG(b,0xc4);
        unsigned p=(s>>16)&3;
        if((s&BIT(21))||p>=3)return false;
        Frame tx;request_frame(&unit,a,&tx);
        if(!tx.id)return false;
        uint32_t base=RAM(i)+632u+72u*p;
        REG(base,0)=tx.id|BIT(30);REG(base,4)=8u<<16;
        REG(base,8)=rd32(tx.data);REG(base,12)=rd32(tx.data+4);
        BARRIER();REG(b,0xcc)=BIT(p);
    }
    return true;
}
#endif
#if A350_TRACE
static uint8_t tx[PACKET_OUT],sent;
/* TX towards the recorder only. USART2 RX and its interrupt remain disabled. */
void USART2_IRQHandler(void){Fault_Handler();}
static void serial(uint32_t now){
    (void)now;
#else
/* ISR only buffers bytes. An entire packet is parsed outside the interrupt. */
static volatile uint8_t ring[256],head,tail,serial_fault;
static uint8_t packet[REQUEST],partial,tx[PACKET_OUT],sent;
static uint32_t first;
void USART2_IRQHandler(void){
    uint32_t s=REG(UART,0x1c);
    if(s&15u){REG(UART,0x20)=s&15u;serial_fault=1;}
    if(s&32u){
        uint8_t v=(uint8_t)REG(UART,0x24),k=(uint8_t)(head+1);
        if(k==tail)serial_fault=1;
        else{ring[head]=v;BARRIER();head=k;}
    }
}
static void serial(uint32_t now){
    if(serial_fault){serial_fault=0;fail(&unit,E_UART,0);}
    if(partial&&(uint32_t)(now-first)>20000){
        partial=0;if(unit.mode>=PHOTO)fail(&unit,E_UART,0);
    }
    if(tail!=head){
        uint8_t x=ring[tail];tail++;
        if(!partial)first=now;
        if((!partial&&x!=0xa5)||(partial==1&&x!=0x35)){
            partial=0;if(unit.mode>=PHOTO)fail(&unit,E_UART,0);
        }else{
            packet[partial++]=x;
            if(partial==REQUEST){partial=0;command(&unit,packet);}
        }
    }
#endif
    if(sent<PACKET_OUT&&(REG(UART,0x1c)&128u))REG(UART,0x28)=tx[sent++];
}
static void init(void){
    isolate_io();
    REG(RCC,0x58)|=BIT(28)|BIT(17)|BIT(0);(void)REG(RCC,0x58);
    REG(RCC,0x60)|=BIT(11);(void)REG(RCC,0x60);
    REG(0x40007000u,8)|=BIT(14);
    REG(RCC,0)|=BIT(16);
    for(unsigned i=0;i<4;i++)dir(inputs[i],0);
    dir(RB_ERR_5V,0);dir(RB_ERR_3V,0);dir(RB_KEY_N,0);out(RB_STATUS,0);
    out(RB_SCK3,0);out(RB_MOSI3,0);out(RB_CS3_N,1);dir(RB_MISO3,0);
    challenge=0x5a;
    alternate(RB_TX2,RB_TX2_AF);
#if A350_TRACE
    REG(UART,0x0c)=139;REG(UART,0)=BIT(3)|1u;
#else
    alternate(RB_RX2,RB_RX2_AF);
    REG(GP(RB_RX2),12)=(REG(GP(RB_RX2),12)&~(3u<<12))|(1u<<12);
    REG(UART,0x0c)=139;REG(UART,0)=BIT(5)|BIT(3)|BIT(2)|1u;
    REG(0xe000e104u,0)=BIT(6); /* IRQ 38 */
#endif
    sent=PACKET_OUT;
    can_up=setup_can();
    REG(TIM,0x28)=15;REG(TIM,0x2c)=0xffffffffu;
    REG(TIM,0x14)=1;REG(TIM,0)=1;
    REG(DOG,0)=0xcccc;REG(DOG,0)=0x5555;
    REG(DOG,4)=3;REG(DOG,8)=49;
    if(!waitbits(DOG+0x0c,7,0))Fault_Handler();
    REG(DOG,0)=0xaaaa;
}
void Reset_Handler(void){
    REG(0xe000ed88u,0)|=15u<<20;
    __asm__ volatile("dsb\nisb":::"memory");
    uint32_t *src=&_sidata;
    for(uint32_t *p=&_sdata;p<&_edata;)*p++=*src++;
    for(uint32_t *p=&_sbss;p<&_ebss;)*p++=0;
#if A350_TEST_IMAGE
    /* Test binaries run under simulated MMIO only, never from STM32 flash. */
    if((REG(0xe000ed00u,0)&0xff0ffff0u)!=0x410fc240u||
       REG(0x20010f40u,0)!=0x217471a3u)Fault_Handler();
#endif
    init();
#if A350_TRACE
    unit.mode=BENCH;
#else
    begin(&unit);
#endif
    if(!can_up)fail(&unit,E_CLOCK,0);
    uint32_t last=REG(TIM,0x24);
    for(;;){
        if(can_up){can_rx(0);can_rx(1);}
        uint32_t now=REG(TIM,0x24);
        serial(now);
        if(unit.mode==TRIPPED)drive_io();
        if((uint32_t)(now-last)<10000)continue;
        if((uint32_t)(now-last)>12000)fail(&unit,E_TIMING,0);
        last+=10000;
        if(!(REG(RCC,0)&BIT(17)))fail(&unit,E_CLOCK,0);
#if A350_TRACE
        unit.tick++;
        unit.in=read_io();
#else
        tick(&unit,read_io());
#endif
        drive_io();
#if A350_ACTIVE
        if(unit.need_tx&&can_up&&!transmit()){fail(&unit,E_CAN,0);drive_io();}
#endif
        level(RB_STATUS,(unit.tick/(unit.mode==TRIPPED?6:40))&1);
#if A350_TRACE
        if((unit.tick&3u)==0){
            if(sent==PACKET_OUT){trace_report(&unit,tx,now,can_up);sent=0;}
            else trace_late();
        }
#else
        if((unit.tick&3u)==0&&sent==PACKET_OUT){status(&unit,tx);sent=0;}
#endif
        REG(DOG,0)=0xaaaa;
    }
}
