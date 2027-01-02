#!/usr/bin/env python3
"""Add serial boot-stage markers without changing RF, display pins, or startup order.

This overlay is intentionally limited to receiver startup telemetry.
"""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root / "upstream" / "src" / "app" / "receiver.c"
source = receiver.read_text(encoding="utf-8")

old = """  load_settings();
  if (BOARD_HAS_RTC) restore_clock();
  lcd = board_display_begin();
  if (lcd) { buffered = ui_begin(theme); board_display_set_brightness(brightness); }
  supply = board_battery_read();"""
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
    board_display_set_brightness(brightness);
  }
  serial_println("BOOT: battery read start");
  supply = board_battery_read();
  serial_println("BOOT: battery read done");"""

if "BOOT: display init start" not in source:
    if source.count(old) != 1:
        raise SystemExit("Cannot locate unique receiver startup block; refusing partial patch")
    source = source.replace(old, new, 1)
    receiver.write_text(source, encoding="utf-8")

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
print("OK: boot-stage serial markers inserted; hardware initialization order unchanged.")
print("MI-MINO boot recovery overlay version: 0.6.0")
print("Boot trace markers: RTC, ST7789, UI and battery.")
