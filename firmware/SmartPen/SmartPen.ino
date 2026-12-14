#include <Arduino.h>
#include <Wire.h>
#include <LSM6DS3.h>
#include <math.h>

// Verified build target: Seeeduino:nrf52:xiaonRF52840Sense (core 1.1.13).
// Each channel: 3V3 -- FSR400 -- ADC node -- 10k ohm -- GND.
LSM6DS3 imu(I2C_MODE, 0x6A);
const uint8_t pressurePins[3] = {A0, A1, A2};
float gravity[3] = {0, 0, 1}, penAxis[3], gyroBias[3] = {0, 0, 0};
bool axisCalibrated = false;
uint32_t lastSample = 0, lastPrint = 0;

float length3(const float *v) {
  return sqrtf(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]);
}
bool normalize3(float *v) {
  float n = length3(v);
  if (!isfinite(n) || n < 0.001f) return false;
  for (int i=0; i<3; ++i) v[i] /= n;
  return true;
}
void readMotion(float *a, float *w) {
  a[0]=imu.readFloatAccelX(); a[1]=imu.readFloatAccelY(); a[2]=imu.readFloatAccelZ();
  w[0]=imu.readFloatGyroX(); w[1]=imu.readFloatGyroY(); w[2]=imu.readFloatGyroZ();
}
void calibrateVertical() {
  Serial.println("# Hold PEN VERTICAL and STILL. Calibration starts in 3 seconds.");
  delay(3000);
  float sumA[3]={0,0,0}, sumW[3]={0,0,0};
  bool stable = true;
  for (int k=0; k<200; ++k) {
    float a[3], w[3]; readMotion(a,w);
    float n=length3(a);
    if (!isfinite(n) || n<0.9f || n>1.1f || length3(w)>5.0f) stable=false;
    for (int j=0;j<3;++j) { sumA[j]+=a[j]; sumW[j]+=w[j]; }
    delay(10);
  }
  if (!stable || !normalize3(sumA)) {
    Serial.println("# Calibration rejected: movement / invalid IMU. Hold still; send V again.");
  } else {
    for (int j=0;j<3;++j) {
      penAxis[j]=gravity[j]=sumA[j]; gyroBias[j]=sumW[j]/200.0f;
    }
    axisCalibrated=true;
    Serial.println("# Calibrated. Vertical=90 deg; horizontal=0 deg. Mount must not move.");
  }
  lastSample=micros();
}
int readPressure(uint8_t pin) {
  analogRead(pin); // Discard first conversion after channel switching.
  uint32_t sum=0;
  for (int k=0;k<8;++k) sum+=analogRead(pin);
  return (sum+4)/8;
}
void setup() {
  Serial.begin(115200);
  uint32_t started=millis();
  while (!Serial && millis()-started<5000) delay(10);
  analogReadResolution(12);
  analogReference(AR_INTERNAL); // This core: 0.6 V * 6 = 3.6 V ADC full scale.
  for (int i=0;i<3;++i) pinMode(pressurePins[i],INPUT);
  if (imu.begin()!=0) {
    while (true) { Serial.println("# ERROR: IMU not found. Select the Sense board."); delay(1000); }
  }
  float w[3]; readMotion(gravity,w);
  if (!normalize3(gravity)) { gravity[0]=0; gravity[1]=0; gravity[2]=1; }
  Serial.println("# SmartPen ready. FSR values are RAW ADC, NOT Newtons or pressure units.");
  Serial.println("# Fix board to pen, hold pen vertical, send V to calibrate (RAM only).");
  Serial.println("ms,fsr1_raw,fsr2_raw,fsr3_raw,elevation_deg,accel_g,axis_calibrated");
  lastSample=micros();
}
void loop() {
  while (Serial.available()) {
    char c=Serial.read(); if (c=='V' || c=='v') calibrateVertical();
  }
  uint32_t now=micros();
  if ((uint32_t)(now-lastSample)<10000) return;
  float dt=(uint32_t)(now-lastSample)*1e-6f; lastSample=now;
  float a[3], w[3]; readMotion(a,w);
  float accelNorm=length3(a);
  bool accelOK=isfinite(accelNorm) && accelNorm>0.85f && accelNorm<1.15f;
  // Gravity vector in board coordinates: dg/dt = g cross angular_velocity.
  for (int j=0;j<3;++j) w[j]=(w[j]-gyroBias[j])*DEG_TO_RAD;
  if (dt<0.1f) {
    float dg[3]={gravity[1]*w[2]-gravity[2]*w[1],
                 gravity[2]*w[0]-gravity[0]*w[2],
                 gravity[0]*w[1]-gravity[1]*w[0]};
    for (int j=0;j<3;++j) gravity[j]+=dg[j]*dt;
    normalize3(gravity);
  }
  if (accelOK && normalize3(a)) {
    float blend=dt/(0.5f+dt);
    for (int j=0;j<3;++j) gravity[j]=(1-blend)*gravity[j]+blend*a[j];
    normalize3(gravity);
  }
  if ((uint32_t)(millis()-lastPrint)<50) return; // Output about 20 rows/s.
  lastPrint=millis();
  Serial.print(lastPrint);
  for (int j=0;j<3;++j) { Serial.print(','); Serial.print(readPressure(pressurePins[j])); }
  Serial.print(',');
  if (axisCalibrated) {
    float d=fabsf(gravity[0]*penAxis[0]+gravity[1]*penAxis[1]+gravity[2]*penAxis[2]);
    Serial.print(asinf(fminf(d,1.0f))*RAD_TO_DEG,1);
  } else Serial.print("nan");
  Serial.print(','); Serial.print(accelNorm,3);
  Serial.print(','); Serial.println(axisCalibrated ? 1 : 0);
}
