// XIAO nRF52840 Sense | 三路 FSR 模块 AO 接 A0、A1、A2，USB 串口 115200
// 上传、复位或发送 Z 后，三片都松开约 3 秒。单位是 ADC 计数，未标定牛顿。
// P = 三条绘图曲线（默认），R = RAW100 原始记录，D = 详细记录，Z = 重新归零。
// 这里只判断软件接触状态，不控制外部模块上的指示灯。
#include <Arduino.h>
#include <Adafruit_TinyUSB.h>

const int sensorPins[3] = {A0, A1, A2};
const int direction[3] = {1, 1, 1};
const int pressThreshold[3]   = {25, 25, 25}; // 逐路设置，超过这个数才开始计数
const int releaseThreshold[3] = {15, 15, 15}; // 松手门槛要低于按下门槛
const int confirmCount = 3;                 // 连续 3 点才切换状态
const int sampleCount = 10;                 // 每个数据点平均 10 次
const int calibrationCount = 200;
const uint32_t sampleInterval = 10;          // 毫秒，目标 100 Hz
const uint32_t periodUs = sampleInterval * 1000UL;
const bool smoothPlot = true;               // false 时仅取三点中值，不做低通
const float cutoffHz = 6.0f;                // 低通单独的截止频率

struct Channel {
  int baseline;
  int raw;                                  // 10 次平均，保留底数
  int delta;                                // 扣底后，允许负数
  int older, previous;
  float smooth;
  bool active;
  int count;
  int plot;
};
Channel fsr[3] = {};
uint32_t nextUs, slot;
float alpha;
char mode = 'P';

int readSensor(int pin) {
  analogRead(pin);                          // 切换通道后先丢弃一次读数
  uint32_t sum = 0;
  for (int i = 0; i < sampleCount; ++i) sum += analogRead(pin);
  return sum / sampleCount;
}

int median3(int a, int b, int c) {
  if (a > b) { int tmp = a; a = b; b = tmp; }
  if (b > c) b = c;
  return a > b ? a : b;
}

void calibrateSensors() {
  delay(1000);
  uint32_t sums[3] = {};
  for (int i = 0; i < calibrationCount; ++i) {
    for (int ch = 0; ch < 3; ++ch) sums[ch] += readSensor(sensorPins[ch]);
    delay(5);
  }
  for (int ch = 0; ch < 3; ++ch) {
    fsr[ch] = Channel{};
    fsr[ch].baseline = sums[ch] / calibrationCount;
  }
  nextUs = micros() + periodUs;
  slot = 0;
}

void processChannel(int ch, int raw, bool gap) {
  Channel &s = fsr[ch];
  s.raw = raw;
  s.delta = direction[ch] * (raw - s.baseline);
  if (gap) {                                // 不跨漏采的时段拼连续点
    s.count = 0;
    s.older = s.previous = s.delta;
    s.smooth = s.delta;
  }

  // 一、直接用扣底值判定，保持与空载数据回放时相同的按下规则。
  bool change = s.active ? (s.delta <= releaseThreshold[ch])
                         : (s.delta > pressThreshold[ch]);
  s.count = change ? s.count + 1 : 0;
  if (s.count >= confirmCount) {
    s.active = !s.active;
    s.count = 0;
  }

  // 二、独立处理曲线。保留原始值和正负变化，不用滤波后的数据触发。
  int middle = median3(s.older, s.previous, s.delta);
  s.older = s.previous;
  s.previous = s.delta;
  s.smooth += alpha * (middle - s.smooth);
  s.plot = (s.active && s.smooth > 0) ? int(s.smooth + 0.5f) : 0;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  for (int ch = 0; ch < 3; ++ch) pinMode(sensorPins[ch], INPUT);
  // 一阶指数平滑，按目标采样频率求 -3 dB 系数。仅用于显示。
  float k = 1.0f - cosf(2.0f * PI * cutoffHz * periodUs / 1000000.0f);
  alpha = smoothPlot ? sqrtf(k*k + 2.0f*k) - k : 1.0f;
  calibrateSensors();
}

void loop() {
  while (Serial.available()) {
    int c = Serial.read();
    if (c >= 'a' && c <= 'z') c -= 'a' - 'A';
    if (c == 'Z') calibrateSensors();
    if (c == 'P' || c == 'D' || c == 'R') mode = char(c);
  }
  const uint32_t now = micros();
  if ((int32_t)(now - nextUs) < 0) return;
  uint32_t skipped = (now - nextUs) / periodUs;
  slot += skipped + 1;
  nextUs += periodUs * (skipped + 1);
  for (int ch = 0; ch < 3; ++ch) {
    processChannel(ch, readSensor(sensorPins[ch]), skipped != 0);
  }
  if (!Serial) return;
  if (mode == 'P') {
    Serial.print("FSR1:"); Serial.print(fsr[0].plot);
    Serial.print("\tFSR2:"); Serial.print(fsr[1].plot);
    Serial.print("\tFSR3:"); Serial.println(fsr[2].plot);
    return;
  }
  // R 和 D 均包含计划序号、板端采样微秒、三路未扣底 ADC。
  Serial.print(mode == 'R' ? "RAW100," : "FSRD1,");
  Serial.print(slot); Serial.print(','); Serial.print(now);
  for (auto &s : fsr) { Serial.print(','); Serial.print(s.raw); }
  if (mode == 'D') {
    for (auto &s : fsr) { Serial.print(','); Serial.print(s.delta); }
    for (auto &s : fsr) { Serial.print(','); Serial.print(s.active ? 1 : 0); }
    for (auto &s : fsr) { Serial.print(','); Serial.print(s.plot); }
  }
  Serial.println();
}
