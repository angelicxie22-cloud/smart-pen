/* XIAO nRF52840 Sense / Seeeduino nRF52 1.1.13.
 * Existing FSR modules: AO -> A0/A1/A2, shared GND; keep existing power wiring.
 * Values are baseline-subtracted ADC counts, NOT Newtons.
 * Power on with all three sensors unloaded for about 3 seconds.
 * BLE name: SmartPen-FSR. Nordic UART Service; notification payload: a,b,c\n.
 */
#include <Arduino.h>
#include <Adafruit_TinyUSB.h>
#include <bluefruit.h>

BLEUart bleuart;
const uint8_t sensorPins[3] = {A0, A1, A2};
const int threshold[3] = {5, 5, 5};
const int direction[3] = {1, 1, 1};
const int sampleCount = 10;
const int calibrationCount = 200;
const uint32_t sampleInterval = 50; // 20 samples/second for the wireless test.
int baseline[3] = {0, 0, 0};
uint32_t lastSampleTime = 0;

int readSensor(uint8_t pin) {
  analogRead(pin);
  uint32_t sum = 0;
  for (int i = 0; i < sampleCount; ++i) sum += analogRead(pin);
  return sum / sampleCount;
}

void calibrateSensors() {
  uint32_t sum[3] = {0, 0, 0};
  delay(1000);
  for (int i = 0; i < calibrationCount; ++i) {
    for (int ch = 0; ch < 3; ++ch) sum[ch] += readSensor(sensorPins[ch]);
    delay(5);
  }
  for (int ch = 0; ch < 3; ++ch) baseline[ch] = sum[ch] / calibrationCount;
}

void setup() {
  Serial.begin(115200); // No while(!Serial): works without a USB host.
  analogReadResolution(12);
  analogReference(AR_INTERNAL); // Same installed core: 3.6V ADC full scale.
  for (int ch = 0; ch < 3; ++ch) pinMode(sensorPins[ch], INPUT);
  calibrateSensors();

  Bluefruit.begin(1, 0); // One peripheral connection, no central role.
  Bluefruit.autoConnLed(false);
  Bluefruit.setName("SmartPen-FSR");
  Bluefruit.setTxPower(4);
  bleuart.begin();

  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addTxPower();
  Bluefruit.Advertising.addService(bleuart);
  Bluefruit.ScanResponse.addName();
  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(32, 244);
  Bluefruit.Advertising.setFastTimeout(30);
  Bluefruit.Advertising.start(0); // Advertise until a central connects.
  lastSampleTime = millis();
}

void loop() {
  // Explicit remote zero command; never recalibrate merely on reconnect.
  while (bleuart.available()) {
    int command = bleuart.read();
    if (command == 'z' || command == 'Z') calibrateSensors();
  }
  uint32_t now = millis();
  if ((uint32_t)(now-lastSampleTime) < sampleInterval) { delay(1); return; }
  lastSampleTime = now;

  int pressure[3];
  for (int ch = 0; ch < 3; ++ch) {
    int corrected = direction[ch] * (readSensor(sensorPins[ch])-baseline[ch]);
    pressure[ch] = corrected > threshold[ch] ? corrected : 0;
  }
  if (Serial) {
    Serial.print("FSR1:"); Serial.print(pressure[0]);
    Serial.print("\tFSR2:"); Serial.print(pressure[1]);
    Serial.print("\tFSR3:"); Serial.println(pressure[2]);
  }
  if (Bluefruit.connected() && bleuart.notifyEnabled()) {
    char packet[20]; // Max "4095,4095,4095\n" = 15 bytes; fits default BLE payload.
    int n = snprintf(packet, sizeof(packet), "%d,%d,%d\n", pressure[0], pressure[1], pressure[2]);
    bleuart.write((const uint8_t*)packet, (size_t)n);
  }
}
