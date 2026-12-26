/* arm5_control.c 主机测试: 原样编译控制程序, 用软件模拟 1 MHz 定时器比较中断与 SysTick,
 * 运行一个完整搬运周期, 记录每个插补周期的关节指令与实际输出步数, 供与 MATLAB 轨迹对比.
 * 编译: gcc -std=c99 -O2 -I. host_test.c -o host_test.exe -lm   运行: host_test.exe > stm32_host_log.csv */
#include <stdio.h>
#include <stdlib.h>
#include "main.h"
GPIO_TypeDef gpio_b, gpio_c, gpio_d;
TIM_HandleTypeDef htim1 = {1}, htim2 = {2}, htim3 = {3}, htim4 = {4}, htim5 = {5}, htim8 = {8};
UART_HandleTypeDef huart1;
static double us_now = 0;               /* 仿真时间, us */
static int reads = 0;
static FILE *uart;
#include "../arm5_control.c"            /* 被测程序, 未作任何修改 */

static float q_last[NJ];
static int32_t tgt_last[NJ];
static long n_cmd = 0, n_late = 0;
static int32_t late_max = 0;
static double t_start = -1;
static void log_if_new_command(void)
{
    int changed = 0;
    for (int i = 0; i < NJ; i++) if (q_cmd[i] != q_last[i]) changed = 1;
    if (!changed || t_start < 0) return;
    /* 新指令已下发: 此刻 step_now 为上一插补周期结束时的输出步数, 检查是否全部发完 */
    if (n_cmd > 0) {
        int late = 0;
        for (int i = 0; i < NJ; i++) {
            int32_t d = tgt_last[i] - step_now[i]; if (d < 0) d = -d;
            if (d) late = 1; if (d > late_max) late_max = d;
        }
        n_late += late;
    }
    n_cmd++;
    printf("%ld,%.4f", n_cmd, (us_now - t_start) / 1e6);
    for (int i = 0; i < NJ; i++) printf(",%.6f", q_cmd[i]);
    for (int i = 0; i < NJ; i++) printf(",%ld", (long)step_target[i]);
    printf("\n");
    for (int i = 0; i < NJ; i++) { q_last[i] = q_cmd[i]; tgt_last[i] = step_target[i]; }
}
static void advance(double dt)          /* 推进时间并按自动重装值产生比较中断 */
{
    TIM_HandleTypeDef *const T[NJ] = {&htim1, &htim8, &htim2, &htim4, &htim5};
    log_if_new_command();
    us_now += dt;
    for (int i = 0; i < NJ; i++) {
        if (!T[i]->running) continue;
        T[i]->acc_us += dt;
        double per = (double)T[i]->arr + 1.0;
        while (T[i]->running && T[i]->acc_us >= per) { T[i]->acc_us -= per; HAL_TIM_OC_DelayElapsedCallback(T[i]); }
    }
}
HAL_StatusTypeDef HAL_TIM_OC_Start_IT(TIM_HandleTypeDef *h, uint32_t ch) { (void)ch; if (!h->running) h->acc_us = 0; h->running = 1; return HAL_OK; }
HAL_StatusTypeDef HAL_TIM_OC_Stop_IT(TIM_HandleTypeDef *h, uint32_t ch) { (void)ch; h->running = 0; return HAL_OK; }
void HAL_GPIO_WritePin(GPIO_TypeDef *g, uint16_t pin, GPIO_PinState s) { (void)g; (void)pin; (void)s; }
void HAL_GPIO_TogglePin(GPIO_TypeDef *g, uint16_t pin) { (void)g; (void)pin; }
uint32_t HAL_GetTick(void) { uint32_t t = (uint32_t)(us_now / 1000.0); advance(50.0); return t; }
void HAL_Delay(uint32_t ms) { for (uint32_t k = 0; k < ms * 20; k++) advance(50.0); }
HAL_StatusTypeDef HAL_UART_Transmit(UART_HandleTypeDef *u, uint8_t *buf, uint16_t n, uint32_t timeout)
{ (void)u; (void)timeout; fwrite(buf, 1, n, uart); return HAL_OK; }
void axis_homing(int axis) { step_now[axis] = 0; }   /* 回零: 限位处即 Home 位姿, 步数清零 */
GPIO_PinState HAL_GPIO_ReadPin(GPIO_TypeDef *g, uint16_t pin)
{
    (void)g; (void)pin;
    if (reads++ == 0) { t_start = us_now; return GPIO_PIN_RESET; }   /* 第一次: 来料到达 */
    log_if_new_command();
    fprintf(uart, "SUMMARY commands=%ld late_ticks=%ld max_missing_steps=%ld cycle_time_s=%.3f\n",
            n_cmd, n_late, (long)late_max, (us_now - t_start) / 1e6);
    fclose(uart); exit(0);                                             /* 完成一个搬运周期后结束 */
}
int main(void)
{
    uart = fopen("stm32_uart_log.txt", "w");
    printf("k,t_s,q1,q2,q3,q4,q5,step1,step2,step3,step4,step5\n");
    arm_task();
    return 1;
}
