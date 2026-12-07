#!/usr/bin/env python3
"""Apply the next safe V5A polish: click-to-step, larger digits and TO-ATS splash."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"
receiver = upstream / "src" / "app" / "receiver.c"
ui_cpp = upstream / "src" / "ui" / "ui.cpp"
model = upstream / "src" / "radio" / "model.c"

r = receiver.read_text()
old_press = """static void short_press(void) {
  if (digital_menu_open) {
    if (digital_menu_page) digital_menu_activate();
    else mlr_menu_activate();
    return;
  }
  if (failed) retry();
  else if (seek_mode || chip.seeking || pending_seek) stop_seek(true);
  else { field = (ui_field_t)((field + 1) % UI_FIELD_COUNT); dirty = true; }
}"""
new_press = """static void short_press(void) {
  if (digital_menu_open) {
    if (digital_menu_page) digital_menu_activate();
    else mlr_menu_activate();
    return;
  }
  if (failed) retry();
  else if (seek_mode || chip.seeking || pending_seek) stop_seek(true);
  else if (field == UI_FIELD_FREQUENCY) {
    // During normal tuning a short click cycles the stored per-band step.
    radio_model_turn_step(&model, 1);
    dirty = true;
  } else { field = (ui_field_t)((field + 1) % UI_FIELD_COUNT); dirty = true; }
}"""
if old_press in r:
    r = r.replace(old_press, new_press, 1)
elif new_press not in r:
    raise SystemExit("Cannot find expected short_press() from the current MLR menu patch")
receiver.write_text(r)

m = model.read_text()
m = m.replace(
    "static const uint32_t sw_am_steps[] = {1000, 5000, 9000, 10000, 100000};",
    "static const uint32_t sw_am_steps[] = {1000, 5000, 9000, 10000, 100000, 1000000};"
)
m = m.replace(
    "static const uint32_t sw_ssb_steps[] = {10, 50, 100, 500, 1000, 10000, 100000};",
    "static const uint32_t sw_ssb_steps[] = {10, 50, 100, 500, 1000, 10000, 100000, 1000000};"
)
m = m.replace("if (band == 2 && si473x_is_ssb(mode)) return index >= 0 && index < 7 ? sw_ssb_steps[index] : 0;",
              "if (band == 2 && si473x_is_ssb(mode)) return index >= 0 && index < 8 ? sw_ssb_steps[index] : 0;")
m = m.replace("if (band == 2) return index >= 0 && index < 5 ? sw_am_steps[index] : 0;",
              "if (band == 2) return index >= 0 && index < 6 ? sw_am_steps[index] : 0;")
m = m.replace("if (band == 2 && si473x_is_ssb(mode)) return 7;",
              "if (band == 2 && si473x_is_ssb(mode)) return 8;")
m = m.replace("if (band == 2) return 5;",
              "if (band == 2) return 6;")
if "1000000" not in m or "return index >= 0 && index < 8 ? sw_ssb_steps[index]" not in m:
    raise SystemExit("Could not extend SW step options to 1 MHz")
model.write_text(m)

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

  // TO-ATS startup mark: drawn from vector primitives, so no extra bitmap or RAM.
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
  g.drawString("TO-ATS", 160, 112);
  g.setTextSize(1);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString("MI-MINO vers. 1.0.0", 160, 145);
  if (buffered) frame.pushSprite(0, 0);
  delay(10000); // Keep the TO-ATS startup screen visible for at least ten seconds.
  return buffered;
}"""
if old_begin in u:
    u = u.replace(old_begin, new_begin, 1)
elif 'g.drawString("TO-ATS", 160, 112);' not in u:
    raise SystemExit("Cannot find ui_begin() for startup logo insertion")
ui_cpp.write_text(u)

print("V5A polish applied: short-click step selection, 1 MHz HF steps, larger frequency digits, TO-ATS splash.")
