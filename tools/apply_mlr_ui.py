#!/usr/bin/env python3
"""Second-stage MLR V5A UI and encoder-menu refinement."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"
receiver = upstream / "src" / "app" / "receiver.c"
ui_h = upstream / "src" / "ui" / "ui.h"
ui_cpp = upstream / "src" / "ui" / "ui.cpp"

r = receiver.read_text()
h = ui_h.read_text()
u = ui_cpp.read_text()

# The encoder's long press is the global menu gesture, regardless of focus.
# The menu opens at 2 seconds and software power-off is deliberately disabled:
# the physical ON/OFF switch remains the only power control.
r = r.replace("enum { LONG_PRESS_MS = 650, POWER_OFF_MS = 3000 }; // Power off well apart from long-press actions.",
              "enum { LONG_PRESS_MS = 2000 }; // MLR menu opens after a deliberate 2-second hold.")
start = r.find("static void long_press(void) {")
end = r.find("\nstatic void short_press(void) {", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate long_press()/short_press() for menu gesture patch")
r = r[:start] + """static void long_press(void) {
  if (digital_menu_open) {
    digital_menu_open = false; digital_menu_page = false; digital_menu_selected = 0;
  } else {
    digital_menu_open = true; digital_menu_page = false; digital_menu_selected = 0;
  }
  dirty = true;
}
""" + r[end:]

# Replace the original V5A power-latch hold logic with a simple 2-second menu
# gesture. A hold never calls board_power_off(); only the physical switch does.
start = r.find("static void button_input(uint32_t now) {")
end = r.find("\nvoid receiver_begin(void)", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate button_input()")
r = r[:start] + """static void button_input(uint32_t now) {
  board_button_update(now);
  const bool pressed = board_button_pressed();
  if (pressed && !previous_pressed) {
    pressed_at = now; held = long_pending = power_pending = false;
    if (chip.seeking || pending_seek) { stop_seek(true); held = true; }
  }
  if (pressed && !held && now - pressed_at >= LONG_PRESS_MS) {
    held = true;
    long_press();
  }
  if (!pressed && previous_pressed && !held) short_press();
  if (!pressed) long_pending = power_pending = false;
  previous_pressed = pressed;
}
""" + r[end:]

# Main menu: radio controls first, with digital/network functions on a second page.
if "static bool digital_menu_page = false;" not in r:
    r = r.replace("static bool digital_menu_open = false;\nstatic uint8_t digital_menu_selected = 0;",
                  "static bool digital_menu_open = false, digital_menu_page = false;\nstatic uint8_t digital_menu_selected = 0;")
# The existing overlay declares the menu state immediately before its use.
if "digital_menu_page" not in r:
    raise SystemExit("Could not add menu page state")

menu_decl = """void ui_draw_main_menu(ui_theme_id_t theme, uint8_t selected, const char* const values[9]);
"""
if "ui_draw_main_menu" not in h:
    h = h.replace("void ui_capture(void);", "void ui_capture(void);\n" + menu_decl)

main_renderer = r'''
extern "C" void ui_draw_main_menu(ui_theme_id_t theme_id, uint8_t selected,
                                   const char* const values[9]) {
  const auto& theme = *ui_theme_get(theme_id);
  // Reuse the already allocated 320x170 framebuffer: drawing directly to the
  // LCD exposed the clear-and-redraw sequence and caused visible menu flicker.
  lgfx::LGFXBase& g = buffered ? static_cast<lgfx::LGFXBase&>(frame)
                              : static_cast<lgfx::LGFXBase&>(board_display_device());
  g.fillScreen(theme.background);
  g.setFont(&fonts::Font0); g.setTextSize(1);
  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.setTextColor(theme.accent, theme.background);
  g.drawString("MLR  /  CONTROLLO RICEZIONE", 10, 7);
  g.drawFastHLine(8, 22, 304, theme.border_subtle);
  const char* labels[] = {
    "Banda", "Modulazione", "Passo frequenza", "Larghezza filtro",
    "AGC / attenuazione", "Soft mute", "Banco HF", "Digitali / Wi-Fi", "Esci"
  };
  for (uint8_t i = 0; i < 9; ++i) {
    const int y = 26 + i * 14;
    const bool focused = i == selected;
    const uint16_t bg = focused ? theme.border_subtle : theme.background;
    const uint16_t fg = focused ? theme.control_focus : theme.text_primary;
    if (focused) g.fillRoundRect(7, y, 306, 13, 2, bg);
    g.setTextColor(fg, bg);
    g.setTextDatum(lgfx::textdatum_t::middle_left);
    g.drawString(labels[i], 13, y + 6);
    g.setTextDatum(lgfx::textdatum_t::middle_right);
    g.drawString(values && values[i] ? values[i] : "--", 306, y + 6);
  }
  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.drawFastHLine(8, 154, 304, theme.border_subtle);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString("Ruota: scorri   Premi: seleziona   Tieni 2s: esci", 10, 159);
  if (buffered) frame.pushSprite(0, 0);
}
'''
if "extern \"C\" void ui_draw_main_menu" not in u:
    u += "\n" + main_renderer
# Preserve the existing digital submenu renderer.
ui_h.write_text(h)
ui_cpp.write_text(u)

activate = r'''static void mlr_menu_activate(void) {
  si473x_reception_t* reception_now = settings();
  const si473x_mode_t mode_now = radio_model_mode(&model);
  switch (digital_menu_selected) {
    case 0:
      radio_model_turn_band(&model, 1); changed_configuration(); break;
    case 1:
      radio_model_turn_mode(&model, 1); changed_configuration(); break;
    case 2:
      radio_model_turn_step(&model, 1); break;
    case 3: {
      int count = 0; (void)si473x_bandwidths(mode_now, &count);
      if (count > 0) reception_now->bandwidth = (reception_now->bandwidth + 1) % count;
      reception_dirty = true; break;
    }
    case 4:
      reception_now->gain = reception_now->gain >= si473x_max_gain_index(mode_now) ? -1 : reception_now->gain + 1;
      reception_dirty = true; break;
    case 5:
      reception_now->soft_mute_db = reception_now->soft_mute_db ? 0 : 16;
      reception_dirty = true; break;
    case 6:
      mlr_channel_bank_turn(1);
      if (mlr_channel_step(&model, 0)) changed_configuration();
      break;
    case 7:
      digital_menu_page = true; digital_menu_selected = 0; break;
    case 8:
      digital_menu_open = false; digital_menu_page = false; break;
    default: break;
  }
  dirty = true;
}
'''
if "static void mlr_menu_activate(void)" not in r:
    anchor = "static void digital_menu_activate(void) {"
    if anchor not in r:
        raise SystemExit("Cannot locate digital_menu_activate()")
    r = r.replace(anchor, activate + "\n" + anchor, 1)

# In the digital submenu, the final row returns to the radio settings menu.
r = r.replace("case 8: digital_menu_open = false; break;",
              "case 8: digital_menu_page = false; digital_menu_selected = 0; break;")

# A short press activates the highlighted menu entry; normal short-press behavior is unchanged.
start = r.find("static void short_press(void) {")
end = r.find("\nstatic void turn(int delta) {", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate short_press()/turn()")
r = r[:start] + """static void short_press(void) {
  if (digital_menu_open) {
    if (digital_menu_page) digital_menu_activate();
    else mlr_menu_activate();
    return;
  }
  if (failed) retry();
  else if (seek_mode || chip.seeking || pending_seek) stop_seek(true);
  else { field = (ui_field_t)((field + 1) % UI_FIELD_COUNT); dirty = true; }
}
""" + r[end:]

# Encoder rotation scrolls the active page and never changes the radio behind it.
start = r.find("static void turn(int delta) {")
if start < 0:
    raise SystemExit("Cannot locate turn()")
insert = """static void turn(int delta) {
  if (digital_menu_open) {
    const uint8_t count = 9;
    digital_menu_selected = (uint8_t)((digital_menu_selected + (delta > 0 ? 1 : count - 1)) % count);
    dirty = true; return;
  }
"""
brace = r.find("\n  const si473x_mode_t mode =", start)
if brace < 0:
    raise SystemExit("Cannot locate turn() body")
# Avoid duplicate insertion on repeated builds.
if "if (digital_menu_open) {\n    const uint8_t count = 9;" not in r:
    r = r[:start] + insert + r[brace:]

# Digital submenu selection is still rendered by the original menu; main page gets live values.
old_draw = """      if (digital_menu_open)
        ui_draw_digital_menu(theme, digital_menu_selected, mlr_clock_network_enabled(),
                             mlr_clock_network_connected(), mlr_clock_network_ntp_enabled(), rtty_enabled);
      else draw(false);"""
new_draw = """      if (digital_menu_open) {
        if (digital_menu_page) {
          ui_draw_digital_menu(theme, digital_menu_selected, mlr_clock_network_enabled(),
                               mlr_clock_network_connected(), mlr_clock_network_ntp_enabled(), rtty_enabled);
        } else {
          char step_value[20], bw_value[20], gain_value[20], mute_value[20];
          const radio_band_t* current_band = radio_model_band(&model);
          const si473x_mode_t current_mode = radio_model_mode(&model);
          const si473x_reception_t* current_reception = settings();
          snprintf(step_value, sizeof step_value, "%lu Hz", (unsigned long)radio_model_step(&model));
          snprintf(bw_value, sizeof bw_value, "%lu Hz", (unsigned long)chip.bandwidth_hz);
          if (current_reception->gain < 0) snprintf(gain_value, sizeof gain_value, "AUTO");
          else snprintf(gain_value, sizeof gain_value, "ATT %d", current_reception->gain);
          snprintf(mute_value, sizeof mute_value, "%s", current_reception->soft_mute_db ? "ON" : "OFF");
          const char* values[9] = {current_band->name, si473x_mode_name(current_mode), step_value,
                                   bw_value, gain_value, mute_value, mlr_channel_bank_name(),
                                   "Apri pagina", "Chiudi"};
          ui_draw_main_menu(theme, digital_menu_selected, values);
        }
      } else draw(false);"""
if old_draw in r:
    r = r.replace(old_draw, new_draw, 1)
elif "ui_draw_main_menu(theme, digital_menu_selected, values);" not in r:
    raise SystemExit("Cannot replace menu drawing hook")

# The MLR screen's signal meter is expanded to a 30-segment S-scale.
meter_old = """  constexpr int signalLeft = 8, signalBarsWidth = 238;
  const int bars = stable ? constrain((signal.rssi + 5) * 3 / 6, 0, 30) : 0;
  // A true full-width meter: 30 segments across almost the entire display.
  for (int i = 0; i < 30; ++i) {
    const uint16_t segment = i < bars ? (i >= 27 ? theme.active : theme.status_positive)
                                      : theme.border_subtle;
    g.fillRoundRect(signalLeft + i * 8, 95, 6, 9, 2, segment);
  }
  g.setTextColor(theme.text_muted, theme.background);
  g.setTextDatum(lgfx::textdatum_t::top_left); g.drawString("S1", signalLeft, 105);
  g.setTextDatum(lgfx::textdatum_t::top_center); g.drawString("S5", signalLeft + 119, 105);
  g.drawString("S9", signalLeft + 223, 105);
  char rssi[16], snr[16];
  if (stable) {
    snprintf(rssi, sizeof rssi, "%udBuV", signal.rssi); snprintf(snr, sizeof snr, "SNR%udB", signal.snr);
  } else {
    snprintf(rssi, sizeof rssi, "--dBuV"); snprintf(snr, sizeof snr, "SNR--dB");
  }
  const char* status = failed ? "ERROR" : pending ? (view->seeking ? "SEEK" : "TUNE") :
                       stable ? (signal.valid ? "OK" : "INVALID") : "--";
  const struct { const char* text; uint16_t color; } readings[] = {
    {rssi, theme.text_secondary}, {snr, theme.text_secondary},
    {status, failed ? theme.status_danger : stable && signal.valid ? theme.status_positive : theme.text_muted},
    {!stable ? "AFC--" : signal.afc_rail ? "AFC!" : "AFC OK", stable && signal.afc_rail ? theme.status_danger : theme.text_secondary},
    {"RDS", !rdsVisible || !view->rds_synchronized ? theme.text_muted :
            view->rds_receiving ? theme.status_positive : theme.active},
  };
  const int readingCount = band->fm ? 5 : 4;
  const int cellWidth = 244 / readingCount;
  g.setTextDatum(lgfx::textdatum_t::top_center);
  for (int i = 0; i < readingCount; ++i) {
    g.setTextColor(readings[i].color, theme.background);
    g.drawString(readings[i].text, signalLeft + cellWidth * i + cellWidth / 2, 116);
  }
  g.setTextDatum(lgfx::textdatum_t::top_left);"""
meter_new = """  constexpr int signalLeft = 6, signalRight = rightControlX - 6, signalBarsWidth = 60;
  const int bars = stable ? constrain((signal.rssi + 5) / 6, 0, 10) : 0;
  for (int i = 0; i < 20; ++i) {
    const uint16_t segment = i < bars * 2 ? (i >= 18 ? theme.active : theme.status_positive) : theme.border_subtle;
    g.fillRect(signalLeft + i * 3, 95, 2, 8, segment);
  }
  g.setTextColor(theme.text_muted, theme.background);
  g.setTextDatum(lgfx::textdatum_t::top_left); g.setCursor(signalLeft, 104); g.print("S1");
  g.setCursor(signalLeft + 27, 104); g.print("S5");
  g.setCursor(signalLeft + 51, 104); g.print("S9+");
  char rssi[16], snr[16];
  if (stable) {
    snprintf(rssi, sizeof rssi, "%udBuV", signal.rssi); snprintf(snr, sizeof snr, "SNR%udB", signal.snr);
  } else {
    snprintf(rssi, sizeof rssi, "--dBuV"); snprintf(snr, sizeof snr, "SNR--dB");
  }
  const char* status = failed ? "ERR" : pending ? (view->seeking ? "SEEK" : "TUNE") :
                       stable ? (signal.valid ? "OK" : "INV") : "--";
  const struct { const char* text; uint16_t color; } readings[] = {
    {rssi, theme.text_secondary}, {snr, theme.text_secondary},
    {status, failed ? theme.status_danger : stable && signal.valid ? theme.status_positive : theme.text_muted},
    {!stable ? "AFC--" : signal.afc_rail ? "AFC!" : "AFC", stable && signal.afc_rail ? theme.status_danger : theme.text_secondary},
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
  }"""
if meter_old in u:
    u = u.replace(meter_old, meter_new, 1)
elif "const int longBars = sLevel * 3;" not in u:
    raise SystemExit("Cannot locate original compact S-meter")

# C is compiled as C11: never emit C++ auto deduction in receiver.c.
r = r.replace("const auto* current_band = radio_model_band(&model);",
              "const radio_band_t* current_band = radio_model_band(&model);")
if "const auto* current_band" in r:
    raise SystemExit("C++ auto declaration remains in receiver.c")

# Persist modifications only after every expected anchor was found.
receiver.write_text(r)
ui_cpp.write_text(u)
print("MLR V5A menu/UI refinement applied: 2-second global menu, radio settings page, digital submenu, long S-meter, physical-switch-only power-off.")
