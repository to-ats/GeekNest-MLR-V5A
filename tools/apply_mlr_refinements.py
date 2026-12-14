#!/usr/bin/env python3
"""Apply small, hardware-safe V5A tuning refinements to the pinned TinyRadio tree."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

model = upstream / "src/radio/model.c"
source = model.read_text(encoding="utf-8")

replacements = [
    ("static const uint32_t ssb_steps[] = {10, 50, 100, 500, 1000};",
     "static const uint32_t ssb_steps[] = {1, 10, 50, 100, 500, 1000};"),
    ("static const uint32_t sw_ssb_steps[] = {10, 50, 100, 500, 1000, 10000, 100000};",
     "static const uint32_t sw_ssb_steps[] = {1, 10, 50, 100, 500, 1000, 10000, 100000};"),
    ("band == 2 && si473x_is_ssb(mode)) return index >= 0 && index < 7 ?",
     "band == 2 && si473x_is_ssb(mode)) return index >= 0 && index < 8 ?"),
    ("if (si473x_is_ssb(mode)) return index >= 0 && index < 5 ? ssb_steps[index] : 0;",
     "if (si473x_is_ssb(mode)) return index >= 0 && index < 6 ? ssb_steps[index] : 0;"),
    ("if (band == 2 && si473x_is_ssb(mode)) return 7;",
     "if (band == 2 && si473x_is_ssb(mode)) return 8;"),
    ("return si473x_is_ssb(mode) ? 5 : 4;",
     "return si473x_is_ssb(mode) ? 6 : 4;"),
    ("memory->step = si473x_is_ssb(mode) ? 2 :",
     "memory->step = si473x_is_ssb(mode) ? 3 :"),
]
for old, new in replacements:
    if old in source:
        source = source.replace(old, new, 1)
    elif new not in source:
        raise SystemExit(f"Cannot locate expected model anchor: {old}")
model.write_text(source, encoding="utf-8")

# A one-hertz SSB step is a BFO adjustment, not an AM carrier step.
test = upstream / "test/native/model_test.c"
tests = test.read_text(encoding="utf-8")
addition = """
  // Fine SSB tuning: SI4732 BFO offset supports 1 Hz; AM remains on its 1 kHz grid.
  radio_model_init(&model);
  assert(radio_model_set_band(&model, 2));
  assert(radio_model_set_mode(&model, SI473X_USB));
  assert(radio_model_step(&model) == 100); // Preserve the familiar default.
  assert(radio_step_option_count(2, SI473X_USB) == 8);
  assert(radio_step_option(2, SI473X_USB, 0) == 1);
  radio_model_turn_step(&model, -3);
  assert(radio_model_step(&model) == 1);
  assert(radio_model_set_frequency(&model, 7100000));
  assert(radio_model_turn_frequency(&model, 1));
  assert(radio_model_frequency(&model) == 7100001);
  si473x_tune_word_t fine_word;
  assert(si473x_encode_frequency(SI473X_USB, radio_model_frequency(&model), &fine_word));
  assert(fine_word.bfo == -1);
  assert(radio_model_set_mode(&model, SI473X_AM));
  assert(radio_model_step(&model) == 1000);
  assert(radio_model_frequency(&model) == 7100000);
"""
if "Fine SSB tuning: SI4732 BFO offset supports 1 Hz" not in tests:
    anchor = '  puts("Radio model: adjacent-band boundaries'
    if anchor not in tests:
        raise SystemExit("Cannot locate model test completion anchor")
    tests = tests.replace(anchor, addition + anchor, 1)
test.write_text(tests, encoding="utf-8")

# Ruler emphasis is based on the displayed detent position, not absolute RF
# frequency modulo the selected step. This keeps major ticks aligned when
# changing between 1/5/9/10 kHz or fine SSB steps.
ui = upstream / "src/ui/ui.cpp"
ui_source = ui.read_text(encoding="utf-8")
old = "const bool major = tick.name || tick.endpoint || (tick.hz && (tick.hz / tick.step) % 5 == 0);"
new = "const bool major = tick.name || tick.endpoint || (tick.hz && ((i - center) % 5 == 0));"
if old in ui_source:
    ui_source = ui_source.replace(old, new, 1)
elif new not in ui_source:
    raise SystemExit("Cannot locate ruler major-tick calculation")
ui.write_text(ui_source, encoding="utf-8")

print("V5A refinements applied: 1 Hz SSB fine tuning and detent-aligned ruler emphasis.")
