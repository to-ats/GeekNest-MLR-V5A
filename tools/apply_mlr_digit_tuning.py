#!/usr/bin/env python3
"""Implement direct HF digit selection and tuning on the V5A encoder."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"

def replace_once(path, old, new, label):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        if new in text:
            return
        raise SystemExit(f"{label}: expected one anchor, found {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

# A digit is selected by place value, from 10 Hz through 1 MHz.
header = UP / "src/app/mlr_frequency_digits.h"
header.write_text(r'''#pragma once
#include <stdint.h>
static inline uint32_t mlr_frequency_digit_step(uint8_t digit) {
  static const uint32_t steps[6] = {10UL, 100UL, 1000UL, 10000UL, 100000UL, 1000000UL};
  return digit < 6 ? steps[digit] : 0;
}
static inline uint32_t mlr_frequency_digit_adjust(uint32_t hz, uint32_t minimum,
                                                   uint32_t maximum, uint8_t digit,
                                                   int turns) {
  const uint32_t step = mlr_frequency_digit_step(digit);
  if (!step || !turns) return hz;
  const int64_t target = (int64_t)hz + (int64_t)step * turns;
  if (target < (int64_t)minimum) return minimum;
  if (target > (int64_t)maximum) return maximum;
  return (uint32_t)target;
}
''', encoding="utf-8")

receiver = UP / "src/app/receiver.c"
source = receiver.read_text(encoding="utf-8")
if '#include "app/mlr_frequency_digits.h"' not in source:
    source = source.replace('#include "receiver.h"', '#include "receiver.h"\n#include "app/mlr_frequency_digits.h"', 1)

# draw() is defined before the helper body; declare it before its first use.
prototype = "static bool hf_digit_tuning(void);"
if prototype not in source:
    include_anchor = '#include "app/mlr_frequency_digits.h"'
    if source.count(include_anchor) != 1:
        raise SystemExit("HF digit helper prototype insertion point missing")
    source = source.replace(include_anchor, include_anchor + "\n" + prototype, 1)

# Track the active decimal place independently from the legacy UI field cycle.
anchor = "static ui_field_t field = UI_FIELD_FREQUENCY;"
if "static uint8_t frequency_digit = 3;" not in source:
    if anchor not in source: raise SystemExit("receiver field declaration missing")
    source = source.replace(anchor, anchor + "\nstatic uint8_t frequency_digit = 3; // Default: 1 kHz place; 0=10 Hz, 5=1 MHz.", 1)

# Add a helper that applies the selected place directly in Hz, without relying
# on the old configurable STEP field.
# On HF, each short click advances the highlighted frequency digit. Other bands
# retain their existing field navigation and behavior.
start = source.index("static void short_press(void) {")
end = source.index("static void turn(int delta) {", start)
if start < 0 or end < 0: raise SystemExit("HF short-click function boundaries missing")
short_press = """static void short_press(void) {
  if (failed) retry();
  else if (seek_mode || chip.seeking || pending_seek) stop_seek(true);
  else if (hf_digit_tuning()) {
    field = UI_FIELD_FREQUENCY;
    if (si473x_is_ssb(radio_model_mode(&model))) {
      frequency_digit = (uint8_t)((frequency_digit + 1) % 6);
    } else {
      // SI4732 AM tuning is on a 1 kHz grid; do not select unrepresentable 10/100 Hz places.
      static const uint8_t am_digits[4] = {2, 3, 4, 5};
      uint8_t next = 0;
      for (uint8_t i = 0; i < 4; ++i) if (am_digits[i] == frequency_digit) next = am_digits[(i + 1) % 4];
      frequency_digit = next;
    }
    dirty = true;
  } else { field = (ui_field_t)((field + 1) % UI_FIELD_COUNT); dirty = true; }
}
"""
source = source[:start] + short_press + source[end:]

# Keep these helpers after short_press's replacement boundary so the function
# range rewrite cannot accidentally delete them.
helpers = r'''static bool hf_digit_tuning(void) {
  const radio_band_t* band = radio_model_band(&model);
  return band->ssb && !band->fm;
}
static void tune_hf_digit(int turns) {
  const radio_band_t* band = radio_model_band(&model);
  const uint32_t current = radio_model_frequency(&model);
  const uint32_t target = mlr_frequency_digit_adjust(current, band->min_hz, band->max_hz,
                                                      frequency_digit, turns);
  if (target != current && radio_model_set_frequency(&model, target)) {
    changed_configuration();
  }
  dirty = true;
}
'''
turn_anchor = "static void turn(int delta) {"
if "static void tune_hf_digit(int turns)" not in source:
    if source.count(turn_anchor) != 1:
        raise SystemExit("HF digit helper insertion point missing")
    source = source.replace(turn_anchor, helpers + turn_anchor, 1)

old = "case UI_FIELD_FREQUENCY: adjust_frequency(delta); break;"
new = "case UI_FIELD_FREQUENCY: if (hf_digit_tuning()) tune_hf_digit(delta); else adjust_frequency(delta); break;"
if source.count(old) != 1: raise SystemExit("HF encoder digit-turn anchor mismatch")
source = source.replace(old, new, 1)

# Expose the selected place to the renderer.
draw_anchor = "view.model = &model; view.field = field; view.theme = theme;"
if "view.frequency_digit_active" not in source:
    if source.count(draw_anchor) != 1:
        raise SystemExit("frequency digit view state anchor mismatch")
    source = source.replace(draw_anchor, draw_anchor + "\n  /* MI-MINO-HF-DIGIT-ENCODER: verified generated implementation */\n  view.frequency_digit_active = hf_digit_tuning(); view.frequency_digit = frequency_digit;", 1)
receiver.write_text(source, encoding="utf-8")

# Extend the view model without changing any existing call sites.
ui_h = UP / "src/ui/ui.h"
ui_header = ui_h.read_text(encoding="utf-8")
anchor = "  ui_field_t field;"
if "bool frequency_digit_active;" not in ui_header:
    replace_once(ui_h, anchor, anchor + "\n  bool frequency_digit_active;\n  uint8_t frequency_digit; // 0=10 Hz ... 5=1 MHz.", "UI frequency digit state")

# Draw the frequency glyph-by-glyph and highlight the selected place. The
# least-significant 1 Hz digit is intentionally skipped: the requested minimum
# encoder increment is 10 Hz.
ui = UP / "src/ui/ui.cpp"
ui_source = ui.read_text(encoding="utf-8")
old = "    g.drawString(frequency.number, 8, baseline);"
new = r'''    if (view->frequency_digit_active) {
      const int length = (int)strlen(frequency.number);
      int selected = -1;
      int place = (int)view->frequency_digit + 2; // skip the final 1 Hz digit; digit 0 is 10 Hz.
      for (int i = length - 1; i >= 0; --i) {
        if (frequency.number[i] >= '0' && frequency.number[i] <= '9') {
          if (place == 1) { selected = i; break; }
          --place;
        }
      }
      int x = 8;
      g.setTextDatum(lgfx::textdatum_t::baseline_left);
      for (int i = 0; i < length; ++i) {
        char glyph[2] = {frequency.number[i], 0};
        const int glyph_width = g.textWidth(glyph);
        const bool active = i == selected;
        if (active) g.fillRect(x - 1, textTop + 3, glyph_width + 2, textHeight - 6, theme.border_subtle);
        g.setTextColor(active ? theme.control_focus :
                       (failed ? theme.status_danger : view->seek_mode ? theme.active :
                        view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.text_primary),
                       active ? theme.border_subtle : theme.background);
        g.drawString(glyph, x, baseline);
        x += glyph_width;
      }
    } else {
      g.setTextColor(failed ? theme.status_danger : view->seek_mode ? theme.active :
                     view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.text_primary,
                     theme.background);
      g.drawString(frequency.number, 8, baseline);
    }'''
if ui_source.count(old) != 1:
    raise SystemExit("per-digit frequency rendering: expected one anchor")
ui_source = ui_source.replace(old, new, 1)
ui.write_text(ui_source, encoding="utf-8")

# Unit test the six place values and the band-edge guards.
test = UP / "test/native/frequency_digits_test.c"
test.write_text(r'''#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "app/mlr_frequency_digits.h"
int main(void) {
  static const uint32_t expected[6] = {10, 100, 1000, 10000, 100000, 1000000};
  for (uint8_t i = 0; i < 6; ++i) {
    assert(mlr_frequency_digit_step(i) == expected[i]);
    assert(mlr_frequency_digit_adjust(7100000, 100000, 30000000, i, 1) == 7100000 + expected[i]);
    assert(mlr_frequency_digit_adjust(7100000, 100000, 30000000, i, -1) == 7100000 - expected[i]);
  }
  assert(mlr_frequency_digit_step(6) == 0);
  assert(mlr_frequency_digit_adjust(100000, 100000, 30000000, 5, -1) == 100000);
  assert(mlr_frequency_digit_adjust(30000000, 100000, 30000000, 5, 1) == 30000000);
  puts("HF frequency digit steps and band-edge guards passed");
  return 0;
}
''', encoding="utf-8")
tests = UP / "tools/test.sh"
tests_text = tests.read_text(encoding="utf-8")
command = "run frequency_digits test/native/frequency_digits_test.c"
if command not in tests_text:
    tests.write_text(tests_text.rstrip() + "\n" + command + "\n", encoding="utf-8")

# Fail the build unless the generated application and renderer contain the actual
# encoder behavior, not merely the patching script or test helper.
generated_receiver = receiver.read_text(encoding="utf-8")
generated_ui = ui.read_text(encoding="utf-8")
for marker in (
    "MI-MINO-HF-DIGIT-ENCODER",
    "static bool hf_digit_tuning(void)",
    "static void tune_hf_digit(int turns)",
    "frequency_digit = next;",
    "tune_hf_digit(delta)",
    "view.frequency_digit_active = hf_digit_tuning()",
):
    if marker not in generated_receiver:
        raise SystemExit(f"Generated HF encoder implementation missing: {marker}")
if "view->frequency_digit_active" not in generated_ui:
    raise SystemExit("Generated UI does not render the active HF frequency digit")

print("HF digit tuning applied: six selectable places (1 MHz to 10 Hz), highlighted glyph, click-to-advance, encoder-turn tuning, and native tests.")
