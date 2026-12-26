/* 主机测试用 HAL 桩头文件: 只声明 arm5_control.c 用到的类型、宏和函数, 不含任何硬件代码 */
#ifndef MAIN_H_HOST_STUB
#define MAIN_H_HOST_STUB
#include <stdint.h>
typedef struct { int id; uint32_t arr; uint32_t ccr; int running; double acc_us; } TIM_HandleTypeDef;
typedef struct { int id; } UART_HandleTypeDef;
typedef struct { int id; } GPIO_TypeDef;
typedef enum { GPIO_PIN_RESET = 0, GPIO_PIN_SET } GPIO_PinState;
typedef enum { HAL_OK = 0 } HAL_StatusTypeDef;
extern GPIO_TypeDef gpio_b, gpio_c, gpio_d;
#define GPIOB (&gpio_b)
#define GPIOC (&gpio_c)
#define GPIOD (&gpio_d)
#define GPIO_PIN_0 0x0001u
#define GPIO_PIN_1 0x0002u
#define GPIO_PIN_5 0x0020u
#define TIM_CHANNEL_1 0u
#define __HAL_TIM_SET_AUTORELOAD(h, v) ((h)->arr = (uint32_t)(v))
#define __HAL_TIM_SET_COMPARE(h, ch, v) ((h)->ccr = (uint32_t)(v))
HAL_StatusTypeDef HAL_TIM_OC_Start_IT(TIM_HandleTypeDef *h, uint32_t ch);
HAL_StatusTypeDef HAL_TIM_OC_Stop_IT(TIM_HandleTypeDef *h, uint32_t ch);
void HAL_GPIO_WritePin(GPIO_TypeDef *g, uint16_t pin, GPIO_PinState s);
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef *g, uint16_t pin);
void HAL_GPIO_TogglePin(GPIO_TypeDef *g, uint16_t pin);
uint32_t HAL_GetTick(void);
void HAL_Delay(uint32_t ms);
HAL_StatusTypeDef HAL_UART_Transmit(UART_HandleTypeDef *u, uint8_t *buf, uint16_t n, uint32_t timeout);
#endif
