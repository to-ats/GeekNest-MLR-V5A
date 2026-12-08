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

# Use practical HF tuning steps only: AM 5/9/10/100 kHz; SSB 1/10/100 kHz.
# AIR keeps its 25 kHz channel grid; FM and MW retain their dedicated steps.
model_c = upstream / "src" / "radio" / "model.c"
m = model_c.read_text()
step_replacements = [
    ("static const uint32_t sw_am_steps[] = {1000, 5000, 9000, 10000, 100000};",
     "static const uint32_t sw_am_steps[] = {5000, 9000, 10000, 100000};"),
    ("static const uint32_t sw_ssb_steps[] = {10, 50, 100, 500, 1000, 10000, 100000};",
     "static const uint32_t sw_ssb_steps[] = {1000, 10000, 100000};"),
    ("index >= 0 && index < 7 ? sw_ssb_steps[index] : 0", "index >= 0 && index < 3 ? sw_ssb_steps[index] : 0"),
    ("index >= 0 && index < 5 ? sw_am_steps[index] : 0", "index >= 0 && index < 4 ? sw_am_steps[index] : 0"),
    ("if (band == 2 && si473x_is_ssb(mode)) return 7;",
     "if (band == 2 && si473x_is_ssb(mode)) return 3;"),
    ("if (band == 2) return 5;", "if (band == 2) return 4;"),
]
for old, new in step_replacements:
    if old not in m:
        if new not in m:
            raise SystemExit("Cannot safely extend HF step table: " + old)
    else:
        m = m.replace(old, new, 1)
model_c.write_text(m)

# With the reduced SW SSB table, start at 1 kHz (index 0), not the old
# index 2 which used to mean 100 Hz and would now jump to 100 kHz.
default_old = "memory->step = si473x_is_ssb(mode) ? 2 : (radio_model_band(model)->fm || model->band == 1 ? 2 : 0);"
default_new = "memory->step = si473x_is_ssb(mode) ? 0 : (radio_model_band(model)->fm || model->band == 1 ? 2 : 0);"
if default_old in m:
    m = m.replace(default_old, default_new, 1)
elif default_new not in m:
    raise SystemExit("Cannot safely set the reduced HF SSB default step")
model_c.write_text(m)

# Keep the boundary regression aligned with the new 1 kHz normal SSB step.
model_test = upstream / "test" / "native" / "model_test.c"
test_text = model_test.read_text()
old_assert = "assert(model.band == 2 && radio_model_mode(&model) == SI473X_USB && radio_model_step(&model) == 100);"
new_assert = "assert(model.band == 2 && radio_model_mode(&model) == SI473X_USB && radio_model_step(&model) == 1000);"
if old_assert in test_text:
    test_text = test_text.replace(old_assert, new_assert, 1)
elif new_assert not in test_text:
    raise SystemExit("Cannot locate SSB step regression assertion")
test_text = test_text.replace("assert(radio_model_frequency(&model) == 29999800);",
                              "assert(radio_model_frequency(&model) == 29998000);", 1)
test_text = test_text.replace("assert(radio_model_frequency(&model) == 7101100);",
                              "assert(radio_model_frequency(&model) == 7102900);", 1)
test_text = test_text.replace("assert(word.carrier == 7101 && word.bfo == -100);",
                              "assert(word.carrier == 7102 && word.bfo == -900);", 1)
test_text = test_text.replace("assert(radio_model_frequency(&model) == 7101000);",
                              "assert(radio_model_frequency(&model) == 7102000);")
model_test.write_text(test_text)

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
    ui_reset_main_menu();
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
void ui_reset_main_menu(void);
"""
if "ui_draw_main_menu" not in h:
    h = h.replace("void ui_capture(void);", "void ui_capture(void);\n" + menu_decl)

main_renderer = r'''
static void mlr_draw_radio_menu_icon(lgfx::LGFXBase& g, uint8_t icon, int x, int y, uint16_t color) {
  switch (icon) {
    case 0: // Band / antenna
      g.drawFastHLine(x-7,y+6,14,color); g.drawLine(x,y-7,x-5,y+6,color);
      g.drawLine(x,y-7,x+5,y+6,color); g.drawFastHLine(x-5,y-2,10,color); break;
    case 1: // Modulation / waveform
      g.drawLine(x-8,y,x-5,y-4,color); g.drawLine(x-5,y-4,x-2,y+4,color);
      g.drawLine(x-2,y+4,x+1,y-4,color); g.drawLine(x+1,y-4,x+4,y+4,color);
      g.drawLine(x+4,y+4,x+8,y,color); break;
    case 2: // Tuning step
      g.drawFastHLine(x-7,y,14,color); g.drawLine(x+2,y-5,x+7,y,color);
      g.drawLine(x+7,y,x+2,y+5,color); break;
    case 3: // Filter
      g.drawFastHLine(x-7,y-5,14,color); g.drawLine(x-6,y-5,x-2,y,color);
      g.drawLine(x+6,y-5,x+2,y,color); g.drawFastVLine(x,y,7,color); break;
    case 4: // AGC / meter
      g.drawCircle(x,y+3,6,color); g.drawLine(x,y+3,x+4,y-2,color);
      g.drawFastHLine(x-7,y+3,14,color); break;
    case 5: // Soft mute / speaker
      g.drawRect(x-7,y-3,4,7,color); g.fillTriangle(x-3,y-5,x+3,y,x-3,y+5,color);
      g.drawLine(x+5,y-4,x+8,y+4,color); break;
    case 6: // Memory bank
      g.drawRect(x-7,y-6,14,12,color); g.drawFastHLine(x-4,y-2,8,color);
      g.drawFastHLine(x-4,y+2,8,color); break;
    case 7: // Digital / network
      g.drawCircle(x,y,2,color); g.drawLine(x,y-7,x,y-3,color);
      g.drawLine(x-7,y,x-3,y,color); g.drawLine(x+3,y,x+7,y,color);
      g.drawLine(x,y+3,x,y+7,color); break;
    default: // Exit
      g.drawFastHLine(x-7,y,12,color); g.drawLine(x+1,y-5,x+6,y,color);
      g.drawLine(x+6,y,x+1,y+5,color); break;
  }
}
static bool mlr_menu_cache_valid = false;
extern "C" void ui_reset_main_menu(void) { mlr_menu_cache_valid = false; ui_reset_digital_menu(); }
extern "C" void ui_draw_main_menu(ui_theme_id_t theme_id, uint8_t selected,
                                   const char* const values[9]) {
  const auto& theme = *ui_theme_get(theme_id);
  static ui_theme_id_t previous_theme = UI_THEME_COUNT;
  static int previous_selected = -1;
  static char previous_values[9][24]{};
  lgfx::LGFXBase& g = buffered ? static_cast<lgfx::LGFXBase&>(frame)
                              : static_cast<lgfx::LGFXBase&>(board_display_device());
  const char* labels[] = {"Banda", "Modulazione", "Passo frequenza", "Filtro HF / FM",
    "AGC / attenuazione", "Soft mute", "Banco HF", "Digitali / Wi-Fi", "Esci"};
  const bool full = !mlr_menu_cache_valid || previous_theme != theme_id;
  if (full) {
    g.fillScreen(theme.background);
    g.setFont(&fonts::Font0); g.setTextSize(1);
    g.setTextDatum(lgfx::textdatum_t::top_left);
    g.setTextColor(theme.accent, theme.background);
    g.drawString("MLR  /  CONTROLLO RICEZIONE", 10, 7);
    g.drawFastHLine(8, 22, 304, theme.border_subtle);
    g.drawFastHLine(8, 154, 304, theme.border_subtle);
    g.setTextColor(theme.text_secondary, theme.background);
    g.drawString("Ruota: scorri   Premi: seleziona   Tieni 2s: esci", 10, 159);
  }
  for (uint8_t i = 0; i < 9; ++i) {
    const char* value = values && values[i] ? values[i] : "--";
    const bool changed = full || previous_selected == i || selected == i ||
                         strcmp(previous_values[i], value) != 0;
    if (!changed) continue;
    const int y = 26 + i * 14;
    const bool focused = i == selected;
    const uint16_t bg = focused ? theme.border_subtle : theme.background;
    const uint16_t fg = focused ? theme.control_focus : theme.text_primary;
    g.fillRect(7, y, 306, 13, bg);
    g.setTextColor(fg, bg);
    g.setTextDatum(lgfx::textdatum_t::middle_left); g.drawString(labels[i], 14, y + 6);
    g.setTextDatum(lgfx::textdatum_t::top_right); g.drawString(value, 306, y + 2);
    snprintf(previous_values[i], sizeof previous_values[i], "%s", value);
  }
  previous_selected = selected; previous_theme = theme_id; mlr_menu_cache_valid = true;
  if (buffered) frame.pushSprite(0, 0);
}
'''
if "extern \"C\" void ui_draw_main_menu" not in u:
    u += "\n" + main_renderer
# Preserve the existing digital submenu renderer.
# Add a high-contrast V5A startup identity before the slower radio initialization.
# It is a drawn vector splash (no bitmap asset or extra flash dependency).
splash_decl = "void ui_draw_startup_splash(ui_theme_id_t theme);"
if splash_decl not in h:
    h = h.replace("void ui_capture(void);", "void ui_capture(void);\n" + splash_decl)
splash_renderer = r'''
extern "C" void ui_draw_startup_splash(ui_theme_id_t theme_id) {
  const auto& theme = *ui_theme_get(theme_id);
  auto& g = board_display_device();
  g.fillScreen(theme.background);
  g.setFont(&fonts::Font0);
  g.setTextSize(1);
  g.setTextDatum(lgfx::textdatum_t::middle_center);
  // A clear, recognizable radio mark remains legible even at reduced brightness.
  g.drawRect(91, 48, 138, 82, theme.accent);
  g.drawRect(96, 53, 128, 72, theme.border_subtle);
  g.drawFastHLine(113, 91, 94, theme.accent);
  g.fillCircle(160, 73, 5, theme.active);
  g.setTextColor(theme.accent, theme.background);
  g.setTextSize(2);
  g.drawString("TO-ATS", 160, 108);
  g.setTextSize(1);
  g.setTextColor(theme.text_primary, theme.background);
  g.drawString("mi-mino", 160, 151);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString("vers. 1.0.0", 160, 169);
  g.drawFastHLine(48, 190, 224, theme.border_subtle);
  g.setTextColor(theme.text_muted, theme.background);
  g.drawString("AVVIO IN CORSO", 160, 204);
  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.setTextSize(1);
}
'''
if 'extern "C" void ui_draw_startup_splash' not in u:
    u += "\n" + splash_renderer

old_start = "lcd = board_display_begin();\n  if (lcd) { buffered = ui_begin(theme); board_display_set_brightness(brightness); }"
new_start = "lcd = board_display_begin();\n  if (lcd) { buffered = ui_begin(theme); board_display_set_brightness(brightness); ui_draw_startup_splash(theme); delay(5000); }"
if old_start in r:
    r = r.replace(old_start, new_start, 1)
elif new_start not in r:
    raise SystemExit("Cannot locate receiver startup display sequence safely")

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
              "case 8: ui_reset_main_menu(); digital_menu_page = false; digital_menu_selected = 0; break;")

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
  else {
    radio_model_turn_step(&model, 1);
    dirty = true;
  }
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
  // Outside the menu, encoder rotation always tunes the receiver.
  adjust_frequency(delta);
  dirty = true;
  return;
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
                             mlr_clock_network_connected(), mlr_clock_network_ntp_enabled(), rtty_enabled, cw_enabled);
      else draw(false);"""
new_draw = """      if (digital_menu_open) {
        if (digital_menu_page) {
          ui_draw_digital_menu(theme, digital_menu_selected, mlr_clock_network_enabled(),
                               mlr_clock_network_connected(), mlr_clock_network_ntp_enabled(), rtty_enabled, cw_enabled);
        } else {
          char step_value[20], bw_value[20], gain_value[20], mute_value[20];
          const radio_band_t* current_band = radio_model_band(&model);
          const si473x_mode_t current_mode = radio_model_mode(&model);
          const si473x_reception_t* current_reception = settings();
          snprintf(step_value, sizeof step_value, "%lu Hz", (unsigned long)radio_model_step(&model));
          const uint32_t bw_hz = chip.bandwidth_hz;
          if (current_mode == SI473X_FM) {
            if (!bw_hz) snprintf(bw_value, sizeof bw_value, "FM AUTO");
            else snprintf(bw_value, sizeof bw_value, "FM %luk", (unsigned long)(bw_hz / 1000));
          } else if (si473x_is_ssb(current_mode)) {
            if (bw_hz <= 500) snprintf(bw_value, sizeof bw_value, "CW 500 Hz");
            else if (bw_hz <= 1000) snprintf(bw_value, sizeof bw_value, "CW 1k");
            else if (bw_hz <= 1200) snprintf(bw_value, sizeof bw_value, "DIGI 1.2k");
            else if (bw_hz <= 2200) snprintf(bw_value, sizeof bw_value, "VOCE 2.2k");
            else if (bw_hz <= 3000) snprintf(bw_value, sizeof bw_value, "LARGO 3k");
            else snprintf(bw_value, sizeof bw_value, "LARGO 4k");
          } else {
            if (bw_hz <= 1000) snprintf(bw_value, sizeof bw_value, "DX 1k");
            else if (bw_hz <= 1800) snprintf(bw_value, sizeof bw_value, "DX 1.8k");
            else if (bw_hz <= 2000) snprintf(bw_value, sizeof bw_value, "DX 2k");
            else if (bw_hz <= 2500) snprintf(bw_value, sizeof bw_value, "DX 2.5k");
            else if (bw_hz <= 3000) snprintf(bw_value, sizeof bw_value, "VOCE 3k");
            else if (bw_hz <= 4000) snprintf(bw_value, sizeof bw_value, "LARGO 4k");
            else snprintf(bw_value, sizeof bw_value, "WIDE 6k");
          }
          if (current_reception->gain < 0) snprintf(gain_value, sizeof gain_value, "AUTO");
          else snprintf(gain_value, sizeof gain_value, "MAN %d", current_reception->gain);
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

# Expand the V5A S-meter to 30 segments using the SI4732's full raw 0..127 dBµV range.
# This is a display scale only, not a calibrated amateur S-unit measurement.
meter_old = """  constexpr int signalLeft = 6, signalRight = rightControlX - 6, signalBarsWidth = 29;
  const int bars = stable ? constrain((signal.rssi + 5) / 6, 0, 10) : 0;
  for (int i = 0; i < 10; ++i)
    g.fillRect(signalLeft + i * 3, 95, 2, 8, i < bars ? theme.status_positive : theme.border_subtle);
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
  // Distribute the remaining pixels evenly, including the gap after the bars.
  // Measuring the labels also accommodates INVALID, pending values and AM's omitted RDS label.
  const int freeSpace = signalRight - signalLeft - signalBarsWidth - textWidth;
  const int gap = freeSpace / readingCount, remainder = freeSpace % readingCount;
  int x = signalLeft + signalBarsWidth;
  for (int i = 0; i < readingCount; ++i) {
    x += gap + (i < remainder ? 1 : 0);
    g.setTextColor(readings[i].color, theme.background); g.setCursor(x, 95); g.print(readings[i].text);
    x += g.textWidth(readings[i].text);
  }"""
meter_new = """  if (!band->fm) {
    constexpr int signalLeft = 8;
    // Linear display across the complete 7-bit RSSI range; keep raw dBµV below.
    const int bars = stable ? constrain((static_cast<int>(signal.rssi) * 30 + 63) / 127, 0, 30) : 0;
    for (int i = 0; i < 30; ++i) {
      const uint16_t segment = i < bars ? (i >= 27 ? theme.active : theme.status_positive)
                                        : theme.border_subtle;
      g.fillRect(signalLeft + i * 8, 95, 6, 9, segment);
    }
    g.setTextColor(theme.text_muted, theme.background);
    g.setTextDatum(lgfx::textdatum_t::top_left); g.drawString("0", signalLeft, 105);
    g.setTextDatum(lgfx::textdatum_t::top_center); g.drawString("64", signalLeft + 119, 105);
    g.drawString("127", signalLeft + 231, 105);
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
      {!stable ? "AFC--" : signal.afc_rail ? "AFC!" : "AFC OK", stable && signal.afc_rail ? theme.status_danger : theme.text_secondary},
    };
    int textWidth = 0;
    for (int i = 0; i < 4; ++i) textWidth += g.textWidth(readings[i].text);
    const int freeSpace = 304 - textWidth;
    const int gap = freeSpace / 4, remainder = freeSpace % 4;
    int x = signalLeft;
    for (int i = 0; i < 4; ++i) {
      x += gap + (i < remainder ? 1 : 0);
      g.setTextColor(readings[i].color, theme.background); g.setCursor(x, 118); g.print(readings[i].text);
      x += g.textWidth(readings[i].text);
    }
    // Compact HF amateur-band divisions in metres; the highlighted cell follows the tuned band.
    const uint32_t tuned_hz = radio_model_frequency(&model);
    if (tuned_hz >= 1711000UL && tuned_hz <= 30000000UL) {
      static const struct { uint32_t low, high; const char* label; } ham_bands[] = {
        {1800000UL, 2000000UL, "160m"}, {3500000UL, 4000000UL, "80m"},
        {5250000UL, 5450000UL, "60m"}, {7000000UL, 7300000UL, "40m"},
        {10100000UL, 10150000UL, "30m"}, {14000000UL, 14350000UL, "20m"},
        {18068000UL, 18168000UL, "17m"}, {21000000UL, 21450000UL, "15m"},
        {24890000UL, 24990000UL, "12m"}, {28000000UL, 29700000UL, "10m"}
      };
      const int cell_width = 30;
      for (int i = 0; i < 10; ++i) {
        const bool active = tuned_hz >= ham_bands[i].low && tuned_hz <= ham_bands[i].high;
        const int x0 = 8 + i * cell_width;
        g.drawFastVLine(x0, 132, 8, active ? theme.active : theme.border_subtle);
        g.setTextColor(active ? theme.active : theme.text_muted, theme.background);
        g.setTextDatum(lgfx::textdatum_t::top_center);
        g.drawString(ham_bands[i].label, x0 + cell_width / 2, 133);
      }
      g.drawFastVLine(308, 132, 8, theme.border_subtle);
      g.setTextDatum(lgfx::textdatum_t::top_left);
    }
  } else {
    g.setFont(&fonts::Font0); g.setTextSize(1);
    g.setTextColor(theme.text_secondary, theme.background);
    g.setTextDatum(lgfx::textdatum_t::top_left);
    g.drawString("RT", 8, 96);
    g.setClipRect(28, 95, 282, 13); g.drawString(showRt ? view->message : "--", 28, 96); g.clearClipRect();
    const auto fm_frequency = radio_format_frequency(radio_model_frequency(&model));
    g.setTextDatum(lgfx::textdatum_t::top_left);
    g.drawString(fm_frequency.number, 8, 112);
    g.drawString(fm_frequency.unit, 58, 112);
    g.setTextColor(view->signal.stereo ? theme.status_positive : theme.text_secondary, theme.background);
    g.setTextDatum(lgfx::textdatum_t::top_right);
    g.drawString(view->signal.stereo ? "STEREO" : "MONO", 310, 112);
    g.setTextColor(view->rds_synchronized ? theme.status_positive : theme.text_muted, theme.background);
    g.setCursor(8, 128); g.print(view->rds_synchronized ? "RDS OK" : "RDS --");
  }"""
if meter_old not in u:
    raise SystemExit("Cannot locate original compact S-meter; refusing to change its scale")

u = u.replace(meter_old, meter_new, 1)
if "signalLeft + i * 8" not in u or "for (int i = 0; i < 30; ++i)" not in u:
    raise SystemExit("30-segment S-meter missing after enlargement")
if "segmentWidth = 25" in u or "filteredRssi" in u:
    raise SystemExit("Unexpected legacy or rescaled S-meter implementation detected")


# FM station name replaces the large frequency field, at the same font size.
# If PS is unavailable, the original frequency branch remains the fallback.
if "  if (showPs || showRt) {" not in u:
    raise SystemExit("Cannot locate upstream RDS display branch")
u = u.replace("  if (showPs || showRt) {", "  if (band->fm && (showPs || showRt)) {", 1)
old_ps_draw = """    const int rowHeight = splitRds ? textHeight / 2 : textHeight;
    g.setTextSize(float(rowHeight - (splitRds ? 2 : 4)) / g.fontHeight());
    drawText(showPs ? view->ps : view->message, textTop, rowHeight, 0);
    if (splitRds) drawText(view->message, textTop + rowHeight, rowHeight, 1);"""
new_ps_draw = """    // Keep the station PS name static and prominent; only the RT line scrolls.
    g.setTextSize(float(29) / g.fontHeight());
    g.setTextDatum(lgfx::textdatum_t::middle_center);
    if (showPs) g.drawString(view->ps, 160, textTop + 16);
    g.setFont(&fonts::Font0); g.setTextSize(1);
    g.setTextDatum(lgfx::textdatum_t::top_left);
    if (showRt) drawText(view->message, textTop + 34, 12, 1);"""
if old_ps_draw not in u:
    raise SystemExit("Cannot locate original split PS/RT renderer")
u = u.replace(old_ps_draw, new_ps_draw, 1)
freq_unit = "    g.drawString(frequency.unit, 8 + width + 4, unitBaseline);"
if freq_unit not in u:
    raise SystemExit("Cannot locate frequency unit for band label")
band_label = r'''
    g.setFont(&fonts::Font0); g.setTextSize(1);
    const uint32_t hz = radio_model_frequency(&model);
    char band_label[8] = "HF";
    if (band->fm) snprintf(band_label, sizeof band_label, "FM");
    else if (band->name && !strcmp(band->name, "AIR")) snprintf(band_label, sizeof band_label, "AIR");
    else if (band->name && !strcmp(band->name, "LW")) snprintf(band_label, sizeof band_label, "LW");
    else if (band->name && !strcmp(band->name, "MW")) snprintf(band_label, sizeof band_label, "MW");
    else if (hz >= 1800000UL && hz <= 2000000UL) snprintf(band_label, sizeof band_label, "160 m");
    else if (hz >= 3500000UL && hz <= 4000000UL) snprintf(band_label, sizeof band_label, "80 m");
    else if (hz >= 5250000UL && hz <= 5450000UL) snprintf(band_label, sizeof band_label, "60 m");
    else if (hz >= 7000000UL && hz <= 7300000UL) snprintf(band_label, sizeof band_label, "40 m");
    else if (hz >= 10100000UL && hz <= 10150000UL) snprintf(band_label, sizeof band_label, "30 m");
    else if (hz >= 14000000UL && hz <= 14350000UL) snprintf(band_label, sizeof band_label, "20 m");
    else if (hz >= 18068000UL && hz <= 18168000UL) snprintf(band_label, sizeof band_label, "17 m");
    else if (hz >= 21000000UL && hz <= 21450000UL) snprintf(band_label, sizeof band_label, "15 m");
    else if (hz >= 24890000UL && hz <= 24990000UL) snprintf(band_label, sizeof band_label, "12 m");
    else if (hz >= 28000000UL && hz <= 29700000UL) snprintf(band_label, sizeof band_label, "10 m");
    g.setTextColor(theme.accent, theme.background);
    g.setTextDatum(lgfx::textdatum_t::top_right); g.drawString(band_label, 310, 55);
'''
u = u.replace(freq_unit, freq_unit + band_label, 1)
if "if (showPs || showRt) {" in u or "signalBarsWidth = 60" in u:
    raise SystemExit("Old RDS-over-frequency or narrow meter layout remains")
if "signalLeft + i * 8" not in u or "for (int i = 0; i < 30; ++i)" not in u:
    raise SystemExit("30-segment S-meter scale missing")
if "segmentWidth = 25" in u or "filteredRssi" in u:
    raise SystemExit("Unexpected S-meter calibration change detected")


# Preserve fillRect geometry in the native renderer stub so the 30-segment
# meter regression can verify actual segment dimensions.
stub_path = upstream / "test" / "native" / "ui_stubs" / "boards" / "display.hpp"
stub_text = stub_path.read_text()
old_fill = '  void fillRect(int x, int y, int, int, uint16_t c) { record("fill", x, y, c); }'
new_fill = '  void fillRect(int x, int y, int width, int height, uint16_t c) { record("fill", x, y, c, "", width, height); }'
if old_fill not in stub_text:
    raise SystemExit("Cannot locate native fillRect recorder")
stub_path.write_text(stub_text.replace(old_fill, new_fill, 1))

# Update the renderer regression test for the new HF/FM split.
test_path = upstream / "test" / "native" / "ui_theme_test.cpp"
test_text = test_path.read_text()
helper_start = test_text.find("static const Draw* signalText")
helper_end = test_text.find("static double luminance", helper_start)
if helper_start < 0 or helper_end < 0:
    raise SystemExit("Cannot locate upstream UI signal regression helpers")
new_signal_helpers = """static const Draw* signalText(const char* text) {
  for (const auto& draw : draws)
    if (draw.surface == PANEL && draw.operation == "text" && draw.text == text) return &draw;
  return nullptr;
}
static void checkSignalRow(Surface surface, bool fm) {
  int meter_segments = 0;
  for (const auto& draw : draws) {
    if (draw.surface == surface && draw.operation == "fill" && draw.y == 95 &&
        draw.width == 6 && draw.height == 9) ++meter_segments;
  }
  assert(meter_segments == (fm ? 0 : 30));
  if (!fm) {
    bool low = false, mid = false, high = false;
    for (const auto& draw : draws) {
      if (draw.surface != surface || draw.operation != "text" || draw.y != 105) continue;
      if (draw.text == "0") low = true;
      if (draw.text == "64") mid = true;
      if (draw.text == "127") high = true;
    }
    assert(low && mid && high);
  }
}"""
test_text = test_text[:helper_start] + new_signal_helpers + "\n" + test_text[helper_end:]
rds_start = test_text.find("  // RDS reflects live synchronization,")
rds_end = test_text.find("  // Configuration, runtime emphasis and focus", rds_start)
if rds_start < 0 or rds_end < 0:
    raise SystemExit("Cannot locate original RDS UI regression block")
new_rds_test = """  // FM shows PS in the large frequency field; RT and frequency remain in compact rows below.
  for (int index = 0; index < UI_THEME_COUNT; ++index) {
    view.theme = (ui_theme_id_t)index;
    assert(radio_model_set_band(&model, 3));
    view.failed = view.pending = false;
    view.ps = "RADIO TEST";
    view.message = "TESTO RDS IN SCORRIMENTO";
    draws.clear(); ui_draw(&view);
    assert(!signalText("PS:") && !signalText("RT:"));
    checkSignalRow(PANEL, true);
    view.pending = true;
    draws.clear(); ui_draw(&view);
    assert(!signalText("PS:") && !signalText("RT:"));
    view.pending = false; view.failed = true;
    draws.clear(); ui_draw(&view);
    assert(!signalText("PS:") && !signalText("RT:"));
    view.failed = false;
  }
  assert(radio_model_set_band(&model, 1));
  view.ps = ""; view.message = "";
"""
test_text = test_text[:rds_start] + new_rds_test + test_text[rds_end:]
test_path.write_text(test_text)

# C is compiled as C11: never emit C++ auto deduction in receiver.c.
r = r.replace("const auto* current_band = radio_model_band(&model);",
              "const radio_band_t* current_band = radio_model_band(&model);")
if "const auto* current_band" in r:
    raise SystemExit("C++ auto declaration remains in receiver.c")

# Persist modifications only after every expected anchor was found.
receiver.write_text(r)
ui_cpp.write_text(u)
print("MLR V5A menu/UI refinement applied: 2-second global menu, radio settings page, digital submenu, long S-meter, physical-switch-only power-off.")
