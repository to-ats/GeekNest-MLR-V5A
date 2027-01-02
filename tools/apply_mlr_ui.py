#!/usr/bin/env python3
"""MI-MINO V5A encoder menu and extended signal meter."""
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
  mlr_menu_open = !mlr_menu_open;
  mlr_menu_selected = 0;
  mlr_menu_edit = false;
  dirty = true;
}
""" + r[end:]

# Menu item selection changes radio settings. All options are reachable in the menu.
activate = """static void mlr_menu_activate(void) {
  si473x_reception_t* current = settings();
  const si473x_mode_t mode = radio_model_mode(&model);
  switch (mlr_menu_selected) {
    case 0: radio_model_turn_band(&model, 1); changed_configuration(); break;
    case 1: radio_model_turn_mode(&model, 1); changed_configuration(); break;
    case 2: radio_model_turn_step(&model, 1); break;
    case 3: {
      int count = 0; (void)si473x_bandwidths(mode, &count);
      if (count > 0) current->bandwidth = (current->bandwidth + 1) % count;
      reception_dirty = true; break;
    }
    case 4:
      current->gain = current->gain >= si473x_max_gain_index(mode) ? -1 : current->gain + 1;
      reception_dirty = true; break;
    case 5: current->soft_mute_db = current->soft_mute_db ? 0 : 16; reception_dirty = true; break;
    case 6: mlr_menu_open = false; break;
    default: break;
  }
  dirty = true;
}
"""
anchor = "static void short_press(void) {"
if "static void mlr_menu_activate(void)" not in r:
    if anchor not in r: raise SystemExit("short_press anchor missing")
    r = r.replace(anchor, activate + anchor, 1)
start = r.find("static void short_press(void) {")
end = r.find("\nstatic void turn(int delta) {", start)
r = r[:start] + """static void short_press(void) {
  // Short encoder press enters/leaves value-edit mode for the row selected by red key.
  if (!mlr_menu_open) return;
  if (mlr_menu_selected == 6) {
    mlr_menu_open = false;
    mlr_menu_edit = false;
  } else {
    mlr_menu_edit = !mlr_menu_edit;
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
    if (!mlr_menu_edit) return;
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
      case 5: current->soft_mute_db = current->soft_mute_db ? 0 : 16; reception_dirty = true; break;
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
  // Red side key advances only the highlighted row while the dropdown is visible.
  if ((pressed & BOARD_KEY_A) && mlr_menu_open) {
    mlr_menu_edit = false;
    mlr_menu_selected = (uint8_t)((mlr_menu_selected + 1) % 7);
    dirty = true;
  }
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
  // Open/close the dropdown only after a deliberate 3-second hold.
  if (pressed && !held && (uint32_t)(now - pressed_at) >= 3000U) {
    held = true;
    long_press();
  }
  // Releasing before 3 seconds confirms the highlighted row, if the menu is open.
  if (!pressed && previous_pressed && !held) short_press();
  if (!pressed) held = false;
  previous_pressed = pressed;
}
""" + r[end:]

decl = """#ifdef __cplusplus
extern \"C\" {
#endif
void ui_draw_main_menu(ui_theme_id_t theme, uint8_t selected, const char* const values[7]);
#ifdef __cplusplus
}
#endif
"""
if "ui_draw_main_menu" not in h: h += "\n" + decl
renderer = r'''
extern "C" void ui_draw_main_menu(ui_theme_id_t theme_id, uint8_t selected, const char* const values[7]) {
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
  g.drawString(mlr_menu_edit ? "Encoder ruota: modifica   Premi: conferma" : "Rosso: voce successiva   Encoder: modifica", 8, 158);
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
    ui_draw_main_menu(theme, mlr_menu_selected, values);
  } else ui_draw(&view);"""
if old not in r: raise SystemExit("draw call anchor missing")
r = r.replace(old, new, 1)

# Wide 30-segment S-meter. Remove the old narrow bar and its inline readouts.
meter = """  constexpr int signalLeft = 6, signalRight = rightControlX - 6, signalBarsWidth = 29;
  const int bars = stable ? constrain((signal.rssi * 30 + 63) / 127, 0, 30) : 0;
  // Extended S-meter spans almost the entire display width; the text row below
  // retains the tested status/readout spacing and clears the Step indicator.
  for (int i = 0; i < 30; ++i) {
    const uint16_t color = i < bars ? (i >= 27 ? theme.active : theme.status_positive) : theme.border_subtle;
    g.fillRect(signalLeft + i * 8, 89, 6, 4, color);
  }
  char rssi[16], snr[16];
  if (stable) {
    snprintf(rssi, sizeof rssi, "%udBuV", signal.rssi); snprintf(snr, sizeof snr, "SNR%udB", signal.snr);
  } else {
    snprintf(rssi, sizeof rssi, "--dBuV"); snprintf(snr, sizeof snr, "SNR--dB");
  }
  const char* status = failed ? "ERROR" : pending ? (view->seeking ? "SEEK" : "TUNING") :
                       stable ? (signal.valid ? "VALID" : "INVALID") : "--";
  const struct { const char* text; uint16_t color; } readings[] = {
    {rssi, theme.text_secondary}, {snr, theme.text_secondary},
    {status, failed ? theme.status_danger : stable && signal.valid ? theme.status_positive : theme.text_muted},
    {!stable ? "AFC --" : signal.afc_rail ? "AFC!" : "AFC OK", stable && signal.afc_rail ? theme.status_danger : theme.text_secondary},
    {"RDS", !rdsVisible || !view->rds_synchronized ? theme.text_muted :
            view->rds_receiving ? theme.status_positive : theme.active},
  };
  const int readingCount = band->fm ? 5 : 4;
  int textWidth = 0;
  for (int i = 0; i < readingCount; ++i) textWidth += g.textWidth(readings[i].text);
  const int freeSpace = signalRight - signalLeft - signalBarsWidth - textWidth;
  const int gap = freeSpace / readingCount, remainder = freeSpace % readingCount;
  int x = signalLeft + signalBarsWidth;
  for (int i = 0; i < readingCount; ++i) {
    x += gap + (i < remainder ? 1 : 0);
    g.setTextColor(readings[i].color, theme.background); g.setCursor(x, 95); g.print(readings[i].text);
    x += g.textWidth(readings[i].text);
  }
"""
start = u.find("  constexpr int signalLeft = 6, signalRight = rightControlX - 6, signalBarsWidth = 29;")
end = u.find("\n  const auto stepStyle =", start)
if start < 0 or end < 0: raise SystemExit("S-meter anchors missing")
u = u[:start] + meter + u[end:]
# Keep the compact step readout on the main screen; it is now informational only.
u = u.replace("lgfx::textdatum_t::middle_right", "lgfx::textdatum_t::top_right")
u = u.replace('g.drawString(values && values[i] ? values[i] : "--", 306, y + 8);',
              'g.drawString(values && values[i] ? values[i] : "--", 306, y + 3);')

# LW/MW only: disable AM AGC and force minimum attenuation (index 0 = maximum gain).
old_reception = """      if (!si473x_set_reception(&chip, settings())) fail(); else reception_dirty = false;"""
new_reception = """      si473x_reception_t active_reception = *settings();
      const uint32_t reception_rf_hz = radio_model_frequency(&model);
      const bool mlr_lw_mw = radio_model_mode(&model) == SI473X_AM && reception_rf_hz < 1800000;
      if (mlr_lw_mw) active_reception.gain = 0; // Minimum attenuation = maximum internal gain.
      if (!si473x_set_reception(&chip, &active_reception)) fail(); else reception_dirty = false;"""
if old_reception in r:
    r = r.replace(old_reception, new_reception, 1)
elif "const bool mlr_lw_mw = radio_model_mode(&model) == SI473X_AM && reception_rf_hz < 1800000;" not in r:
    raise SystemExit("Cannot find reception configuration point for LW/MW gain patch")

receiver.write_text(r); ui_h.write_text(h); ui_cpp.write_text(u)
print("OK: red side key toggles menu; encoder rotation navigates/tunes and click confirms; 30-segment S-meter.")
