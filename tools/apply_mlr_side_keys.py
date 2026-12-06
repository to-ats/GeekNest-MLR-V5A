#!/usr/bin/env python3
"""Bind the red side key to band-bank selection; leave blue/yellow volume keys unchanged."""
from pathlib import Path

receiver = Path(__file__).resolve().parents[1] / "upstream" / "src" / "app" / "receiver.c"
source = receiver.read_text()
old = "  if (pressed & BOARD_KEY_A) short_press();"
new = """  // Side key A (red): cycle LW / MW / SW / VHF / AIR banks.
  // B and C remain the existing volume down/up controls.
  if (pressed & BOARD_KEY_A) {
    radio_model_turn_band(&model, 1);
    changed_configuration();
  }"""
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Cannot find side-key A binding; refusing to guess the red-key GPIO mapping")
receiver.write_text(source)
print("V5A side key A assigned to band-bank selection; B/C volume bindings unchanged.")
