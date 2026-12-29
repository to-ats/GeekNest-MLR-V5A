#include "si4732_diag.h"

namespace si4732diag {

bool Si4732Diag::probe() {
  bus_.beginTransmission(ADDRESS);
  return bus_.endTransmission(true) == 0;
}

bool Si4732Diag::sendCommand(uint8_t command) {
  bus_.beginTransmission(ADDRESS);
  if (bus_.write(command) != 1) return false;
  return bus_.endTransmission(true) == 0;
}

bool Si4732Diag::waitCts(uint32_t timeout_ms, uint8_t& status) {
  const uint32_t started = millis();
  do {
    const size_t n = bus_.requestFrom(static_cast<int>(ADDRESS), 1,
                                      static_cast<int>(true));
    if (n == 1 && bus_.available() >= 1) {
      status = static_cast<uint8_t>(bus_.read());
      if (status & 0x80) return true;
      if (status & 0x40) return false;
    }
    delay(2);
  } while (static_cast<uint32_t>(millis() - started) < timeout_ms);
  return false;
}

bool Si4732Diag::readResponse(uint8_t* out, size_t length) {
  if (out == nullptr || length == 0 || length > 16) return false;
  const size_t wanted = length + 1;
  const size_t n = bus_.requestFrom(static_cast<int>(ADDRESS),
                                    static_cast<int>(wanted),
                                    static_cast<int>(true));
  if (n != wanted || bus_.available() < static_cast<int>(wanted)) {
    while (bus_.available()) (void)bus_.read();
    return false;
  }
  const uint8_t status = static_cast<uint8_t>(bus_.read());
  if ((status & 0x80) == 0 || (status & 0x40) != 0) {
    while (bus_.available()) (void)bus_.read();
    return false;
  }
  for (size_t i = 0; i < length; ++i)
    out[i] = static_cast<uint8_t>(bus_.read());
  return true;
}

bool Si4732Diag::getRevision(Revision& revision, uint32_t timeout_ms) {
  if (!sendCommand(CMD_GET_REV)) return false;
  uint8_t status = 0;
  if (!waitCts(timeout_ms, status)) return false;
  uint8_t data[8] = {};
  if (!readResponse(data, sizeof(data))) return false;

  revision.part_number = data[0];
  revision.firmware_major = data[1];
  revision.firmware_minor = data[2];
  revision.patch_hi = data[3];
  revision.patch_lo = data[4];
  revision.component_major = data[5];
  revision.component_minor = data[6];
  revision.chip_revision = data[7];
  return true;
}

bool Si4732Diag::getStatus(uint8_t& status, uint32_t timeout_ms) {
  if (!sendCommand(CMD_GET_STATUS)) return false;
  return waitCts(timeout_ms, status);
}
}
