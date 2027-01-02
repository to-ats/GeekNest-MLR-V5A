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

# The panel self-test above was immediately erased by ui_begin(), which paints
# the first background. Draw the MI-MINO splash after UI initialization instead.
receiver = root / "upstream" / "src" / "app" / "receiver.c"
ui_h = root / "upstream" / "src" / "ui" / "ui.h"
ui_cpp = root / "upstream" / "src" / "ui" / "ui.cpp"
r, h, u = receiver.read_text(encoding="utf-8"), ui_h.read_text(encoding="utf-8"), ui_cpp.read_text(encoding="utf-8")
decl = "void ui_draw_mi_mino_splash(void);"
if decl not in h:
    h += "\n#ifdef __cplusplus\nextern \"C\" {\n#endif\n" + decl + "\n#ifdef __cplusplus\n}\n#endif\n"
splash = r'''
extern "C" void ui_draw_mi_mino_splash(void) {
  lgfx::LGFXBase& g = board_display_device();
  g.fillScreen(0x0000);
  g.setFont(&fonts::Font0); g.setTextSize(2);
  g.setTextDatum(lgfx::textdatum_t::middle_center);
  g.setTextColor(0x07FF, 0x0000);
  g.drawLine(92, 75, 112, 52, 0x07FF); g.drawLine(112, 52, 132, 75, 0x07FF);
  g.drawLine(188, 75, 208, 52, 0x07FF); g.drawLine(208, 52, 228, 75, 0x07FF);
  g.drawFastHLine(56, 88, 69, 0x07E0); g.drawFastHLine(125, 88, 70, 0xFFFF);
  g.drawFastHLine(195, 88, 69, 0xF800);
  g.drawRect(42, 101, 236, 56, 0x07FF);
  g.setTextColor(0xFFFF, 0x0000); g.drawString("MI-MINO", 160, 129);
  g.setTextColor(0x07FF, 0x0000); g.drawString("by TO-ATS", 160, 184);
  g.setTextSize(1); g.drawString("V5A  /  SDR RECEIVER", 160, 211);
}
'''
if "void ui_draw_mi_mino_splash(void)" not in u:
    u += "\n" + splash
call = "  if (lcd) { buffered = ui_begin(theme); board_display_set_brightness(brightness); }"
replace = """  if (lcd) {
    buffered = ui_begin(theme);
    ui_draw_mi_mino_splash();
    board_display_set_brightness(brightness);
    delay(5000);
  }"""
if "ui_draw_mi_mino_splash();" not in r:
    if r.count(call) != 1: raise SystemExit("receiver UI init anchor missing/ambiguous")
    r = r.replace(call,replace,1)
receiver.write_text(r,encoding="utf-8"); ui_h.write_text(h,encoding="utf-8"); ui_cpp.write_text(u,encoding="utf-8")
print("OK: MI-MINO splash now draws after ui_begin and remains visible for 5 seconds.")
