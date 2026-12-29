#include <Arduino.h>
#include <Wire.h>
#include "board_v5a.h"
#include "si4732_diag.h"

static si4732diag::Si4732Diag radio;

static bool probe(uint8_t address) {
  Wire.beginTransmission(address);
  return Wire.endTransmission(true) == 0;
}

static void scanBus() {
  Serial.println("\\nI2C scan (address probes)");
  uint8_t count = 0;
  for (uint8_t a = 1; a < 127; ++a) {
    if (probe(a)) {
      ++count;
      Serial.printf("  ACK 0x%02X\\n", a);
    }
  }
  Serial.printf("Responding addresses: %u\\n", count);
  Serial.printf("Expected SI4732 0x11: %s\\n", probe(v5a::SI4732_ADDR) ? "ACK" : "NO ACK");
  Serial.printf("Expected SI5351 0x60: %s\\n", probe(v5a::SI5351_ADDR) ? "ACK" : "NO ACK");
  Serial.printf("Expected XL9555 0x20: %s\\n", probe(v5a::XL9555_ADDR) ? "ACK" : "NO ACK");
}

static void identifyAlreadyPoweredSi4732() {
  if (!radio.probe()) {
    Serial.println("SI4732: no I2C ACK at 0x11.");
    return;
  }
  si4732diag::Revision r{};
  if (!radio.getRevision(r)) {
    Serial.println("SI4732: GET_REV failed. Chip may be powered down, busy,");
    Serial.println("or command/response timing may differ on this board.");
    return;
  }
  Serial.println("SI4732 GET_REV:");
  Serial.printf("  Part number: 0x%02X\\n", r.part_number);
  Serial.printf("  Firmware: %u.%u\\n", r.firmware_major, r.firmware_minor);
  Serial.printf("  Patch: %u.%u\\n", r.patch_hi, r.patch_lo);
  Serial.printf("  Component: %u.%u\\n", r.component_major, r.component_minor);
  Serial.printf("  Chip revision: 0x%02X\\n", r.chip_revision);
}

void setup() {
  Serial.begin(115200);
  delay(800);
  Serial.println("\\nTO-ATS MI-MINO V5A reconstruction 0.4.0");
  Serial.println("No automatic radio initialization or RF switching.");
  Serial.println("Send 's' for I2C scan; send 'r' for SI4732 GET_REV.");
  Serial.printf("I2C SDA=GPIO%d, SCL=GPIO%d, %lu Hz\\n",
                v5a::I2C_SDA_PIN, v5a::I2C_SCL_PIN,
                static_cast<unsigned long>(v5a::I2C_CLOCK_HZ));
  Wire.begin(v5a::I2C_SDA_PIN, v5a::I2C_SCL_PIN, v5a::I2C_CLOCK_HZ);
  Wire.setTimeOut(50);
  scanBus();
}

void loop() {
  if (!Serial.available()) return;
  const char c = static_cast<char>(Serial.read());
  if (c == 's' || c == 'S') scanBus();
  if (c == 'r' || c == 'R') identifyAlreadyPoweredSi4732();
}
