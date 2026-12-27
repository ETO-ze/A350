/* RoboBridge G4 S2, passive bench monitor for STM32G474VET6.
 * Boot from a HARD reset with J13 OFF and the external motor stages inhibited.
 * No serial command interpreter. No motor/PWM outputs. No fieldbus transmission.
 * UART2 TX on J7.2 is the only transmitting external data pin, 115200 8N1, 3V3.
 * Standalone build, no vendor library or C runtime linked. See README.md.
 */
#include <stdint.h>
#include "board_pins.h"

#define BIT(n)        (1u << (n))
#define WORD(a)       (*(volatile uint32_t *)(uintptr_t)(a))
#define REG(b,o)      WORD((b)+(o))
#define RB_RCC        0x40021000u
#define RB_PWR        0x40007000u
#define RB_TIM1       0x40012c00u
#define RB_TIM4       0x40000800u
#define RB_TIM5       0x40000c00u
#define RB_TIM3       0x40000400u
#define RB_UART2      0x40004400u
#define RB_UART3      0x40004800u
#define CAN_ADDR(i)   (0x40006400u+(i)*0x400u)
#define RB_CANC       0x40006500u
#define RB_CANRAM     0x4000a400u
#define RB_ADC        0x50000000u
#define RB_ADC12      0x50000300u
#define RB_GPIOA      0x48000000u
#define RB_PORT_ADDR(p) (RB_GPIOA + 0x400u*RB_PORT(p))
#define RB_AHB2_EN    REG(RB_RCC,0x4c)
#define RB_APB1_EN    REG(RB_RCC,0x58)
#define RB_BSRR(p)    REG(RB_PORT_ADDR(p),0x18)
#define RB_MODER(p)   REG(RB_PORT_ADDR(p),0x00)
#define STK_CTRL      WORD(0xe000e010u)
#define STK_LOAD      WORD(0xe000e014u)
#define STK_VAL       WORD(0xe000e018u)
#define HSI_HZ        16000000u
#define BAUD          115200u
#define UART_DIV           ((HSI_HZ+BAUD/2u)/BAUD)
#define ADC_FAILED    65535u
#define SAFE_HIGH(pin) (RB_BSRR(pin)=BIT(RB_BIT(pin)))
#define SAFE_LOW(pin)  (RB_BSRR(pin)=BIT(RB_BIT(pin)+16u))
#define NOP()         __asm__ volatile("nop")
#define AINLINE       static inline __attribute__((always_inline))

__attribute__((noreturn)) void Reset_Handler(void);
__attribute__((noreturn)) void Fault_Handler(void);
extern uint32_t _stack_top;
typedef void (*handler_t)(void);
__attribute__((used,section(".vectors")))
const handler_t vectors[128]={
 [0]=(handler_t)&_stack_top, [1]=Reset_Handler, [2 ... 127]=Fault_Handler
};

AINLINE void set_mode(unsigned pin, unsigned mode){
 const uint32_t s=2u*RB_BIT(pin);
 RB_MODER(pin)=(RB_MODER(pin)&~(3u<<s))|(mode<<s);
}
AINLINE void input(unsigned p){set_mode(p,0);}
AINLINE void low_out(unsigned p){SAFE_LOW(p);set_mode(p,1);}
AINLINE unsigned sample(unsigned p){return (REG(RB_PORT_ADDR(p),0x10)>>RB_BIT(p))&1u;}
static void af_pin(unsigned p,unsigned af){
 const uint32_t b=RB_PORT_ADDR(p),off=0x20u+4u*(RB_BIT(p)/8u),s=4u*(RB_BIT(p)%8u);
 REG(b,off)=(REG(b,off)&~(15u<<s))|(af<<s);
 set_mode(p,2);
}
static void hold_off(void){
 RB_AHB2_EN|=0x3fu;                 /* GPIOA through GPIOF */
 (void)RB_AHB2_EN;
 RB_BSRR(RB_ARM_N)=BIT(14)|BIT(15); /* preload both active-low permissions in one write */
 set_mode(RB_ARM_N,1);
 set_mode(RB_IO_ARM_N,1);
 low_out(RB_DE485);                  /* RS-485 receive only */
 low_out(RB_X_EN);low_out(RB_Y_EN);low_out(RB_Z_EN);low_out(RB_A_EN);
 low_out(RB_X_STEP);low_out(RB_Y_STEP);low_out(RB_Z_STEP);low_out(RB_A_STEP);
 low_out(RB_X_DIR);low_out(RB_Y_DIR);low_out(RB_Z_DIR);low_out(RB_A_DIR);
 low_out(RB_DO1);low_out(RB_DO2);low_out(RB_DO3);low_out(RB_DO4);
 low_out(RB_DO5);low_out(RB_DO6);low_out(RB_DO7);low_out(RB_DO8);
 SAFE_HIGH(RB_FLASH_CS);set_mode(RB_FLASH_CS,1);
}
void Fault_Handler(void){
 __asm__ volatile("cpsid i");
 hold_off();
 for(;;)NOP();
}
static void encoder(unsigned b,unsigned reload){
 REG(b,0)=0;                      /* no clock division, counter off */
 REG(b,0x20)=0;                   /* CCER */
 REG(b,0x28)=0;                   /* PSC */
 REG(b,0x2c)=reload;              /* ARR */
 REG(b,0x18)=0x3131u;             /* TI1/TI2 direct, 8-sample filters */
 REG(b,0x08)=3;                   /* encoder x4 on both inputs */
 REG(b,0x14)=1;                   /* transfer ARR/PSC */
 REG(b,0x10)=0;
 REG(b,0x24)=0;
 REG(b,0x20)=0x11u;               /* both inputs enabled */
 REG(b,0)=1;
}
static void usart(unsigned b, unsigned tx){
 REG(b,0)=0; REG(b,4)=0; REG(b,8)=0;
 REG(b,0x0c)=UART_DIV;
 REG(b,0)=1u|(tx?BIT(3):BIT(2));  /* UE + TE or RE */
}
static int wait_bit(uint32_t a,uint32_t mask,uint32_t expected){
 for(uint32_t i=0;i<160000u;i++)if((WORD(a)&mask)==expected)return 1;
 return 0;
}
static void pause_adc(void){for(unsigned i=0;i<900;i++)NOP();}
static int adc_start(void){
 RB_AHB2_EN|=BIT(13);(void)RB_AHB2_EN;
 REG(RB_ADC12,0x08)=3u<<16;       /* synchronous ADC clock HCLK/4 */
 REG(RB_ADC,0x08)=0;              /* exit deep power-down */
 REG(RB_ADC,0x08)=BIT(28);        /* ADVREGEN */
 pause_adc();
 REG(RB_ADC,0x08)|=BIT(31);       /* single-ended calibration */
 if(!wait_bit(RB_ADC+8,BIT(31),0))return 0;
 pause_adc();
 REG(RB_ADC,0x14)=0xfffu<<18;      /* SMPR1: 640.5 cycles on channels 6 through 9 */
 REG(RB_ADC,0x00)=1;
 REG(RB_ADC,0x08)|=1;
 return wait_bit(RB_ADC,BIT(0),BIT(0));
}
static unsigned adc_read(unsigned ch){
 if((REG(RB_ADC,8)&5u)!=1u)return ADC_FAILED;
 REG(RB_ADC,0x30)=ch<<6;           /* sequence length 1 */
 REG(RB_ADC,0)=BIT(2)|BIT(3)|BIT(4);
 REG(RB_ADC,8)|=BIT(2);
 if(!wait_bit(RB_ADC,BIT(2),BIT(2)))return ADC_FAILED;
 return REG(RB_ADC,0x40)&4095u;
}
/* Bus monitoring only. PD1 and PB13 stay analog. R36/R38 pull TXD high.
 * Classical CAN at 500 kbit/s: 8 MHz / (1 + 13 + 2). No ACK from this board.
 * The STM32G4 has 848 bytes of fixed message RAM per controller.
 */
typedef struct {uint32_t ready, count, detail, loss;} can_stats;
static can_stats can[2];
static uint32_t received,errors,last_byte;
static int listen(unsigned i){
 const uint32_t b=CAN_ADDR(i);
 REG(b,0x18)&=~BIT(4);
 if(!wait_bit(b+0x18,BIT(3),0))return 0;
 REG(b,0x18)|=1u;
 if(!wait_bit(b+0x18,1,1))return 0;
 REG(b,0x18)|=BIT(1);
 if(!wait_bit(b+0x18,BIT(1),BIT(1)))return 0;
 REG(b,0x18)=BIT(5)|BIT(1)|1u;
 if(!i)REG(RB_CANC,0)=0;           /* common clock divider */
 REG(b,0x1c)=BIT(25)|(12u<<8)|1u;
 REG(b,0x80)=0;                    /* zero filters; accept unmatched frames to FIFO0 */
 if(!(REG(b,0x18)&BIT(5)))return 0;
 REG(b,0x18)&=~1u;
 return wait_bit(b+0x18,1,0);
}
static void setup_can(void){
 can[0]=(can_stats){0,0,0,0};
 can[1]=(can_stats){0,0,0,0};
 input(RB_CAN1_RX);input(RB_CAN2_RX);
 if(!wait_bit(RB_RCC,BIT(17),BIT(17)))return;
 REG(RB_RCC,0x88)&=~(3u<<24);     /* FDCAN source HSE */
 RB_APB1_EN|=BIT(25);(void)RB_APB1_EN;
 af_pin(RB_CAN1_RX,RB_CAN1_RX_AF);af_pin(RB_CAN2_RX,RB_CAN2_RX_AF);
 can[0].ready=listen(0);
 can[1].ready=listen(1);
}
static void poll_can(unsigned i){
 if(!can[i].ready)return;
 const uint32_t b=CAN_ADDR(i);
 uint32_t s=REG(b,0x90);
 if(s&BIT(25))can[i].loss=1;
 unsigned f=(s>>8)&3u;
 if((s&15u)&&f<3u){
  can[i].detail=REG(RB_CANRAM,848u*i+176u+72u*f);
  ++can[i].count;
  REG(b,0x94)=f;
 }
}
static void poll(void){
 poll_can(0);poll_can(1);
 uint32_t sr=REG(RB_UART3,0x1c);
 if(sr&BIT(5)){
  uint32_t v=REG(RB_UART3,0x24)&255u;
  if(!(sr&15u)){last_byte=v;received++;}
 }
 if(sr&15u){REG(RB_UART3,0x20)=sr&15u;errors++;}
}
static void put(char ch){
 while(!(REG(RB_UART2,0x1c)&BIT(7)))poll();
 REG(RB_UART2,0x28)=(unsigned char)ch;
}
static void say(const char *s){while(*s)put(*s++);}
static void hex(uint32_t v,unsigned digits){
 while(digits){unsigned n=(v>>(4u*--digits))&15u;put("0123456789ABCDEF"[n]);}
}
static void value(unsigned v){
 if(v==ADC_FAILED){say("ERR");return;}
 unsigned a=v/1000u,b=(v/100u)%10u,c=(v/10u)%10u;
 put('0'+a);put('0'+b);put('0'+c);put('0'+v%10u);
}
static void logic(unsigned p){put((char)('0'+sample(p)));}
static void print_can(unsigned i){
 if(!can[i].ready){say("OFF");return;}
 hex(can[i].count,8);put('/');
 if(can[i].count){
  uint32_t d=can[i].detail;
  unsigned ext=!!(d&BIT(30));
  put(ext?'E':'S');hex(ext?d&0x1fffffffu:(d>>18)&0x7ffu,ext?8:3);
  put((d&BIT(29))?'R':'D');
 }else put('-');
 put('/');put(can[i].loss?'1':'0');
}

/* Local SPI4 pads, software mode 0, Read JEDEC ID only. */
static void delay_short(void){for(unsigned i=0;i<25;i++)NOP();}
static unsigned flash_octet(unsigned data){
 unsigned ans=0;
 for(unsigned i=0;i<8;i++){
  if(data&128u)SAFE_HIGH(RB_MOSI4);else SAFE_LOW(RB_MOSI4);
  delay_short();SAFE_HIGH(RB_SCK4);delay_short();
  ans=(ans<<1)|sample(RB_MISO4);SAFE_LOW(RB_SCK4);
  data<<=1;
 }
 return ans;
}
static unsigned flash_id(void){
 input(RB_MISO4);low_out(RB_SCK4);low_out(RB_MOSI4);
 SAFE_LOW(RB_FLASH_CS);delay_short();
 flash_octet(0x9fu);
 unsigned id=0;
 for(unsigned i=0;i<3;i++)id=id*256u+flash_octet(0);
 delay_short();SAFE_HIGH(RB_FLASH_CS);
 return id;
}
/* Local I2C4 pads, open drain with external pull-ups. No external expansion
 * bus access. Return errors on a stuck bus, never drive a logic high.
 */
static void od_pin(unsigned pin){
 REG(RB_PORT_ADDR(pin),4)|=BIT(RB_BIT(pin));
 SAFE_HIGH(pin);set_mode(pin,1);
}
static void bus_wait(void){for(unsigned i=0;i<90;i++)NOP();}
static void sda(unsigned release){
 if(release)SAFE_HIGH(RB_SDA4);else SAFE_LOW(RB_SDA4);
 bus_wait();
}
static void clock_low(void){SAFE_LOW(RB_SCL4);bus_wait();}
static int clock_high(void){
 SAFE_HIGH(RB_SCL4);bus_wait();
 for(unsigned i=0;i<200;i++)if(sample(RB_SCL4))return 1;
 return 0;
}
static int start(void){
 sda(1);if(!clock_high()||!sample(RB_SDA4))return 0;
 sda(0);clock_low();return 1;
}
static void stop(void){
 clock_low();sda(0);(void)clock_high();sda(1);
}
static int send(unsigned x){
 for(unsigned i=0;i<8;i++){
  sda(x&128u);if(!clock_high())return 0;
  clock_low();x<<=1;
 }
 sda(1);if(!clock_high())return 0;
 int ok=!sample(RB_SDA4);clock_low();return ok;
}
static int read_octet(int last,unsigned *v){
 unsigned x=0;
 sda(1);
 for(unsigned i=0;i<8;i++){
  if(!clock_high())return 0;
  x=(x<<1)|sample(RB_SDA4);clock_low();
 }
 sda(last);if(!clock_high())return 0;
 clock_low();sda(1);*v=x;return 1;
}
static int read_local(unsigned address,unsigned reg,int two){
 unsigned hi=0,lo=0;
 int ok=start()&&send(address*2u)&&send(reg)&&start()&&send(address*2u+1)
       &&read_octet(!two,&hi)&&(!two||read_octet(1,&lo));
 stop();
 if(!ok)return -1;
 return (int)(two?(hi<<8)|lo:hi);
}
static unsigned mux(unsigned ch){return 0xc383u|(ch<<12);} /* single-ended, +/-4.096 V, 128 SPS */
static int begin_ads(unsigned ch){
 unsigned cfg=mux(ch);
 int ok=start()&&send(0x90u)&&send(1)&&send(cfg>>8)&&send(cfg&255u);
 stop();
 return ok;
}
static int sample_ads(unsigned ch,int started){
 if(!started||read_local(0x48,1,1)!=(int)mux(ch))return -1;
 return read_local(0x48,0,1);
}
static void field(int v,unsigned digits){
 if(v<0)say("ERR");else hex((unsigned)v,digits);
}
void Reset_Handler(void){
 __asm__ volatile("cpsid i");
 hold_off();
 received=0;errors=0;last_byte=0;
 RB_APB1_EN|=BIT(1)|BIT(2)|BIT(3)|BIT(17)|BIT(18)|BIT(28);
 (void)RB_APB1_EN;
 REG(RB_RCC,0x60)|=BIT(11);(void)REG(RB_RCC,0x60);
 REG(RB_PWR,8)|=BIT(14);        /* disable UCPD dead battery pull-downs */
 REG(RB_RCC,0)|=BIT(16);        /* start HSE; system stays on HSI16 */
 input(RB_XMIN);input(RB_XMAX);input(RB_YMIN);input(RB_YMAX);
 input(RB_ZMIN);input(RB_ZMAX);input(RB_AMIN);input(RB_AMAX);
 input(RB_XZ);input(RB_YZ);input(RB_ZZ);input(RB_AZ);
 input(RB_DI1_N);input(RB_DI2_N);input(RB_DI3_N);input(RB_DI4_N);
 input(RB_ERR_5V);input(RB_ERR_3V);input(RB_KEY_N);input(RB_USB_DET);
 low_out(RB_STATUS);
 af_pin(RB_TX2,RB_TX2_AF);af_pin(RB_RX485,RB_RX485_AF);
 usart(RB_UART2,1);usart(RB_UART3,0);
 af_pin(RB_XA,RB_XA_AF);af_pin(RB_XB,RB_XB_AF);
 af_pin(RB_YA,RB_YA_AF);af_pin(RB_YB,RB_YB_AF);
 af_pin(RB_ZA,RB_ZA_AF);af_pin(RB_ZB,RB_ZB_AF);
 af_pin(RB_AA,RB_AA_AF);af_pin(RB_AB,RB_AB_AF);
 encoder(RB_TIM5,0xffffffffu);encoder(RB_TIM3,0xffffu);
 encoder(RB_TIM1,0xffffu);encoder(RB_TIM4,0xffffu);
 set_mode(RB_VIN_MON,3);set_mode(RB_VS_MON,3);set_mode(RB_ADC0,3);set_mode(RB_ADC1,3);
 int ready=adc_start();
 setup_can();
 od_pin(RB_SCL4);od_pin(RB_SDA4);
 say("\r\nRBG4 S2 | MONITOR | HSI16 | UART2 115200 8N1 | KEEP J13 OFF\r\n");
 int result[4]={-1,-1,-1,-1};
 unsigned index=0,tick=0;
 int started=begin_ads(index);
 STK_LOAD=HSI_HZ/4u-1u;STK_VAL=0;STK_CTRL=5;
 for(;;){
  while(!(STK_CTRL&BIT(16)))poll();
  RB_BSRR(RB_ARM_N)=BIT(14)|BIT(15);SAFE_LOW(RB_DE485);
  if(tick++&1u)SAFE_HIGH(RB_STATUS);else SAFE_LOW(RB_STATUS);
  result[index]=sample_ads(index,started);
  index=(index+1u)&3u;
  started=begin_ads(index);
  int imu=read_local(0x6a,0x0f,0);
  say("ARM_N=");logic(RB_ARM_N);logic(RB_IO_ARM_N);
  say(" HSE=");put((REG(RB_RCC,0)&BIT(17))?'1':'0');
  say(" LIM=");logic(RB_XMIN);logic(RB_XMAX);logic(RB_YMIN);logic(RB_YMAX);
  logic(RB_ZMIN);logic(RB_ZMAX);logic(RB_AMIN);logic(RB_AMAX);
  say(" ENC=");hex(REG(RB_TIM5,0x24),8);put(',');hex(REG(RB_TIM3,0x24),4);
  put(',');hex(REG(RB_TIM1,0x24),4);put(',');hex(REG(RB_TIM4,0x24),4);
  say(" IDX=");logic(RB_XZ);logic(RB_YZ);logic(RB_ZZ);logic(RB_AZ);
  say(" DI_N=");logic(RB_DI1_N);logic(RB_DI2_N);logic(RB_DI3_N);logic(RB_DI4_N);
  say(" FLT_N=");logic(RB_ERR_5V);logic(RB_ERR_3V);
  say(" KEY_N=");logic(RB_KEY_N);say(" VBUS_N=");logic(RB_USB_DET);
  say(" ADC=");for(unsigned j=6;j<=9;j++){if(j>6)put(',');value(ready?adc_read(j):ADC_FAILED);}
  say(" ADS=");for(unsigned j=0;j<4;j++){if(j)put(',');field(result[j],4);}
  say(" IMU=");field(imu,2);say(" NOR=");hex(flash_id(),6);
  say(" C1=");print_can(0);say(" C2=");print_can(1);
  say(" R485=");hex(received,8);put('/');hex(last_byte,2);put('/');hex(errors,8);
  say("\r\n");
 }
}
