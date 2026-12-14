/*
 * Three-channel resistive pressure sensor test (raw ADC, not calibrated force).
 * Board: Seeed XIAO nRF52840 Sense
 * Verified target: Seeeduino:nrf52:xiaonRF52840Sense, core 1.1.13.
 * Wiring per channel: 3V3 -- sensor -- ADC node -- 10k ohm -- GND.
 * ADC nodes: A0, A1, A2. Do not connect the three nodes together.
 */
#include <Arduino.h>
#include <Adafruit_TinyUSB.h>  // Explicitly include the USB Serial implementation.

const uint8_t FSR_PINS[3] = {A0, A1, A2};
const uint8_t CHANNELS = 3;  // Change to 1 when only A0 is wired.
const uint8_t SAMPLES = 8;
const uint16_t ADC_MAX = 4095;
// For this nRF52 core, AR_INTERNAL is 0.6 V reference x 6 = 3.6 V.
// This is the ADC scale, NOT permission to apply 3.6 V to a pin.
const float ADC_FULL_SCALE_V = 3.6f;
const uint8_t OUTPUT_MODE = 1;  // 1: Serial Plotter; 0: detailed text.
// Reference lines stabilize Arduino's automatic scale while data stay in range.
// Its built-in 5% margin means these do NOT strictly lock its axis to 0..300.
// Use output/FSR_Fixed_Plotter.py for an exact 0..300 display without clipping data.
const bool SHOW_REFERENCE_LINES = true;

void setup() {
  analogReadResolution(12);
  analogReference(AR_INTERNAL);
  for (uint8_t i = 0; i < CHANNELS; ++i) {
    pinMode(FSR_PINS[i], INPUT);
  }
  Serial.begin(115200);
  const uint32_t start = millis();
  while (!Serial && (uint32_t)(millis() - start) < 5000) {
    delay(10);
  }
}

uint16_t readAverage(uint8_t pin) {
  analogRead(pin);  // Discard first reading after changing channels.
  uint32_t sum = 0;
  for (uint8_t i = 0; i < SAMPLES; ++i) {
    sum += analogRead(pin);
    delayMicroseconds(200);
  }
  return (uint16_t)((sum + SAMPLES / 2) / SAMPLES);
}

void loop() {
  if (!Serial) {
    delay(20);
    return;
  }
  for (uint8_t i = 0; i < CHANNELS; ++i) {
    const uint16_t raw = readAverage(FSR_PINS[i]);
    if (OUTPUT_MODE == 1) {
      // Arduino Serial Plotter recognizes label:value pairs.
      Serial.print("FSR");
      Serial.print(i + 1);
      Serial.print(':');
      Serial.print(raw);
      if (i + 1 < CHANNELS) Serial.print('\t');
    } else {
      const float voltage = raw * ADC_FULL_SCALE_V / ADC_MAX;
      Serial.print("FSR");
      Serial.print(i + 1);
      Serial.print("  raw=");
      Serial.print(raw);
      Serial.print("  voltage=");
      Serial.print(voltage, 3);
      Serial.println(" V");
    }
  }
  if (OUTPUT_MODE == 1 && SHOW_REFERENCE_LINES) {
    Serial.print("\tMin:0\tMax:300");
  }
  Serial.println();
  delay(50);
}
