/*
 * 四自由度桌面搬运机械臂控制程序 (Arduino Uno)
 * 功能: 超声波检测 A 工位来料 -> 逆运动学求解 -> 五次多项式插补 -> 抓取 -> 转运 -> B 工位码垛(3 层)
 * 接线:
 *   D3  底座舵机 J1 (MG996R)     D5  肩部舵机 J2 (DS3218)
 *   D6  肘部舵机 J3 (MG996R)     D9  腕部舵机 J4 (MG90S)
 *   D10 夹爪舵机 (MG90S)
 *   D7  HC-SR04 Trig            D8  HC-SR04 Echo
 *   D2  启动/暂停按键 (接 GND, 内部上拉)
 *   D13 运行指示灯
 * 舵机电源: 6 V / 5 A 独立电源, 与 Arduino 共地
 */
#include <Servo.h>
#include <math.h>

// ---------- 机械参数 (mm) ----------
const float D1 = 75.0, LA2 = 120.0, LA3 = 120.0, LA4 = 90.0;
// 舵机角 = 关节角 + OFFSET
const float OFFSET[4] = {90.0, 0.0, 150.0, 135.0};
const float QMIN[4] = {-90, 0, -150, -135};
const float QMAX[4] = {90, 180, 30, 45};

// ---------- 引脚 ----------
const uint8_t SERVO_PIN[4] = {3, 5, 6, 9};
const uint8_t GRIP_PIN = 10, TRIG = 7, ECHO = 8, BTN = 2, LED = 13;
const int GRIP_OPEN = 40, GRIP_CLOSE = 100;      // 夹爪舵机角度 (°)

// ---------- 任务点 (mm) ----------
const float PA[3] = {180.0, -90.0, 15.0};        // 取料点 A
const float PB[3] = {110.0, 150.0, 15.0};        // 放料点 B (第 1 层)
const float LIFT_A = 60.0, LIFT_B = 60.0;        // 抬升高度
const float BLOCK_H = 30.0;                      // 物块高度 -> 码垛层高
const uint8_t MAX_LAYER = 3;
const float DETECT_MM = 60.0;                    // 来料判定距离

Servo sv[4], grip;
float qNow[4] = {0, 90, -90, -90};               // 当前关节角 (°), Home 位姿
const float Q_HOME[4] = {0, 90, -90, -90};

enum State { IDLE, WAIT_PART, PICK, TRANSFER, PLACE, RETURN_HOME, DONE };
State state = IDLE;
uint8_t layer = 0;
volatile bool runFlag = false;

// ---------------- 底层: 角度 -> 脉宽 ----------------
void writeJoint(uint8_t i, float qDeg) {
  qDeg = constrain(qDeg, QMIN[i], QMAX[i]);
  float s = qDeg + OFFSET[i];                           // 0~180°
  int us = (int)(544.0 + s * (2400.0 - 544.0) / 180.0 + 0.5);  // 1 µs ≈ 0.097°
  sv[i].writeMicroseconds(us);
}

// ---------------- 逆运动学 (几何法, 末端竖直向下 phi=-90°) ----------------
bool ik(const float p[3], float q[4], float phiDeg = -90.0) {
  float phi = phiDeg * DEG_TO_RAD;
  float q1 = atan2(p[1], p[0]);
  float r = sqrt(p[0] * p[0] + p[1] * p[1]);
  float rw = r - LA4 * cos(phi);
  float zw = p[2] - D1 - LA4 * sin(phi);
  float D = (rw * rw + zw * zw - LA2 * LA2 - LA3 * LA3) / (2 * LA2 * LA3);
  if (fabs(D) > 1.0) return false;                      // 不可达
  float q3 = -acos(D);                                  // 肘部向上
  float q2 = atan2(zw, rw) - atan2(LA3 * sin(q3), LA2 + LA3 * cos(q3));
  float q4 = phi - q2 - q3;
  q[0] = q1 * RAD_TO_DEG; q[1] = q2 * RAD_TO_DEG;
  q[2] = q3 * RAD_TO_DEG; q[3] = q4 * RAD_TO_DEG;
  for (uint8_t i = 0; i < 4; i++)
    if (q[i] < QMIN[i] || q[i] > QMAX[i]) return false; // 超限位
  return true;
}

// 五次多项式时间律 s(τ)=10τ³-15τ⁴+6τ⁵, 起止速度、加速度均为 0
float quintic(float tau) {
  return tau * tau * tau * (10 + tau * (-15 + 6 * tau));
}

// 关节空间插补运动
void moveJoint(const float qT[4], float T_ms) {
  float q0[4];
  memcpy(q0, qNow, sizeof(q0));
  unsigned long t0 = millis();
  float tau = 0;
  while (tau < 1.0) {
    tau = min(1.0f, (millis() - t0) / T_ms);
    float s = quintic(tau);
    for (uint8_t i = 0; i < 4; i++) {
      qNow[i] = q0[i] + (qT[i] - q0[i]) * s;
      writeJoint(i, qNow[i]);
    }
    delay(10);                                          // 100 Hz 插补周期
  }
}

// 笛卡尔直线插补 (竖直升降), 每个插补点在线逆解
bool moveLine(const float p0[3], const float p1[3], float T_ms) {
  unsigned long t0 = millis();
  float tau = 0, p[3], q[4];
  while (tau < 1.0) {
    tau = min(1.0f, (millis() - t0) / T_ms);
    float s = quintic(tau);
    for (uint8_t k = 0; k < 3; k++) p[k] = p0[k] + (p1[k] - p0[k]) * s;
    if (!ik(p, q)) return false;
    for (uint8_t i = 0; i < 4; i++) { qNow[i] = q[i]; writeJoint(i, q[i]); }
    delay(10);
  }
  return true;
}

bool moveTo(const float p[3], float T_ms) {
  float q[4];
  if (!ik(p, q)) { Serial.println(F("[ERR] 目标不可达")); return false; }
  moveJoint(q, T_ms);
  return true;
}

float readDistance() {                                  // HC-SR04 测距 (mm)
  digitalWrite(TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long us = pulseIn(ECHO, HIGH, 30000UL);
  return us == 0 ? 9999.0 : us * 0.343 / 2.0;
}

void onButton() {                                       // 按键中断: 启动/暂停
  static unsigned long last = 0;
  if (millis() - last > 200) { runFlag = !runFlag; last = millis(); }
}

void printState(const __FlashStringHelper *s) {
  Serial.print(F("[STATE] ")); Serial.print(s);
  Serial.print(F("  layer=")); Serial.println(layer);
}

void setup() {
  Serial.begin(115200);
  for (uint8_t i = 0; i < 4; i++) { sv[i].attach(SERVO_PIN[i], 544, 2400); writeJoint(i, Q_HOME[i]); }
  grip.attach(GRIP_PIN, 544, 2400); grip.write(GRIP_OPEN);
  pinMode(TRIG, OUTPUT); pinMode(ECHO, INPUT);
  pinMode(BTN, INPUT_PULLUP); pinMode(LED, OUTPUT);
  attachInterrupt(digitalPinToInterrupt(BTN), onButton, FALLING);
  Serial.println(F("搬运机械臂就绪, 按下按键开始"));
}

void loop() {
  digitalWrite(LED, runFlag);
  if (!runFlag && state != DONE) { state = IDLE; delay(20); return; }

  float pA[3], pAup[3], pB[3], pBup[3];
  memcpy(pA, PA, sizeof(pA));
  memcpy(pAup, PA, sizeof(pAup)); pAup[2] += LIFT_A;
  memcpy(pB, PB, sizeof(pB));     pB[2] += layer * BLOCK_H;       // 码垛层高
  memcpy(pBup, pB, sizeof(pBup)); pBup[2] += LIFT_B;

  switch (state) {
    case IDLE:
      printState(F("IDLE -> WAIT_PART"));
      state = WAIT_PART;
      break;

    case WAIT_PART: {
      float d = readDistance();
      if (d < DETECT_MM) { printState(F("检测到物料")); state = PICK; }
      delay(50);
      break;
    }

    case PICK:
      printState(F("PICK"));
      grip.write(GRIP_OPEN);
      moveTo(pAup, 1500);                 // 关节空间移至 A 上方
      moveLine(pAup, pA, 1000);           // 竖直下降
      grip.write(GRIP_CLOSE); delay(500); // 夹紧
      moveLine(pA, pAup, 1000);           // 竖直提升
      state = TRANSFER;
      break;

    case TRANSFER:
      printState(F("TRANSFER"));
      moveTo(pBup, 2000);
      state = PLACE;
      break;

    case PLACE:
      printState(F("PLACE"));
      moveLine(pBup, pB, 1000);
      grip.write(GRIP_OPEN); delay(500);  // 松开
      moveLine(pB, pBup, 1000);
      layer++;
      state = RETURN_HOME;
      break;

    case RETURN_HOME:
      printState(F("RETURN_HOME"));
      moveJoint(Q_HOME, 1500);
      if (layer >= MAX_LAYER) { state = DONE; printState(F("码垛完成")); }
      else state = WAIT_PART;
      break;

    case DONE:
      runFlag = false;
      digitalWrite(LED, LOW);
      delay(100);
      break;
  }
}
