#!/usr/bin/env python3
"""Overlay the small, reviewable MLR channel-bank patch onto pinned TinyRadio."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"
app = upstream / "src" / "app"
app.mkdir(parents=True, exist_ok=True)
shutil.copy2(root / "mlr" / "mlr_channel_banks.h", app / "mlr_channel_banks.h")
shutil.copy2(root / "mlr" / "mlr_channel_banks.c", app / "mlr_channel_banks.c")
receiver = app / "receiver.c"
text = receiver.read_text()
include = '#include "mlr_channel_banks.h"'
if include not in text:
    text = text.replace('#include "receiver.h"', '#include "receiver.h"\n' + include, 1)
if "static char channel_notice[48];" not in text:
    text = text.replace("static bool theme_notice = false;", "static bool theme_notice = false;\nstatic char channel_notice[48];\nstatic uint32_t channel_notice_at = 0;", 1)
old = 'view.notice = power_pending ? "Release to power off" : theme_notice ? theme_text : NULL;'
new = 'view.notice = power_pending ? "Release to power off" : theme_notice ? theme_text : (channel_notice[0] && millis() - channel_notice_at < 1800 ? channel_notice : NULL);'
if old in text and new not in text:
    text = text.replace(old, new, 1)
start = text.index("static void key_input(uint32_t now) {")
end = text.index("\n#if BOARD_CAN_POWER_OFF", start)
replacement = """static void key_input(uint32_t now) {
  uint8_t repeats;
  const uint8_t pressed = board_keys_read(now, &repeats);
  const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);
  if (pressed & BOARD_KEY_A) short_press();
  if (volume_keys) {
    const int direction = (volume_keys & BOARD_KEY_B) ? 1 : -1;
    if (field == UI_FIELD_BAND) {
      mlr_channel_bank_turn(direction);
      if (mlr_channel_step(&model, 0)) {
        changed_configuration();
        snprintf(channel_notice, sizeof channel_notice, "%s: %s", mlr_channel_bank_name(), mlr_channel_name());
        channel_notice_at = now; dirty = true;
      }
    } else if (field == UI_FIELD_FREQUENCY) {
      if (mlr_channel_step(&model, direction)) {
        changed_configuration();
        snprintf(channel_notice, sizeof channel_notice, "%s", mlr_channel_name());
        channel_notice_at = now; dirty = true;
      }
    } else {
      volume = clamp(volume + (volume_keys & BOARD_KEY_B ? 2 : -2), 0, 63);
      dirty = true;
    }
  }
}"""
text = text[:start] + replacement + text[end:]
# Keep the advertised SW range inside the SI4732-A10's documented 2.3–26.1 MHz range.
model = upstream / "src" / "radio" / "model.c"
model_text = model.read_text()
old_band = '{"SW", 1711000, 30000000, 7100000, false, true, false, true}'
new_band = '{"SW", 2300000, 26100000, 7100000, false, true, false, true}'
if old_band in model_text:
    model_text = model_text.replace(old_band, new_band, 1)
elif new_band not in model_text:
    raise SystemExit("Could not locate expected SW band definition; refusing unsafe patch")
model.write_text(model_text)

# Keep the native model test aligned with the SI4732-A10 SW upper limit.
test_file = upstream / "test" / "native" / "model_test.c"
test_text = test_file.read_text()
test_text = test_text.replace("radio_model_set_frequency(&model, 30000000);",
                              "radio_model_set_frequency(&model, 26100000);")
test_text = test_text.replace("radio_model_frequency(&model) == 29999800",
                              "radio_model_frequency(&model) == 26099800")
test_text = test_text.replace("si473x_encode_frequency(SI473X_USB, 30000001, &word)",
                              "si473x_encode_frequency(SI473X_USB, 26100001, &word)")
if "radio_model_frequency(&model) == 29999800" in test_text or "30000001" in test_text:
    raise SystemExit("Unpatched legacy 30 MHz expectation remains in native tests")
test_file.write_text(test_text)

receiver.write_text(text)
print("MLR overlay applied: fixed banks plus SI4732-safe SW limits (2.3–26.1 MHz).")
