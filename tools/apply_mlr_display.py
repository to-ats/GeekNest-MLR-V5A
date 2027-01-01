#!/usr/bin/env python3
"""Apply a minimal V5A display self-test on top of the pinned TinyRadio HAL."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
display = root / "upstream" / "src" / "boards" / "v5a" / "display.cpp"
text = display.read_text()

# Refuse to patch a different display implementation: keep TinyRadio's
# ST7789/SPI/GPIO setup as the authoritative source.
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
if marker not in text:
    raise SystemExit("Cannot locate TinyRadio V5A display rotation anchor")

splash = marker + """  // MI-MINO diagnostic: prove that the ST7789 accepts drawing commands
  // before the receiver, SI4732 and audio subsystems are initialized.
  panel.fillScreen(0x0000);
  panel.setTextColor(0xFFFF, 0x0000);
  panel.setTextDatum(lgfx::textdatum_t::middle_center);
  panel.drawString("MI-MINO V5A", 160, 108);
  panel.drawString("DISPLAY TEST", 160, 132);
  delay(700);
"""
if "DISPLAY TEST" not in text:
    text = text.replace(marker, splash, 1)

display.write_text(text)
print("TinyRadio ST7789 configuration verified; early display self-test added.")
