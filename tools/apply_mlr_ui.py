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

# Keep the original SI4732 HF profile as restored by the final RF-profile patch.
# Do not narrow the AM/SSB filter tables in this UI pass.
model_c = upstream / "src" / "radio" / "model.c"
m = model_c.read_text()
if "static const uint32_t sw_ssb_steps[]" not in m:
    raise SystemExit("HF step table missing; refusing to alter the model")
model_c.write_text(m)

# The menu is global and opens after a deliberate 2-second encoder hold.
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

# A hold is consumed once, on threshold crossing; release must not also click.
start = r.find("static void button_input(uint32_t now) {")
end = r.find("\nvoid receiver_begin(void)", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate button_input()")
r = r[:start] + """static void button_input(uint32_t now) {
  board_button_update(now);
  const bool pressed = board_button_pressed();
  if (pressed && !previous_pressed) {
    pressed_at = now; held = false;
    if (chip.seeking || pending_seek) { stop_seek(true); held = true; }
  }
  if (pressed && !held && now - pressed_at >= LONG_PRESS_MS) {
    held = true;
    long_press();
  }
  if (!pressed && previous_pressed && !held) short_press();
  previous_pressed = pressed;
}
""" + r[end:]

if "static bool digital_menu_page = false;" not in r:
    r = r.replace("static bool digital_menu_open = false;\nstatic uint8_t digital_menu_selected = 0;",
                  "static bool digital_menu_open = false, digital_menu_page = false;\nstatic uint8_t digital_menu_selected = 0;")
if "digital_menu_page" not in r:
    raise SystemExit("Could not add menu page state")

menu_decl = """void ui_draw_main_menu(ui_theme_id_t theme, uint8_t selected, const char* const values[9]);
void ui_reset_main_menu(void);
"""
if "ui_draw_main_menu" not in h:
    h = h.replace("void ui_capture(void);", "void ui_capture(void);\n" + menu_decl)

# The original main-menu renderer and digital submenu remain separate pages.
if 'extern "C" void ui_draw_main_menu' not in u:
    raise SystemExit("Main menu renderer not installed by the existing UI patch")
if "ui_reset_digital_menu" not in h:
    h = h.replace("void ui_reset_main_menu(void);", "void ui_reset_main_menu(void);\nvoid ui_reset_digital_menu(void);")

# Keep the startup splash already defined by the previous UI pass.
if 'extern "C" void ui_draw_startup_splash' not in u:
    raise SystemExit("MI-MINO startup splash missing")

# A menu click activates exactly the focused row. Outside menus, it advances focus.
start = r.find("static void short_press(void) {")
end = r.find("\nstatic void turn(int delta) {", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate short_press()/turn()")
short_new = """static void short_press(void) {
  if (digital_menu_open) {
    if (digital_menu_page) digital_menu_activate();
    else mlr_menu_activate();
    return;
  }
  if (failed) retry();
  else if (seek_mode || chip.seeking || pending_seek) stop_seek(true);
  else {
    field = (ui_field_t)((field + 1) % UI_FIELD_COUNT);
    dirty = true;
  }
}
"""
r = r[:start] + short_new + r[end:]

# Preserve the complete encoder detent count while scrolling; do not collapse
# multi-detent movement to a single step or let the radio tune behind the menu.
start = r.find("static void turn(int delta) {")
body = r.find("\n  const si473x_mode_t mode =", start)
if start < 0 or body < 0:
    raise SystemExit("Cannot locate turn() body")
menu_turn = """static void turn(int delta) {
  if (digital_menu_open) {
    const int count = 9;
    int next = ((int)digital_menu_selected + delta) % count;
    if (next < 0) next += count;
    digital_menu_selected = (uint8_t)next;
    dirty = true;
    return;
  }"""
if "const int count = 9;" in r[start:body]:
    pass
else:
    r = r[:start] + menu_turn + r[body:]

# Menu page state is reset whenever the menu closes or opens again.
r = r.replace("digital_menu_open = false; digital_menu_page = false; digital_menu_selected = 0;",
              "digital_menu_open = false; digital_menu_page = false; digital_menu_selected = 0;")
r = r.replace("digital_menu_open = true; digital_menu_page = false; digital_menu_selected = 0;",
              "digital_menu_open = true; digital_menu_page = false; digital_menu_selected = 0;")

receiver.write_text(r)
ui_h.write_text(h)
print("Encoder/menu patch applied: 2-second hold, one action per press, full detent handling, and no background tuning while navigating menus.")
