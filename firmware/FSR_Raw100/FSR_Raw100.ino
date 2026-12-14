// XIAO nRF52840 Sense. Three module AO outputs to A0, A1, A2.
// USB only. No tare, deadband, or force conversion. Each value averages ten ADC readings.
#include <Arduino.h>
#include <Adafruit_TinyUSB.h>

const uint8_t pinsFSR[3] = {A0, A1, A2};
const uint32_t periodUs = 10000;
uint32_t nextUs, slot = 0;

uint16_t readFSR(uint8_t pin) {
  analogRead(pin);
  uint32_t sum = 0;
  for (int k = 0; k < 10; ++k) sum += analogRead(pin);
  return (sum + 5) / 10;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  analogReference(AR_INTERNAL);
  for (int i = 0; i < 3; ++i) pinMode(pinsFSR[i], INPUT);
  nextUs = micros();
}

void loop() {
  const uint32_t now = micros();
  if ((int32_t)(now - nextUs) < 0) return;
  // Skip missed slots instead of fabricating samples to fill them.
  const uint32_t skipped = (now - nextUs) / periodUs;
  slot += skipped + 1;
  nextUs += periodUs * (skipped + 1);
  uint16_t a = readFSR(pinsFSR[0]);
  uint16_t b = readFSR(pinsFSR[1]);
  uint16_t c = readFSR(pinsFSR[2]);
  if (Serial) {
    Serial.print("RAW100,"); Serial.print(slot); Serial.print(',');
    Serial.print(now); Serial.print(',');
    Serial.print(a); Serial.print(','); Serial.print(b); Serial.print(','); Serial.println(c);
  }
}
