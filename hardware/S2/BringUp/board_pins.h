/* RoboBridge G4 S2 / STM32G474VET6 / LQFP100.
 * Pin numbers and alternate functions checked against the ST pin database.
 * RB_PIN(port,bit) encodes port * 16 + bit. This header does not configure IO.
 * Buses, step/PWM alternate functions, and DE GPIO are application options only. */
#ifndef ROBOBRIDGE_G4_PINS_H
#define ROBOBRIDGE_G4_PINS_H

#define RB_PIN(port,bit) (((port)*16u)+(bit))
#define RB_PORT(v) ((v)>>4)
#define RB_BIT(v) ((v)&15u)

#define RB_SCK4          RB_PIN(4, 2)   /* 01  PE2            SPI4_SCK */
#define RB_SCK4_AF       5u
#define RB_DO1           RB_PIN(4, 3)   /* 02  PE3            DO1 */
#define RB_DO2           RB_PIN(4, 4)   /* 03  PE4            DO2 */
#define RB_MISO4         RB_PIN(4, 5)   /* 04  PE5            SPI4_MISO */
#define RB_MISO4_AF      5u
#define RB_MOSI4         RB_PIN(4, 6)   /* 05  PE6            SPI4_MOSI */
#define RB_MOSI4_AF      5u
#define RB_DI1_N         RB_PIN(2,13)   /* 07  PC13           DI1_N */
#define RB_DI2_N         RB_PIN(2,14)   /* 08  PC14-OSC32_IN  DI2_N */
#define RB_DI3_N         RB_PIN(2,15)   /* 09  PC15-OSC32_OUT DI3_N */
#define RB_X_STEP        RB_PIN(5, 9)   /* 10  PF9            TIM15_CH1 */
#define RB_X_STEP_AF     3u
#define RB_DO3           RB_PIN(5,10)   /* 11  PF10           DO3 */
#define RB_HSE_IN        RB_PIN(5, 0)   /* 12  PF0-OSC_IN     RCC_OSC_IN */
#define RB_HSE_OUT       RB_PIN(5, 1)   /* 13  PF1-OSC_OUT    RCC_OSC_OUT */
#define RB_NRST          RB_PIN(6,10)   /* 14  PG10-NRST      NRST */
#define RB_VIN_MON       RB_PIN(2, 0)   /* 15  PC0            ADC1_IN6 */
#define RB_VS_MON        RB_PIN(2, 1)   /* 16  PC1            ADC1_IN7 */
#define RB_ADC0          RB_PIN(2, 2)   /* 17  PC2            ADC1_IN8 */
#define RB_ADC1          RB_PIN(2, 3)   /* 18  PC3            ADC1_IN9 */
#define RB_X_DIR         RB_PIN(5, 2)   /* 19  PF2            X_DIR */
#define RB_XA            RB_PIN(0, 0)   /* 20  PA0            TIM5_CH1 */
#define RB_XA_AF         2u
#define RB_XB            RB_PIN(0, 1)   /* 21  PA1            TIM5_CH2 */
#define RB_XB_AF         2u
#define RB_XZ            RB_PIN(0, 2)   /* 22  PA2            XZ */
#define RB_X_EN          RB_PIN(0, 3)   /* 25  PA3            X_EN */
#define RB_XMIN          RB_PIN(0, 4)   /* 26  PA4            XMIN */
#define RB_XMAX          RB_PIN(0, 5)   /* 27  PA5            XMAX */
#define RB_YA            RB_PIN(0, 6)   /* 28  PA6            TIM3_CH1 */
#define RB_YA_AF         2u
#define RB_YB            RB_PIN(0, 7)   /* 29  PA7            TIM3_CH2 */
#define RB_YB_AF         2u
#define RB_YZ            RB_PIN(2, 4)   /* 30  PC4            YZ */
#define RB_YMIN          RB_PIN(2, 5)   /* 31  PC5            YMIN */
#define RB_Y_DIR         RB_PIN(1, 0)   /* 32  PB0            Y_DIR */
#define RB_Y_EN          RB_PIN(1, 1)   /* 33  PB1            Y_EN */
#define RB_Y_STEP        RB_PIN(1, 2)   /* 34  PB2            TIM20_CH1 */
#define RB_Y_STEP_AF     3u
#define RB_YMAX          RB_PIN(4, 7)   /* 38  PE7            YMAX */
#define RB_ZZ            RB_PIN(4, 8)   /* 39  PE8            ZZ */
#define RB_ZA            RB_PIN(4, 9)   /* 40  PE9            TIM1_CH1 */
#define RB_ZA_AF         2u
#define RB_ZMIN          RB_PIN(4,10)   /* 41  PE10           ZMIN */
#define RB_ZB            RB_PIN(4,11)   /* 42  PE11           TIM1_CH2 */
#define RB_ZB_AF         2u
#define RB_ZMAX          RB_PIN(4,12)   /* 43  PE12           ZMAX */
#define RB_Z_DIR         RB_PIN(4,13)   /* 44  PE13           Z_DIR */
#define RB_Z_EN          RB_PIN(4,14)   /* 45  PE14           Z_EN */
#define RB_AMIN          RB_PIN(4,15)   /* 46  PE15           AMIN */
#define RB_Z_STEP        RB_PIN(1,10)   /* 47  PB10           TIM2_CH3 */
#define RB_Z_STEP_AF     1u
#define RB_AMAX          RB_PIN(1,11)   /* 50  PB11           AMAX */
#define RB_CAN2_RX       RB_PIN(1,12)   /* 51  PB12           FDCAN2_RX */
#define RB_CAN2_RX_AF    9u
#define RB_CAN2_TX       RB_PIN(1,13)   /* 52  PB13           FDCAN2_TX */
#define RB_CAN2_TX_AF    9u
#define RB_A_DIR         RB_PIN(1,14)   /* 53  PB14           A_DIR */
#define RB_A_EN          RB_PIN(1,15)   /* 54  PB15           A_EN */
#define RB_TX485         RB_PIN(3, 8)   /* 55  PD8            USART3_TX */
#define RB_TX485_AF      7u
#define RB_RX485         RB_PIN(3, 9)   /* 56  PD9            USART3_RX */
#define RB_RX485_AF      7u
#define RB_DE485         RB_PIN(3,10)   /* 57  PD10           DE485 */
#define RB_AZ            RB_PIN(3,11)   /* 58  PD11           AZ */
#define RB_AA            RB_PIN(3,12)   /* 59  PD12           TIM4_CH1 */
#define RB_AA_AF         2u
#define RB_AB            RB_PIN(3,13)   /* 60  PD13           TIM4_CH2 */
#define RB_AB_AF         2u
#define RB_ARM_N         RB_PIN(3,14)   /* 61  PD14           ARM_N */
#define RB_IO_ARM_N      RB_PIN(3,15)   /* 62  PD15           IO_ARM_N */
#define RB_SCL4          RB_PIN(2, 6)   /* 65  PC6            I2C4_SCL */
#define RB_SCL4_AF       8u
#define RB_SDA4          RB_PIN(2, 7)   /* 66  PC7            I2C4_SDA */
#define RB_SDA4_AF       8u
#define RB_A_STEP        RB_PIN(2, 8)   /* 67  PC8            TIM8_CH3 */
#define RB_A_STEP_AF     4u
#define RB_USB_DET       RB_PIN(2, 9)   /* 68  PC9            USB_DET */
#define RB_SDA2          RB_PIN(0, 8)   /* 69  PA8            I2C2_SDA */
#define RB_SDA2_AF       4u
#define RB_SCL2          RB_PIN(0, 9)   /* 70  PA9            I2C2_SCL */
#define RB_SCL2_AF       4u
#define RB_ADC_RDY       RB_PIN(0,10)   /* 71  PA10           ADC_RDY */
#define RB_USB_DM        RB_PIN(0,11)   /* 72  PA11           USB_DM */
#define RB_USB_DP        RB_PIN(0,12)   /* 73  PA12           USB_DP */
#define RB_SWDIO         RB_PIN(0,13)   /* 76  PA13           SYS_JTMS-SWDIO */
#define RB_SWCLK         RB_PIN(0,14)   /* 77  PA14           SYS_JTCK-SWCLK */
#define RB_CS3_N         RB_PIN(0,15)   /* 78  PA15           CS3_N */
#define RB_SCK3          RB_PIN(2,10)   /* 79  PC10           SPI3_SCK */
#define RB_SCK3_AF       6u
#define RB_MISO3         RB_PIN(2,11)   /* 80  PC11           SPI3_MISO */
#define RB_MISO3_AF      6u
#define RB_MOSI3         RB_PIN(2,12)   /* 81  PC12           SPI3_MOSI */
#define RB_MOSI3_AF      6u
#define RB_CAN1_RX       RB_PIN(3, 0)   /* 82  PD0            FDCAN1_RX */
#define RB_CAN1_RX_AF    9u
#define RB_CAN1_TX       RB_PIN(3, 1)   /* 83  PD1            FDCAN1_TX */
#define RB_CAN1_TX_AF    9u
#define RB_IMU_INT       RB_PIN(3, 2)   /* 84  PD2            IMU_INT */
#define RB_DO4           RB_PIN(3, 3)   /* 85  PD3            DO4 */
#define RB_DI4_N         RB_PIN(3, 4)   /* 86  PD4            DI4_N */
#define RB_TX2           RB_PIN(3, 5)   /* 87  PD5            USART2_TX */
#define RB_TX2_AF        7u
#define RB_RX2           RB_PIN(3, 6)   /* 88  PD6            USART2_RX */
#define RB_RX2_AF        7u
#define RB_FLASH_CS      RB_PIN(3, 7)   /* 89  PD7            FLASH_CS */
#define RB_DO5           RB_PIN(1, 3)   /* 90  PB3            DO5 */
#define RB_DO6           RB_PIN(1, 4)   /* 91  PB4            DO6 */
#define RB_DO7           RB_PIN(1, 5)   /* 92  PB5            DO7 */
#define RB_DO8           RB_PIN(1, 6)   /* 93  PB6            DO8 */
#define RB_ERR_5V        RB_PIN(1, 7)   /* 94  PB7            ERR_5V */
#define RB_BOOT0         RB_PIN(1, 8)   /* 95  PB8-BOOT0      BOOT0 */
#define RB_STATUS        RB_PIN(1, 9)   /* 96  PB9            STATUS */
#define RB_ERR_3V        RB_PIN(4, 0)   /* 97  PE0            ERR_3V */
#define RB_KEY_N         RB_PIN(4, 1)   /* 98  PE1            KEY_N */

#endif
