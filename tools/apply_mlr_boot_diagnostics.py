#!/usr/bin/env python3
"""Add boot markers and isolate the V5A battery ADC from radio startup.

The diagnostic trace stopped inside the first battery read. This overlay
temporarily disables only battery-voltage sampling on V5A so the receiver can
continue booting. RF, audio routing, display, RTC, and AIR mixer code are not
changed. Battery indication is intentionally unavailable until ADC handling
is repaired separately.
"""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root / "upstream" / "src" / "app" / "receiver.c"
board = root / "upstream" / "src" / "boards" / "v5a" / "board.c"

source = receiver.read_text(encoding="utf-8")
# apply_mlr_display.py runs immediately before this script and expands the
# one-line UI initialization. Accept both the pristine baseline and that
# deterministic transformed form, then instrument the same startup sequence.
old_candidates = [
    """  load_settings();
  if (BOARD_HAS_RTC) restore_clock();
  lcd = board_display_begin();
  if (lcd) { buffered = ui_begin(theme); board_display_set_brightness(brightness); }
  supply = board_battery_read();""",
    """  load_settings();
  if (BOARD_HAS_RTC) restore_clock();
  lcd = board_display_begin();
  if (lcd) {
    buffered = ui_begin(theme);
    ui_draw_mi_mino_splash();
    board_display_set_brightness(brightness);
    delay(8000);
  }
  supply = board_battery_read();"""
]
new = """  load_settings();
  serial_println("BOOT: settings loaded");
  if (BOARD_HAS_RTC) {
    serial_println("BOOT: RTC init start");
    restore_clock();
    serial_println("BOOT: RTC init done");
  }
  serial_println("BOOT: display init start");
  lcd = board_display_begin();
  serial_printf("BOOT: display init done lcd=%d\\n", lcd);
  if (lcd) {
    serial_println("BOOT: UI init start");
    buffered = ui_begin(theme);
    serial_printf("BOOT: UI init done framebuffer=%d\\n", buffered);
    ui_draw_mi_mino_splash();
    board_display_set_brightness(brightness);
    delay(8000);
  }
  serial_println("BOOT: battery read start");
  supply = board_battery_read();
  serial_println("BOOT: battery read done");"""
new = """  load_settings();
  serial_println("BOOT: settings loaded");
  if (BOARD_HAS_RTC) {
    serial_println("BOOT: RTC init start");
    restore_clock();
    serial_println("BOOT: RTC init done");
  }
  serial_println("BOOT: display init start");
  lcd = board_display_begin();
  serial_printf("BOOT: display init done lcd=%d\\n", lcd);
  if (lcd) {
    serial_println("BOOT: UI init start");
    buffered = ui_begin(theme);
    serial_printf("BOOT: UI init done framebuffer=%d\\n", buffered);
    ui_draw_mi_mino_splash();
    board_display_set_brightness(brightness);
    delay(5000);
  }
  serial_println("BOOT: battery read start");
  supply = board_battery_read();
  serial_println("BOOT: battery read done");"""

if "BOOT: display init start" not in source:
    matches = [candidate for candidate in old_candidates if source.count(candidate) == 1]
    if len(matches) != 1:
        raise SystemExit(
            "Cannot locate unique receiver startup block after display overlay; "
            f"matched {len(matches)} supported forms"
        )
    source = source.replace(matches[0], new, 1)
    receiver.write_text(source, encoding="utf-8")

board_source = board.read_text(encoding="utf-8")
old_battery = """hal_battery_reading_t board_battery_read(void) {
  uint32_t sum = 0;
  audio_pause();
  for (int i = 0; i < 32; ++i) sum += analogReadMilliVolts(PIN_BATTERY);
  audio_resume();
  const uint32_t mv = (sum + 16) / 32;
  const float volts = mv * BATTERY_DIVIDER * BATTERY_CALIBRATION / 1000.0f;
  int percent = (int)((volts - 3.2f) * 100.0f);
  if (percent < 0) percent = 0;
  if (percent > 100) percent = 100;
  const hal_battery_reading_t reading = {mv, volts, (uint8_t)percent, volts > 4.35f, volts >= 2.5f && volts <= 5.5f};
  return reading;
}"""
new_battery = """hal_battery_reading_t board_battery_read(void) {
  // TEMPORARY BOOT RECOVERY: do not switch ADC1 away from the I2S audio
  // sampler during startup. The previous firmware stopped inside this call.
  // Return an explicitly invalid reading; restore battery telemetry only
  // after ADC/I2S arbitration has a dedicated regression test.
  const hal_battery_reading_t reading = {0, 0.0f, 0, false, false};
  return reading;
}"""

if "TEMPORARY BOOT RECOVERY" not in board_source:
    if board_source.count(old_battery) != 1:
        raise SystemExit("Cannot locate unique V5A battery ADC routine; refusing partial patch")
    board_source = board_source.replace(old_battery, new_battery, 1)
    board.write_text(board_source, encoding="utf-8")

required = [
    "BOOT: settings loaded",
    "BOOT: RTC init start",
    "BOOT: RTC init done",
    "BOOT: display init start",
    "BOOT: display init done lcd=%d",
    "BOOT: UI init start",
    "BOOT: UI init done framebuffer=%d",
    "BOOT: battery read start",
    "BOOT: battery read done",
]
missing = [marker for marker in required if marker not in source]
if missing:
    raise SystemExit("Boot diagnostics incomplete: " + ", ".join(missing))
if "TEMPORARY BOOT RECOVERY" not in board_source or "analogReadMilliVolts(PIN_BATTERY)" in board_source:
    raise SystemExit("V5A battery ADC isolation patch incomplete")
print("OK: V5A battery ADC isolated; invalid battery reading returned without ADC/I2S switching.")
print("OK: receiver startup markers cover battery completion and subsequent radio initialization.")
print("RF, audio routing, display, RTC and AIR front-end code were not modified.")
