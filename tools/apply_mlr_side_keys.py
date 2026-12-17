#!/usr/bin/env python3
"""Bind the red side key to the quick-frequency banks; keep B/C as volume keys."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root / "upstream" / "src" / "app" / "receiver.c"
source = receiver.read_text()
old = "  if (pressed & BOARD_KEY_A) short_press();"
new = """  // Red side key A cycles the quick-frequency banks, not the RF bands.
  // Blue/yellow B and C remain the original volume down/up controls.
  if (pressed & BOARD_KEY_A) {
    mlr_channel_bank_turn(1);
    if (mlr_channel_step(&model, 0)) changed_configuration();
  }"""
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Cannot find side-key A binding; refusing to guess the red-key GPIO mapping")
receiver.write_text(source)
print("Red side key A now cycles Broadcasting/Radioamatori presets; B/C volume bindings unchanged.")
