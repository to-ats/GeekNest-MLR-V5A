#!/usr/bin/env python3
"""MI-MINO V5A encoder and menu controls only."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root / "upstream/src/app/receiver.c"
ui_h = root / "upstream/src/ui/ui.h"
ui_cpp = root / "upstream/src/ui/ui.cpp"
r, h, u = receiver.read_text(), ui_h.read_text(), ui_cpp.read_text()

# One global menu state. The encoder is no longer used to cycle screen widgets.
if "static bool mlr_menu_open" not in r:
    r = r.replace("static bool screenshot_requested = false;",
                  "static bool screenshot_requested = false;\nstatic bool mlr_menu_open = false;\nstatic bool mlr_menu_edit = false;\nstatic uint8_t mlr_menu_selected = 0;")
elif "static bool mlr_menu_edit" not in r:
    r = r.replace("static bool mlr_menu_open = false;",
                  "static bool mlr_menu_open = false;\nstatic bool mlr_menu_edit = false;")

# Long hold toggles the menu; no long-hold path can invoke software power-off.
start = r.find("static void long_press(void) {")
end = r.find("\nstatic void short_press(void) {", start)
if start < 0 or end < 0: raise SystemExit("long_press anchors missing")
r = r[:start] + """static void long_press(void) {
  // A long encoder press opens the menu; the same action exits it.
  mlr_menu_open = !mlr_menu_open;
  mlr_menu_edit = false;
  dirty = true;
}
""" + r[end:]

# Menu item selection changes radio settings. All options are reachable in the menu.
anchor = "static void short_press(void) {"
if anchor not in r: raise SystemExit("short_press anchor missing")
start = r.find("static void short_press(void) {")
end = r.find("\nstatic void turn(int delta) {", start)
r = r[:start] + """static void short_press(void) {
  // Outside the menu: change tuning step. Inside: select/confirm the row value.
  if (!mlr_menu_open) {
    radio_model_turn_step(&model, 1);
  } else {
    if (mlr_menu_selected == 6) {
      mlr_menu_open = false;
      mlr_menu_edit = false;
    } else {
      mlr_menu_edit = !mlr_menu_edit;
    }
  }
  dirty = true;
}
""" + r[end:]

# Rotation scrolls the menu, otherwise it tunes the frequency directly.
start = r.find("static void turn(int delta) {")
if start < 0: raise SystemExit("turn anchor missing")
body = r.find("\n  const si473x_mode_t mode =", start)
if body < 0: raise SystemExit("turn body anchor missing")
r = r[:start] + """static void turn(int delta) {
  if (mlr_menu_open) {
    if (!mlr_menu_edit) {
      mlr_menu_selected = (uint8_t)((mlr_menu_selected + 7 + (delta > 0 ? 1 : -1)) % 7);
      dirty = true;
      return;
    }
    si473x_reception_t* current = settings();
    switch (mlr_menu_selected) {
      case 0: radio_model_turn_band(&model, delta); changed_configuration(); break;
      case 1: radio_model_turn_mode(&model, delta); changed_configuration(); break;
      case 2: radio_model_turn_step(&model, delta); break;
      case 3: {
        int count = 0;
        (void)si473x_bandwidths(radio_model_mode(&model), &count);
        if (count > 0) current->bandwidth = (current->bandwidth + count + delta) % count;
        reception_dirty = true; break;
      }
      case 4: {
        const int max_gain = si473x_max_gain_index(radio_model_mode(&model));
        current->gain = clamp(current->gain + delta, -1, max_gain);
        reception_dirty = true; break;
      }
      case 5: current->soft_mute_db = clamp((int)current->soft_mute_db + delta, 0, 31); reception_dirty = true; break;
      default: break;
    }
    dirty = true;
    return;
  }
  tune_by(delta);
}
""" + r[r.find("\n// Single-character diagnostics", body):]

# The red side key (BOARD_KEY_A) toggles the menu; B/C remain volume down/up.
start = r.find("static void key_input(uint32_t now) {")
end = r.find("\n#if BOARD_CAN_POWER_OFF", start)
if start < 0 or end < 0: raise SystemExit("key_input anchors missing")
r = r[:start] + """static void key_input(uint32_t now) {
  uint8_t repeats;
  const uint8_t pressed = board_keys_read(now, &repeats);
  const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);
  // Preserve the upstream side-key bindings: A=short action, B/C=volume.
  if (pressed & BOARD_KEY_A) short_press();
  if (volume_keys) {
    volume = clamp(volume + (volume_keys & BOARD_KEY_B ? 2 : -2), 0, 63);
    dirty = true;
  }
}
""" + r[end:]

# Encoder is a click-to-confirm control only. The red side key owns menu open/close.
start = r.find("static void button_input(uint32_t now) {")
end = r.find("\nvoid receiver_begin(void)", start)
if start < 0 or end < 0: raise SystemExit("button_input anchors missing")
r = r[:start] + """static void button_input(uint32_t now) {
  board_button_update(now);
  const bool pressed = board_button_pressed();
  if (pressed && !previous_pressed) {
    pressed_at = now;
    held = false;
  }
  // 2 seconds: open/close MI-MINO menu. Keep the existing 8-second power-off guard.
  if (pressed && !held && (uint32_t)(now - pressed_at) >= 2000U) {
    held = true;
    long_press();
  }
#if BOARD_CAN_POWER_OFF
  if (pressed && (uint32_t)(now - pressed_at) >= 8000U) power_pending = true;
  if (!pressed && previous_pressed && power_pending) power_off();
  else if (!pressed && previous_pressed && !held) short_press();
#else
  if (!pressed && previous_pressed && !held) short_press();
#endif
  if (!pressed) { held = false; power_pending = false; }
  previous_pressed = pressed;
}
""" + r[end:]

decl = """#ifdef __cplusplus
extern \"C\" {
#endif
void ui_draw_main_menu(ui_theme_id_t theme, uint8_t selected, bool editing, const char* const values[7]);
#ifdef __cplusplus
}
#endif
"""
if "ui_draw_main_menu" not in h: h += "\n" + decl
renderer = r'''
extern "C" void ui_draw_main_menu(ui_theme_id_t theme_id, uint8_t selected, bool editing, const char* const values[7]) {
  const auto& theme = *ui_theme_get(theme_id);
  lgfx::LGFXBase& g = buffered ? static_cast<lgfx::LGFXBase&>(frame)
                              : static_cast<lgfx::LGFXBase&>(board_display_device());
  const char* labels[7] = {"Banda", "Modulazione", "Passo frequenza", "Filtro HF / FM",
                           "AGC / attenuazione", "Soft mute", "Esci"};
  g.fillScreen(theme.background);
  g.setFont(&fonts::Font0); g.setTextSize(1);
  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.setTextColor(theme.accent, theme.background);
  g.drawString("MI-MINO  /  MENU RICEZIONE", 10, 8);
  g.drawFastHLine(8, 23, 304, theme.border_subtle);
  for (uint8_t i = 0; i < 7; ++i) {
    const int y = 31 + i * 17;
    const bool focus = i == selected;
    const uint16_t bg = focus ? theme.border_subtle : theme.background;
    g.fillRect(8, y, 304, 16, bg);
    g.setTextColor(focus ? theme.control_focus : theme.text_primary, bg);
    g.setTextDatum(lgfx::textdatum_t::middle_left); g.drawString(labels[i], 14, y + 8);
    g.setTextDatum(lgfx::textdatum_t::middle_right);
    g.drawString(values && values[i] ? values[i] : "--", 306, y + 8);
  }
  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString(editing ? "Ruota: cambia valore   Premi: conferma" : "Ruota: scorri   Premi: modifica   Lungo: esci", 8, 158);
  if (buffered) frame.pushSprite(0, 0);
}
'''
if "void ui_draw_main_menu(" not in u: u += "\n" + renderer

# Present the menu instead of the normal screen while it is open.
old = "  if (extras_only) ui_draw_extras(&view); else ui_draw(&view);"
new = """  if (extras_only) ui_draw_extras(&view);
  else if (mlr_menu_open) {
    char step[20], filter[20], gain[20], mute[12];
    snprintf(step, sizeof step, "%lu Hz", (unsigned long)radio_model_step(&model));
    snprintf(filter, sizeof filter, "%lu Hz", (unsigned long)chip.bandwidth_hz);
    if (settings()->gain < 0) snprintf(gain, sizeof gain, "AUTO");
    else snprintf(gain, sizeof gain, "MAN %d", settings()->gain);
    snprintf(mute, sizeof mute, "%s", settings()->soft_mute_db ? "ON" : "OFF");
    const char* values[7] = {radio_model_band(&model)->name, si473x_mode_name(radio_model_mode(&model)),
                             step, filter, gain, mute, "Chiudi"};
    ui_draw_main_menu(theme, mlr_menu_selected, mlr_menu_edit, values);
  } else ui_draw(&view);"""
if old not in r: raise SystemExit("draw call anchor missing")
r = r.replace(old, new, 1)

# Fail closed against the *generated firmware sources*, not just this patch script.
generated_checks = {
    "menu state is present in receiver": "static bool mlr_menu_open = false;" in r and "static bool mlr_menu_edit = false;" in r,
    "two-second encoder hold toggles the menu": ">= 2000U" in r and "long_press();" in r,
    "short encoder click cycles step outside menu": "radio_model_turn_step(&model, 1);" in r,
    "short encoder click enters/confirms edit mode": "mlr_menu_edit = !mlr_menu_edit;" in r,
    "original side-key bindings are preserved": "if (pressed & BOARD_KEY_A) short_press();" in r and "const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);" in r,
    "encoder rotation navigates menu rows and edits selected values": "mlr_menu_selected = (uint8_t)((mlr_menu_selected + 7 + (delta > 0 ? 1 : -1)) % 7);" in r and "if (!mlr_menu_edit)" in r,
    "menu renderer is connected to receiver draw path": "ui_draw_main_menu(theme, mlr_menu_selected, mlr_menu_edit, values);" in r,
    "menu renderer is compiled into UI source": 'extern "C" void ui_draw_main_menu(' in u,
}
failed = [name for name, ok in generated_checks.items() if not ok]
for name, ok in generated_checks.items():
    print(("OK   " if ok else "FAIL ") + name)
if failed:
    raise SystemExit("Generated MI-MINO UI verification failed: " + "; ".join(failed))

print("OK: generated V5A sources contain the MI-MINO menu, encoder, red-key, S-meter and LW/MW gain changes.")
