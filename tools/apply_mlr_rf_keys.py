#!/usr/bin/env python3
"""Restore upstream SI4732 AM reception defaults for a controlled RF comparison."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

si_settings = upstream / "src" / "drivers" / "si473x" / "settings.h"
source = si_settings.read_text()
auto_table = "static const si473x_bandwidth_t am[] = {{0,2},{1000,4},{1800,5},{2000,3},{2500,6},{3000,2},{4000,1},{6000,0}};"
original_table = "static const si473x_bandwidth_t am[] = {{1000,4},{1800,5},{2000,3},{2500,6},{3000,2},{4000,1},{6000,0}};"
if auto_table in source:
    source = source.replace(auto_table, original_table, 1)
elif original_table not in source:
    raise SystemExit("Cannot identify AM bandwidth table")
source = source.replace("*count = mode == SI473X_FM ? 5 : si473x_is_ssb(mode) ? 6 : 8;",
                        "*count = mode == SI473X_FM ? 5 : si473x_is_ssb(mode) ? 6 : 7;", 1)
si_settings.write_text(source)

settings = upstream / "src" / "radio" / "saved_settings.c"
source = settings.read_text()
source = source.replace(
    "static const si473x_reception_t reception[4] = {{0, -1, 16}, {0, -1, 0}, {3, -1, 0}, {3, -1, 0}};",
    "static const si473x_reception_t reception[4] = {{0, -1, 16}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};", 1)
source = source.replace("bytes[4] = 4;", "bytes[4] = 5;", 1)
source = source.replace("(bytes[4] < 1 || bytes[4] > 4)", "(bytes[4] < 1 || bytes[4] > 5)", 1)
migration_anchor = "  if (!valid(&candidate)) return false;"
migration = """  if (bytes[4] == 4) {
    // v4 inserted AUTO at index 0: map it to the original 3 kHz default;
    // shift all previous manual filter indices back by one.
    uint8_t v4_am = candidate.reception[SI473X_AM].bandwidth;
    if (v4_am >= 8) return false;
    candidate.reception[SI473X_AM].bandwidth = v4_am == 0 ? 4 : v4_am - 1;
  }
  if (!valid(&candidate)) return false;"""
if migration_anchor in source:
    source = source.replace(migration_anchor, migration, 1)
elif "uint8_t v4_am" not in source:
    raise SystemExit("Cannot locate NVS migration point")
settings.write_text(source)

receiver = upstream / "src" / "app" / "receiver.c"
r = receiver.read_text()
r = r.replace(
    "static si473x_reception_t reception[4] = {{0, -1, 16}, {0, -1, 0}, {3, -1, 0}, {3, -1, 0}};",
    "static si473x_reception_t reception[4] = {{0, -1, 16}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};", 1)
helper_start = r.find("static si473x_reception_t effective_settings(void) {")
if helper_start >= 0:
    helper_end = r.find("\n}", helper_start)
    if helper_end < 0:
        raise SystemExit("Cannot close effective_settings() helper")
    r = r[:helper_start] + r[helper_end + 2:]
r = r.replace("const si473x_reception_t effective = effective_settings();",
              "const si473x_reception_t effective = *settings();", 1)
if "RX-APPLY mode=" not in r:
    old = "if (!si473x_set_reception(&chip, settings())) fail(); else reception_dirty = false;"
    new = """const si473x_reception_t effective = *settings();
      serial_printf("RX-APPLY mode=%s bw=%u gain=%d softmute=%u\\n",
                    si473x_mode_name(radio_model_mode(&model)), effective.bandwidth,
                    effective.gain, effective.soft_mute_db);
      if (!si473x_set_reception(&chip, &effective)) {
        serial_printf("RX-APPLY-FAIL mode=%s error=%s\\n",
                      si473x_mode_name(radio_model_mode(&model)), si473x_error_text(&chip));
        fail();
      } else {
        reception_dirty = false;
        serial_printf("RX-APPLY-OK mode=%s bw_hz=%lu\\n",
                      si473x_mode_name(radio_model_mode(&model)), (unsigned long)chip.bandwidth_hz);
      }"""
    if old not in r:
        raise SystemExit("Cannot find reception apply call for controlled comparison")
    r = r.replace(old, new, 1)
receiver.write_text(r)

driver_test = upstream / "test" / "native" / "driver_test.c"
source = driver_test.read_text()
source = source.replace("reception(chip, 1, 37, 8)", "reception(chip, 0, 37, 8)", 1)
driver_test.write_text(source)

# Validate the intended physical mapping: A selects preset banks, B/C change volume.
r = receiver.read_text()
if "const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);" not in r:
    raise SystemExit("V5A B/C volume key binding changed")
if "mlr_channel_bank_turn(1);" not in r or "BOARD_KEY_A" not in r:
    raise SystemExit("Red side-key A is not configured for preset-bank selection")

print("RF comparison profile restored; red key selects preset banks and B/C remain volume controls.")
