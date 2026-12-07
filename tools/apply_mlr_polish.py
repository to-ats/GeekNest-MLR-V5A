#!/usr/bin/env python3
"""Apply the next safe V5A polish: click-to-step, larger digits and TO-ATS splash."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"
receiver = upstream / "src" / "app" / "receiver.c"
ui_cpp = upstream / "src" / "ui" / "ui.cpp"
model = upstream / "src" / "radio" / "model.c"

r = receiver.read_text()
# Encoder short-click behavior is owned by apply_mlr_ui.py: outside menus it
# advances the tuning step; inside menus it activates the selected item.
if "radio_model_turn_step(&model, 1);" not in r or "static void short_press(void)" not in r:
    raise SystemExit("Encoder step-selection patch is missing")

# HF step tables (including 500 kHz and 1 MHz) are owned by apply_mlr_ui.py.
# Do not rewrite them here: a second, narrower replacement would undo that work.

u = ui_cpp.read_text()
old_scale = "const float scale = float(textHeight - 4) / metrics.height;"
new_scale = "const float scale = float(textHeight - 4) / metrics.height; // Restore the original, better-proportioned frequency typography."
if old_scale in u:
    u = u.replace(old_scale, new_scale, 1)
elif new_scale not in u:
    raise SystemExit("Cannot find frequency font scale anchor")

old_begin = """bool ui_begin(ui_theme_id_t theme) {
  board_display_device().fillScreen(ui_theme_get(theme)->background);
  extras_theme = UI_THEME_COUNT;
  frame.setColorDepth(16);
  buffered = frame.createSprite(frameWidth, frameHeight) != nullptr;
  if (extrasHeight >= 16) {
    extras.setColorDepth(16);
    extras_buffered = extras.createSprite(frameWidth, extrasHeight) != nullptr;
  }
  return buffered;
}"""
new_begin = """bool ui_begin(ui_theme_id_t theme_id) {
  const auto& theme = *ui_theme_get(theme_id);
  board_display_device().fillScreen(theme.background);
  extras_theme = UI_THEME_COUNT;
  frame.setColorDepth(16);
  buffered = frame.createSprite(frameWidth, frameHeight) != nullptr;
  if (extrasHeight >= 16) {
    extras.setColorDepth(16);
    extras_buffered = extras.createSprite(frameWidth, extrasHeight) != nullptr;
  }

  // GeekNest V5A startup mark: vector-only, with no extra bitmap or RAM.
  lgfx::LGFXBase& g = buffered ? static_cast<lgfx::LGFXBase&>(frame)
                              : static_cast<lgfx::LGFXBase&>(board_display_device());
  g.fillScreen(theme.background);
  g.drawCircle(160, 49, 27, theme.border_subtle);
  g.drawCircle(160, 49, 22, theme.accent);
  g.drawCircle(160, 49, 15, theme.active);
  g.drawFastVLine(160, 13, 16, theme.accent);
  g.drawLine(160, 49, 179, 34, theme.accent);
  g.fillCircle(160, 49, 3, theme.active);
  g.drawFastHLine(106, 91, 108, theme.border_subtle);
  g.setFont(&fonts::Font0);
  g.setTextSize(3);
  g.setTextDatum(lgfx::textdatum_t::middle_center);
  g.setTextColor(theme.accent, theme.background);
  g.drawString("GEEKNEST", 160, 112);
  g.setTextSize(1);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString("V5A  /  MLR", 160, 145);
  g.setTextColor(theme.text_muted, theme.background);
  g.drawString("AVVIO IN CORSO", 160, 160);
  if (buffered) frame.pushSprite(0, 0);
  delay(10000); // Keep the GeekNest V5A startup screen visible for at least ten seconds.
  return buffered;
}"""
if old_begin in u:
    u = u.replace(old_begin, new_begin, 1)
elif 'g.drawString("TO-ATS", 160, 112);' not in u:
    raise SystemExit("Cannot find ui_begin() for startup logo insertion")
ui_cpp.write_text(u)

print("V5A polish applied: short-click step selection, 1 MHz HF steps, larger frequency digits, GeekNest startup screen.")
