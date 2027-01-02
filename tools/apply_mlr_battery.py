#!/usr/bin/env python3
"""Restore a safe startup battery sample before I2S takes ownership of ADC1."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
board = root / "upstream" / "src" / "boards" / "v5a" / "board.c"
source = board.read_text(encoding="utf-8")

disabled = """hal_battery_reading_t board_battery_read(void) {
  // TEMPORARY BOOT RECOVERY: do not switch ADC1 away from the I2S audio
  // sampler during startup. The previous firmware stopped inside this call.
  // Return an explicitly invalid reading; restore battery telemetry only
  // after ADC/I2S arbitration has a dedicated regression test.
  const hal_battery_reading_t reading = {0, 0.0f, 0, false, false};
  return reading;
}"""

if "static hal_battery_reading_t mlr_battery_cache" not in source:
    if disabled not in source:
        raise SystemExit("Expected temporary battery isolation function not found")
    source = source.replace(disabled, """static hal_battery_reading_t mlr_battery_cache = {0, 0.0f, 0, false, false};

hal_battery_reading_t board_battery_read(void) {
  // Battery ADC is sampled once before I2S ADC1 DMA starts. This avoids
  // switching the shared ADC while the audio capture task is running.
  return mlr_battery_cache;
}""", 1)
    anchor = "void board_begin(void) {"
    sampler = """static void mlr_battery_sample_before_audio(void) {
  uint32_t sum = 0;
  for (int i = 0; i < 32; ++i) sum += analogReadMilliVolts(PIN_BATTERY);
  const uint32_t mv = (sum + 16) / 32;
  const float volts = mv * BATTERY_DIVIDER * BATTERY_CALIBRATION / 1000.0f;
  int percent = (int)((volts - 3.2f) * 100.0f);
  if (percent < 0) percent = 0;
  if (percent > 100) percent = 100;
  mlr_battery_cache = (hal_battery_reading_t){
    mv, volts, (uint8_t)percent, volts > 4.35f, volts >= 2.5f && volts <= 5.5f
  };
}

"""
    if source.count(anchor) != 1:
        raise SystemExit("Cannot find unique board_begin()")
    source = source.replace(anchor, sampler + anchor, 1)
    old_init = """  analogSetPinAttenuation(PIN_BATTERY, ADC_11db);
  audio_begin();"""
    new_init = """  analogSetPinAttenuation(PIN_BATTERY, ADC_11db);
  mlr_battery_sample_before_audio();
  audio_begin();"""
    if source.count(old_init) != 1:
        raise SystemExit("Cannot find battery/audio initialization sequence")
    source = source.replace(old_init, new_init, 1)

if "mlr_battery_sample_before_audio();" not in source or "return mlr_battery_cache;" not in source:
    raise SystemExit("Safe battery sample integration incomplete")
if "analogReadMilliVolts(PIN_BATTERY)" not in source:
    raise SystemExit("Battery ADC sample missing")
board.write_text(source, encoding="utf-8")
print("OK: battery voltage/percentage sampled before I2S ADC1 DMA starts; cached value feeds battery UI.")
