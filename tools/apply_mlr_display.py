#!/usr/bin/env python3
"""Verify the pinned TinyRadio V5A ST7789 HAL and add an early visible self-test."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
display = root / "upstream" / "src" / "boards" / "v5a" / "display.cpp"
text = display.read_text(encoding="utf-8")

required = [
    "bus.spi_host = VSPI_HOST;",
    "bus.freq_write = 40000000;",
    "panel.panel_width = 240; panel.panel_height = 320;",
    "panel_.config(panel);",
    "panel.setRotation(1);",
    "ledcAttachPin(PIN_BACKLIGHT, 0);",
]
missing = [item for item in required if item not in text]
if missing:
    raise SystemExit("TinyRadio V5A display baseline mismatch: " + ", ".join(missing))

marker = "  panel.setRotation(1); // 320 x 240 landscape; confirmed upright on the V5A.\n"
if "DISPLAY TEST" not in text:
    if text.count(marker) != 1:
        raise SystemExit("Cannot locate unique TinyRadio V5A display rotation anchor")
    splash = marker + """  // MI-MINO boot check: draw before RTC/radio initialization can obscure the fault.
  panel.fillScreen(0x0000);
  panel.setTextDatum(lgfx::textdatum_t::middle_center);
  // Stylized MI_MINO radio identity: blue RF waves and Italian tricolour.
  panel.drawLine(105, 78, 124, 57, 0x07FF); panel.drawLine(124, 57, 143, 78, 0x07FF);
  panel.drawLine(177, 78, 196, 57, 0x07FF); panel.drawLine(196, 57, 215, 78, 0x07FF);
  panel.drawLine(91, 88, 111, 63, 0x07FF); panel.drawLine(111, 63, 131, 88, 0x07FF);
  panel.drawLine(189, 88, 209, 63, 0x07FF); panel.drawLine(209, 63, 229, 88, 0x07FF);
  panel.drawFastHLine(58, 96, 68, 0x07E0);
  panel.drawFastHLine(126, 96, 68, 0xFFFF);
  panel.drawFastHLine(194, 96, 68, 0xF800);
  panel.drawRect(42, 105, 236, 55, 0x07FF);
  panel.setTextColor(0xFFFF, 0x0000);
  panel.drawString("MI_MINO", 160, 128);
  panel.drawFastHLine(64, 169, 192, 0x07FF);
  panel.setTextColor(0x07FF, 0x0000);
  panel.drawString("by TO_ATS", 160, 190);
  panel.drawFastHLine(104, 207, 112, 0x07FF);
  delay(5000);
"""
    text = text.replace(marker, splash, 1)
display.write_text(text, encoding="utf-8")
print("OK: TinyRadio ST7789/SPI/GPIO/rotation baseline verified; early display self-test inserted.")
