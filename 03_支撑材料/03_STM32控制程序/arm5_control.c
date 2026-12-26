/**
 * 基于 STM32F407 的五轴搬运机械臂控制程序 (HAL 库, 由 STM32CubeMX 生成工程后加入本文件)
 *
 * 硬件分配
 *   J1~J5 闭环步进驱动器: STEP = TIM1_CH1(PE9) / TIM8_CH1(PC6) / TIM2_CH1(PA15) / TIM4_CH1(PD12) / TIM5_CH1(PA0)
 *                         (各轴独立定时器, 输出比较翻转模式产生脉冲, 最高 50 kHz)
 *                         DIR  = PD0~PD4,  EN = PD5 (低有效)
 *   限位开关 (回零)      : PC0~PC4, 低电平触发, 内部上拉
 *   夹爪舵机 PWM         : PA6 (TIM3_CH1, 50 Hz)
 *   急停按钮             : PB0 (EXTI0, 下降沿), 状态指示灯 PB1
 *   光电/接近传感器(来料) : PC5
 *   串口 USART1 115200   : 上位机监控与指令
 *
 * 运动控制: 关节空间五次多项式插补 + 笛卡尔直线插补(每 10 ms 在线解析逆解);
 *           每个插补周期计算各轴应走步数 n_i, 按 f_i = n_i / 10 ms 设置对应定时器的脉冲频率,
 *           定时器中断计数到 n_i 个脉冲后停止, 实现 "插补周期内匀速、周期间按五次多项式变速".
 */
#include "main.h"
#include <math.h>
#include <string.h>
#include <stdio.h>

/* ------------------------------- 机械参数 ------------------------------- */
#define D1   150.0f
#define A2   200.0f
#define A3   180.0f
#define D5   130.0f
#define NJ   5
#define DT   0.010f                       /* 插补周期 10 ms */
static const float STEP_PER_RAD[NJ] = {   /* 200 步/转 × 16 细分 × 减速比 / 2π */
    200*16*10 / 6.2831853f, 200*16*50 / 6.2831853f, 200*16*30 / 6.2831853f,
    200*16*10 / 6.2831853f, 200*16*5  / 6.2831853f };
static const float QMIN[NJ] = {-2.967f, 0.0f,   -2.793f, -2.356f, -3.1416f};
static const float QMAX[NJ] = { 2.967f, 3.1416f, 0.349f,  2.356f,  3.1416f};
static const float Q_HOME[NJ] = {0.0f, 1.5708f, -1.5708f, -1.5708f, 0.0f};

/* ------------------------------- 任务参数 ------------------------------- */
typedef struct { float x, y, z, yaw; } Pose;           /* 夹爪竖直向下, yaw 为绕 z 的转角 */
static const Pose PICK  = {280.0f, -160.0f,  25.0f, 0.5236f};
static const Pose PLACE = { 50.0f,  300.0f, 100.0f, 1.5708f};
#define LIFT 100.0f
#define GRIP_OPEN  1200   /* 舵机脉宽 us */
#define GRIP_CLOSE 1750

extern TIM_HandleTypeDef htim3, htim1, htim8, htim2, htim4, htim5;
static TIM_HandleTypeDef *const HTIM[NJ] = {&htim1, &htim8, &htim2, &htim4, &htim5};
#define TIM_CLK 1000000UL               /* 各脉冲定时器预分频后计数频率 1 MHz */
extern UART_HandleTypeDef huart1;

static volatile float   q_cmd[NJ];          /* 当前插补指令 (rad) */
static volatile int32_t step_target[NJ];    /* 目标步数 */
static volatile int32_t step_now[NJ];       /* 已输出步数 */
static volatile int32_t pulse_left[NJ];     /* 本周期剩余脉冲数 */
static volatile int8_t  dir_now[NJ];
static volatile uint8_t estop = 0;

/* ------------------------------- 逆运动学 ------------------------------- */
/* 夹爪竖直向下 (phi=-90°) 时的几何法解析逆解, 返回 0 表示可达 */
static int ik5(const Pose *p, float q[NJ])
{
    float q1 = atan2f(p->y, p->x);
    float rw = sqrtf(p->x * p->x + p->y * p->y);
    float zw = p->z + D5 - D1;                    /* 腕心 = TCP + d5 * (0,0,1) */
    float D  = (rw * rw + zw * zw - A2 * A2 - A3 * A3) / (2.0f * A2 * A3);
    if (fabsf(D) > 1.0f) return -1;
    float q3 = -acosf(D);                         /* 肘部向上 */
    float q2 = atan2f(zw, rw) - atan2f(A3 * sinf(q3), A2 + A3 * cosf(q3));
    float q4 = -1.5708f - q2 - q3;
    float q5 = q1 - p->yaw;                       /* 腕部回转使夹爪与货箱对正 */
    q5 = atan2f(sinf(q5), cosf(q5));
    q[0] = q1; q[1] = q2; q[2] = q3; q[3] = q4; q[4] = q5;
    for (int i = 0; i < NJ; i++)
        if (q[i] < QMIN[i] || q[i] > QMAX[i]) return -2;
    return 0;
}

static inline float quintic(float s)              /* s∈[0,1], 起止速度/加速度为零 */
{
    return s * s * s * (10.0f + s * (-15.0f + 6.0f * s));
}

/* 关节指令 -> 本插补周期各轴脉冲数与脉冲频率 */
static void set_joint(const float q[NJ])
{
    for (int i = 0; i < NJ; i++) {
        q_cmd[i] = q[i];
        step_target[i] = (int32_t)lroundf((q[i] - Q_HOME[i]) * STEP_PER_RAD[i]);
        int32_t n = step_target[i] - step_now[i];
        if (n == 0 || estop) { HAL_TIM_OC_Stop_IT(HTIM[i], TIM_CHANNEL_1); continue; }
        dir_now[i] = (n > 0) ? 1 : -1;
        HAL_GPIO_WritePin(GPIOD, (uint16_t)(1u << i), n > 0 ? GPIO_PIN_SET : GPIO_PIN_RESET);
        pulse_left[i] = (n > 0) ? n : -n;
        uint32_t f = (uint32_t)(pulse_left[i] / DT);               /* 步/秒 */
        uint32_t arr = TIM_CLK / (2u * f);                         /* 翻转模式: 两次翻转一个脉冲 */
        if (arr < 10) arr = 10;                                    /* 限制最高 50 kHz */
        __HAL_TIM_SET_AUTORELOAD(HTIM[i], arr - 1);
        HAL_TIM_OC_Start_IT(HTIM[i], TIM_CHANNEL_1);
    }
}

static void wait_tick(void)                      /* 等待一个插补周期, 急停时挂起 */
{
    uint32_t t0 = HAL_GetTick();
    while (HAL_GetTick() - t0 < (uint32_t)(DT * 1000)) { }
    while (estop) { HAL_GPIO_TogglePin(GPIOB, GPIO_PIN_1); HAL_Delay(200); }
}

/* 关节空间五次多项式插补 */
static void move_joint(const float q1[NJ], float T)
{
    float q0[NJ], q[NJ];
    for (int i = 0; i < NJ; i++) q0[i] = q_cmd[i];
    int n = (int)(T / DT);
    for (int k = 1; k <= n; k++) {
        float s = quintic((float)k / n);
        for (int i = 0; i < NJ; i++) q[i] = q0[i] + (q1[i] - q0[i]) * s;
        set_joint(q); wait_tick();
    }
}

/* 笛卡尔空间竖直直线插补, 每个周期在线逆解 */
static int move_line(const Pose *a, const Pose *b, float T)
{
    float q[NJ]; Pose p = *a;
    int n = (int)(T / DT);
    for (int k = 1; k <= n; k++) {
        float s = quintic((float)k / n);
        p.x = a->x + (b->x - a->x) * s; p.y = a->y + (b->y - a->y) * s; p.z = a->z + (b->z - a->z) * s;
        if (ik5(&p, q) != 0) return -1;
        set_joint(q); wait_tick();
    }
    return 0;
}

static void gripper(uint16_t us)
{
    __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_1, us);
    HAL_Delay(600);
}

static void report(const char *s)
{
    char buf[96];
    int n = snprintf(buf, sizeof buf, "[%lu ms] %s q=%.1f,%.1f,%.1f,%.1f,%.1f\r\n", HAL_GetTick(), s,
                     q_cmd[0] * 57.3f, q_cmd[1] * 57.3f, q_cmd[2] * 57.3f, q_cmd[3] * 57.3f, q_cmd[4] * 57.3f);
    HAL_UART_Transmit(&huart1, (uint8_t *)buf, n, 50);
}

/* 依次回零: 各轴低速向限位开关运动, 触发后记为零位并移动到 Home */
extern void axis_homing(int axis);

/* ------------------------------- 主任务 ------------------------------- */
void arm_task(void)
{
    float qa[NJ], qb[NJ];
    Pose pa_up = PICK, pb_up = PLACE;
    pa_up.z += LIFT; pb_up.z += LIFT;

    for (int i = 0; i < NJ; i++) axis_homing(i);
    set_joint(Q_HOME); gripper(GRIP_OPEN); report("HOME");

    if (ik5(&pa_up, qa) || ik5(&pb_up, qb)) { report("TARGET UNREACHABLE"); return; }

    while (1) {
        while (HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_5) == GPIO_PIN_SET) { }   /* 等待来料信号 */
        report("PART DETECTED");
        move_joint(qa, 2.0f);              report("ABOVE PICK");
        move_line(&pa_up, &PICK, 1.2f);
        gripper(GRIP_CLOSE);               report("GRASPED");
        move_line(&PICK, &pa_up, 1.2f);
        move_joint(qb, 2.5f);              report("ABOVE PLACE");          /* 同时 J5 旋转对正 */
        move_line(&pb_up, &PLACE, 1.2f);
        gripper(GRIP_OPEN);                report("RELEASED");
        move_line(&PLACE, &pb_up, 1.2f);
        move_joint(Q_HOME, 2.0f);          report("HOME");
    }
}

/* 脉冲定时器比较中断: 每两次翻转计一步, 本周期脉冲发完即停止 */
void HAL_TIM_OC_DelayElapsedCallback(TIM_HandleTypeDef *htim)
{
    static uint8_t half[NJ];
    for (int i = 0; i < NJ; i++) {
        if (htim != HTIM[i]) continue;
        if (++half[i] < 2) return;
        half[i] = 0;
        step_now[i] += dir_now[i];
        if (--pulse_left[i] <= 0) HAL_TIM_OC_Stop_IT(htim, TIM_CHANNEL_1);
        return;
    }
}

/* 急停: 立即停止脉冲输出并禁用驱动器, 再次按下恢复 */
void HAL_GPIO_EXTI_Callback(uint16_t pin)
{
    if (pin == GPIO_PIN_0) {
        estop = !estop;
        HAL_GPIO_WritePin(GPIOD, GPIO_PIN_5, estop ? GPIO_PIN_SET : GPIO_PIN_RESET);
    }
}
