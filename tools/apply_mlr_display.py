#!/usr/bin/env python3
"""Verify the V5A display HAL and show the MI-MINO splash after UI initialization."""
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

# Draw the splash after ui_begin(), which paints the initial background.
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
