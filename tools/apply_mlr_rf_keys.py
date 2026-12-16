#!/usr/bin/env python3
"""Band-aware AM bandwidth defaults and safe V5A side-key verification."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

# Put AUTO at index 0; keep the existing manual filter order after it.
si_settings = upstream / "src" / "drivers" / "si473x" / "settings.h"
si_source = si_settings.read_text()
old_am = "static const si473x_bandwidth_t am[] = {{1000,4},{1800,5},{2000,3},{2500,6},{3000,2},{4000,1},{6000,0}};"
new_am = "static const si473x_bandwidth_t am[] = {{0,2},{1000,4},{1800,5},{2000,3},{2500,6},{3000,2},{4000,1},{6000,0}};"
if old_am in si_source:
    si_source = si_source.replace(old_am, new_am, 1)
elif new_am not in si_source:
    raise SystemExit("Cannot find expected AM bandwidth table; refusing to guess filter codes")
si_settings.write_text(si_source)
old_count = "*count = mode == SI473X_FM ? 5 : si473x_is_ssb(mode) ? 6 : 7;"
new_count = "*count = mode == SI473X_FM ? 5 : si473x_is_ssb(mode) ? 6 : 8;"
if old_count in si_source:
    si_source = si_source.replace(old_count, new_count, 1)
elif new_count not in si_source:
    raise SystemExit("Cannot find AM bandwidth count; refusing to leave AUTO unreachable")
si_settings.write_text(si_source)

# AM defaults to AUTO, AGC AUTO and soft mute OFF; preserve the FM soft-mute default.
settings = upstream / "src" / "radio" / "saved_settings.c"
source = settings.read_text()
old_default = "static const si473x_reception_t reception[4] = {{0, -1, 16}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
new_default = "static const si473x_reception_t reception[4] = {{0, -1, 16}, {0, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
if old_default in source:
    source = source.replace(old_default, new_default, 1)
elif new_default not in source:
    raise SystemExit("Cannot find expected AM default reception preset")

# Version 4 inserts AM AUTO at index 0. Migrate old settings without
# shifting old manual indices by one and preserving their selected filter values.
if "bytes[4] = 3;" in source:
    source = source.replace("bytes[4] = 3;", "bytes[4] = 4;", 1)
elif "bytes[4] = 4;" not in source:
    raise SystemExit("Cannot find saved-settings format version")
old_version_check = "(bytes[4] < 1 || bytes[4] > 3)"
new_version_check = "(bytes[4] < 1 || bytes[4] > 4)"
if old_version_check in source:
    source = source.replace(old_version_check, new_version_check, 1)
elif new_version_check not in source:
    raise SystemExit("Cannot find saved-settings version validation")
migration_anchor = "  if (!valid(&candidate)) return false;"
migration = """  if (bytes[4] < 4) {
    uint8_t old_am_bandwidth = candidate.reception[SI473X_AM].bandwidth;
    if (old_am_bandwidth >= 7) return false;
    candidate.reception[SI473X_AM].bandwidth = old_am_bandwidth == 4 ? 0 : old_am_bandwidth + 1;
  }
  if (!valid(&candidate)) return false;"""
if migration_anchor in source:
    source = source.replace(migration_anchor, migration, 1)
elif "old_am_bandwidth" not in source:
    raise SystemExit("Cannot find saved-settings migration point")
settings.write_text(source)

# Update the in-memory defaults used before NVS restoration.
receiver = upstream / "src" / "app" / "receiver.c"
r = receiver.read_text()
old_rx_default = "static si473x_reception_t reception[4] = {{0, -1, 16}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
new_rx_default = "static si473x_reception_t reception[4] = {{0, -1, 16}, {0, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
if old_rx_default in r:
    r = r.replace(old_rx_default, new_rx_default, 1)
elif new_rx_default not in r:
    raise SystemExit("Cannot find receiver AM default")

# Resolve AUTO only when applying settings to the SI4732; the UI continues to show AUTO.
settings_anchor = "static si473x_reception_t* settings(void) { return &reception[radio_model_mode(&model)]; }"
settings_code = """static si473x_reception_t* settings(void) { return &reception[radio_model_mode(&model)]; }
static si473x_reception_t effective_settings(void) {
  si473x_reception_t effective = *settings();
  if (radio_model_mode(&model) == SI473X_AM && effective.bandwidth == 0) {
    // SI4732 AM filters: 3 kHz on SW; 6 kHz on LW/MW and AIR voice.
    effective.bandwidth = model.band == 2 ? 5 : 7;
  }
  return effective;
}"""
if settings_anchor in r:
    r = r.replace(settings_anchor, settings_code, 1)
elif "static si473x_reception_t effective_settings(void)" not in r:
    raise SystemExit("Cannot find settings() insertion point")

old_apply = "if (!si473x_set_reception(&chip, settings())) fail(); else reception_dirty = false;"
new_apply = """const si473x_reception_t effective = effective_settings();
      int filter_count = 0;
      (void)si473x_bandwidths(radio_model_mode(&model), &filter_count);
      serial_printf("RX-APPLY mode=%s bw_ui=%u bw_chip=%u/%d gain=%d softmute=%u\\n",
                    si473x_mode_name(radio_model_mode(&model)), settings()->bandwidth,
                    effective.bandwidth, filter_count, effective.gain, effective.soft_mute_db);
      if (!si473x_set_reception(&chip, &effective)) {
        serial_printf("RX-APPLY-FAIL mode=%s error=%s\\n",
                      si473x_mode_name(radio_model_mode(&model)), si473x_error_text(&chip));
        fail();
      } else {
        reception_dirty = false;
        serial_printf("RX-APPLY-OK mode=%s bw_hz=%lu\\n",
                      si473x_mode_name(radio_model_mode(&model)), (unsigned long)chip.bandwidth_hz);
      }"""
if old_apply in r:
    r = r.replace(old_apply, new_apply, 1)
elif "const si473x_reception_t effective = effective_settings();" not in r:
    raise SystemExit("Cannot find SI4732 reception-apply call")

# Verify A remains bank selection and B/C remain volume controls.
expected = "  const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);"
if expected not in r:
    raise SystemExit("V5A B/C volume key binding changed")
if "radio_model_turn_band(&model, 1);" not in r or "BOARD_KEY_A" not in r:
    raise SystemExit("Red side-key A is not configured for frequency-bank selection")
receiver.write_text(r)

# The SI4732 driver test selects the manual 1 kHz filter, now index 1 after AUTO was added.
driver_test = upstream / "test" / "native" / "driver_test.c"
driver_source = driver_test.read_text()
old_driver_filter = "reception(chip, 0, 37, 8)"
new_driver_filter = "reception(chip, 1, 37, 8)"
if old_driver_filter in driver_source:
    driver_source = driver_source.replace(old_driver_filter, new_driver_filter, 1)
elif new_driver_filter not in driver_source:
    raise SystemExit("Cannot find AM 1 kHz driver test after adding AUTO")
driver_test.write_text(driver_source)

# Regression checks for AUTO defaults and migration from the old AM filter indices.
test = upstream / "test" / "native" / "persistence_test.c"
test_source = test.read_text()
default_anchor = "  assert(settings.theme == UI_THEME_DARK);"
default_check = """  assert(settings.theme == UI_THEME_DARK);
  assert(settings.reception[SI473X_FM].soft_mute_db == 16);
  assert(settings.reception[SI473X_AM].bandwidth == 0);
  int am_count = 0;
  const si473x_bandwidth_t* am_filters = si473x_bandwidths(SI473X_AM, &am_count);
  assert(am_count == 8 && am_filters[0].hz == 0 && am_filters[5].hz == 3000 && am_filters[7].hz == 6000);"""
if default_anchor in test_source:
    test_source = test_source.replace(default_anchor, default_check, 1)
elif "am_filters[5].hz == 3000" not in test_source:
    raise SystemExit("Cannot find persistence-test default assertion point")
legacy_anchor = "  // Version 1 used this byte as reserved space: preserve tuning and default dark."
legacy_check = """  // Version 3 AM default 3 kHz (index 4) becomes AUTO; other manual choices shift by one.
  uint8_t legacy_v3[RADIO_SETTINGS_SIZE]; memcpy(legacy_v3, encoded, sizeof legacy_v3);
  legacy_v3[4] = 3;
  const size_t am_bandwidth_offset = 16 + RADIO_BAND_COUNT * 12 + SI473X_AM * 4;
  legacy_v3[am_bandwidth_offset] = 0; checksum(legacy_v3);
  assert(radio_settings_decode(legacy_v3, &loaded));
  assert(loaded.reception[SI473X_AM].bandwidth == 1);
  legacy_v3[am_bandwidth_offset] = 2; checksum(legacy_v3);
  assert(radio_settings_decode(legacy_v3, &loaded));
  assert(loaded.reception[SI473X_AM].bandwidth == 3);
  legacy_v3[am_bandwidth_offset] = 4; checksum(legacy_v3);
  assert(radio_settings_decode(legacy_v3, &loaded));
  assert(loaded.reception[SI473X_AM].bandwidth == 0);

  // Version 1 used this byte as reserved space: preserve tuning and default dark."""
if legacy_anchor in test_source:
    test_source = test_source.replace(legacy_anchor, legacy_check, 1)
elif "legacy_v3[am_bandwidth_offset]" not in test_source:
    raise SystemExit("Cannot find persistence-test migration assertion point")
test.write_text(test_source)

print("V5A AM AUTO: 3 kHz SW / 6 kHz LW-MW-AIR; AGC AUTO; soft mute OFF; legacy AM settings migrated; side keys verified.")
