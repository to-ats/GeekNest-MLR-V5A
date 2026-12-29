#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <stdint.h>

namespace si4732diag {
constexpr uint8_t ADDRESS = 0x11;
constexpr uint8_t CMD_GET_REV = 0x10;
constexpr uint8_t CMD_GET_STATUS = 0xE0;

struct Revision {
  uint8_t part_number;
  uint8_t firmware_major;
  uint8_t firmware_minor;
  uint8_t patch_hi;
  uint8_t patch_lo;
  uint8_t component_major;
  uint8_t component_minor;
  uint8_t chip_revision;
};

class Si4732Diag {
 public:
  explicit Si4732Diag(TwoWire& bus = Wire) : bus_(bus) {}
  bool probe();
  bool getRevision(Revision& revision, uint32_t timeout_ms = 500);
  bool getStatus(uint8_t& status, uint32_t timeout_ms = 250);
 private:
  TwoWire& bus_;
  bool sendCommand(uint8_t command);
  bool waitCts(uint32_t timeout_ms, uint8_t& status);
  bool readResponse(uint8_t* out, size_t length);
};
}
