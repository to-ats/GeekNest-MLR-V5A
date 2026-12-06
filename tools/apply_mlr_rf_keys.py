#!/usr/bin/env python3
"""Safer weak-signal defaults for V5A AM reception and verify side-key mapping."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

# The first reception preset is AM (LW/MW/SW/AIR): bandwidth AUTO,
# gain AUTO, soft mute 16 dB. A high soft-mute threshold can suppress weak
# AM signals. Default to OFF; users can re-enable it from the receiver menu.
settings = upstream / "src" / "radio" / "saved_settings.c"
source = settings.read_text()
old = "static const si473x_reception_t reception[4] = {{0, -1, 16}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
new = "static const si473x_reception_t reception[4] = {{0, -1, 0}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Cannot find expected AM default reception preset; refusing to guess field order")
settings.write_text(source)

# The preceding side-key patch must already have assigned A to bank
# selection. Verify that action and preserve the original B/C volume handler.
receiver = upstream / "src" / "app" / "receiver.c"
r = receiver.read_text()
expected = "  const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);"
if expected not in r:
    raise SystemExit("V5A B/C volume key binding changed; refusing to alter side-key behavior")
if "radio_model_turn_band(&model, 1);" not in r or "BOARD_KEY_A" not in r:
    raise SystemExit("Red side-key A is not configured for frequency-bank selection")
print("V5A: red key A cycles frequency banks; blue/yellow B/C volume bindings unchanged; AM soft mute default OFF.")
