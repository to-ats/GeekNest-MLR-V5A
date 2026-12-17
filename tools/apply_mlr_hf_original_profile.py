#!/usr/bin/env python3
"""Restore the pinned TinyRadio SW/HF band-step profile in MI-MINO."""
from pathlib import Path

UP = Path(__file__).resolve().parents[1] / "upstream"

def replace(path, old, new, label):
    text = path.read_text(encoding="utf-8")
    if old in text:
        text = text.replace(old, new, 1)
    elif new not in text:
        raise SystemExit(f"{label}: expected source anchor not found")
    path.write_text(text, encoding="utf-8")

# Restore the original public TinyRadio SW step tables and their counts.
model = UP / "src/radio/model.c"
for old, new, label in [
    ("static const uint32_t sw_am_steps[] = {5000, 9000, 10000, 100000};",
     "static const uint32_t sw_am_steps[] = {1000, 5000, 9000, 10000, 100000};", "SW AM steps"),
    ("static const uint32_t sw_ssb_steps[] = {1000, 10000, 100000};",
     "static const uint32_t sw_ssb_steps[] = {10, 50, 100, 500, 1000, 10000, 100000};", "SW SSB steps"),
    ("index >= 0 && index < 3 ? sw_ssb_steps[index] : 0",
     "index >= 0 && index < 7 ? sw_ssb_steps[index] : 0", "SW SSB count"),
    ("index >= 0 && index < 4 ? sw_am_steps[index] : 0",
     "index >= 0 && index < 5 ? sw_am_steps[index] : 0", "SW AM count"),
    ("if (band == 2 && si473x_is_ssb(mode)) return 3;",
     "if (band == 2 && si473x_is_ssb(mode)) return 7;", "SW SSB option count"),
    ("if (band == 2) return 4;", "if (band == 2) return 5;", "SW AM option count"),
    ("memory->step = si473x_is_ssb(mode) ? 0 : (radio_model_band(model)->fm || model->band == 1 ? 2 : 0);",
     "memory->step = si473x_is_ssb(mode) ? 2 : (radio_model_band(model)->fm || model->band == 1 ? 2 : 0);",
     "original SSB default step"),
]:
    replace(model, old, new, label)

# Restore the native model regression expectations to the original 100 Hz SSB step.
test = UP / "test/native/model_test.c"
# Normalize every AM-grid assertion, including the saved-frequency check.
test_source = test.read_text(encoding="utf-8")
test_source = test_source.replace("radio_model_frequency(&model) == 7102000", "radio_model_frequency(&model) == 7101000")
test.write_text(test_source, encoding="utf-8")

for old, new, label in [
    ("radio_model_step(&model) == 1000);", "radio_model_step(&model) == 100);", "SSB step assertion"),
    ("assert(radio_model_frequency(&model) == 29998000);", "assert(radio_model_frequency(&model) == 29999800);", "upper boundary"),
    ("assert(radio_model_frequency(&model) == 7102900);", "assert(radio_model_frequency(&model) == 7101100);", "SSB tuning"),
    ("assert(word.carrier == 7102 && word.bfo == -900);", "assert(word.carrier == 7101 && word.bfo == -100);", "BFO word"),
    ("assert(radio_model_frequency(&model) == 7102000);", "assert(radio_model_frequency(&model) == 7101000);", "AM grid"),
]:
    replace(test, old, new, label)

# Direct digit tuning is restricted to SW/HF only; LW and MW keep native behavior.
receiver = UP / "src/app/receiver.c"
src = receiver.read_text(encoding="utf-8")
src = src.replace("static uint8_t frequency_digit = 3;", "static uint8_t frequency_digit = 2;", 1)
src = src.replace("return band->ssb && !band->fm;", "return model.band == 2 && band->ssb && !band->fm;", 1)
if "static void tune_hf_digit(int turns) {" not in src:
    helper = """static void tune_hf_digit(int turns) {
  const radio_band_t* band = radio_model_band(&model);
  const uint32_t current = radio_model_frequency(&model);
  const uint32_t target = mlr_frequency_digit_adjust(current, band->min_hz, band->max_hz,
                                                      frequency_digit, turns);
  if (target != current && radio_model_set_frequency(&model, target)) changed_configuration();
  dirty = true;
}
"""
    anchor = "static void turn(int delta) {"
    if src.count(anchor) != 1:
        raise SystemExit("Cannot safely insert missing HF digit tuning helper")
    src = src.replace(anchor, helper + anchor, 1)
receiver.write_text(src, encoding="utf-8")

print("Original TinyRadio SW/HF step profile restored; HF digit tuning limited to SW and defaults to 1 kHz.")
