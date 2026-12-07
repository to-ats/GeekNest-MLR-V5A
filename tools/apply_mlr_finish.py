#!/usr/bin/env python3
"""Final V5A usability pass: visible tuning-step feedback, stable digital menu and installer guidance."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    if source.count(old) != 1:
        if new in source:
            return
        raise SystemExit(f"{label}: expected one anchor, found {source.count(old)}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


# A short encoder click still advances the step immediately, but now leaves
# the step field highlighted so the operator can see which control was changed.
receiver = UP / "src/app/receiver.c"
replace_once(
    receiver,
    "    radio_model_turn_step(&model, 1);\n    dirty = true;",
    "    radio_model_turn_step(&model, 1);\n    field = UI_FIELD_STEP;\n    dirty = true;",
    "encoder step highlight",
)

# The frequency display changes accent when the active control is the tuning
# step, not only when the frequency itself has focus.
ui = UP / "src/ui/ui.cpp"
header = UP / "src/ui/ui.h"
header_source = header.read_text(encoding="utf-8")
header_anchor = "void ui_reset_main_menu(void);"
if header_anchor not in header_source:
    raise SystemExit("Main menu reset declaration missing from ui.h")
if "void ui_reset_digital_menu(void);" not in header_source:
    header_source = header_source.replace(header_anchor, header_anchor + chr(10) + "void ui_reset_digital_menu(void);", 1)
    header.write_text(header_source, encoding="utf-8")
replace_once(
    ui,
    "view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.accent",
    "(view->field == UI_FIELD_FREQUENCY || view->field == UI_FIELD_STEP) ? theme.control_focus : theme.accent",
    "step highlight color",
)

# Highlight the exact decimal digit selected by the tuning step in the main frequency.
# The step's decade determines the digit position: 1 kHz -> kHz units, 10 kHz -> tens of kHz, etc.
replace_once(
    ui,
    "view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.text_primary",
    "view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.text_primary",
    "preserve frequency base color",
)
source = ui.read_text(encoding="utf-8")
if '#include <string.h>' not in source:
    source = source.replace('#include <stdlib.h>\\n', '#include <stdlib.h>\\n#include <string.h>\\n', 1)
ui.write_text(source, encoding="utf-8")
replace_once(
    ui,
    "    g.drawString(frequency.number, 8, baseline);",
    r'''    // Highlight the single digit whose decimal place is controlled by the active step.
    const uint32_t step_hz = radio_model_step(&model);
    int step_decade = 0;
    for (uint32_t value = step_hz; value >= 10; value /= 10) ++step_decade;
    const int number_length = (int)strlen(frequency.number);
    int digit_count = 0;
    for (int i = 0; i < number_length; ++i)
      if (frequency.number[i] >= '0' && frequency.number[i] <= '9') ++digit_count;
    const int highlighted_digit = digit_count - 1 - step_decade;
    int seen_digits = 0, highlight_at = -1;
    for (int i = 0; i < number_length; ++i) {
      if (frequency.number[i] < '0' || frequency.number[i] > '9') continue;
      if (seen_digits == highlighted_digit) { highlight_at = i; break; }
      ++seen_digits;
    }
    if (highlight_at >= 0) {
      char prefix[24], selected_digit[2] = {frequency.number[highlight_at], 0}, suffix[24];
      const int prefix_length = highlight_at;
      const int suffix_length = number_length - highlight_at - 1;
      if (prefix_length >= (int)sizeof prefix || suffix_length >= (int)sizeof suffix) {
        g.drawString(frequency.number, 8, baseline);
      } else {
        memcpy(prefix, frequency.number, prefix_length); prefix[prefix_length] = 0;
        memcpy(suffix, frequency.number + highlight_at + 1, suffix_length); suffix[suffix_length] = 0;
        int draw_x = 8;
        g.setTextColor(theme.text_primary, theme.background);
        if (prefix_length) { g.drawString(prefix, draw_x, baseline); draw_x += g.textWidth(prefix); }
        g.setTextColor(theme.active, theme.background);
        g.drawString(selected_digit, draw_x, baseline); draw_x += g.textWidth(selected_digit);
        g.setTextColor(theme.text_primary, theme.background);
        if (suffix_length) g.drawString(suffix, draw_x, baseline);
      }
    } else {
      g.drawString(frequency.number, 8, baseline);
    }''',
    "frequency tuning-step digit color",
)

# Render the digital menu into the existing sprite before presenting it.
# Add compact letter-glyph icons to each row; keep unavailable modes visibly
# marked as such and do not imply that they decode yet.
source = ui.read_text(encoding="utf-8")
start = source.find('extern "C" void ui_draw_digital_menu(')
if start < 0:
    raise SystemExit("Digital menu renderer not found")
brace = source.find("{", start)
depth = 0
end = -1
for pos in range(brace, len(source)):
    if source[pos] == "{":
        depth += 1
    elif source[pos] == "}":
        depth -= 1
        if depth == 0:
            end = pos + 1
            break
if end < 0:
    raise SystemExit("Digital menu renderer braces are unbalanced")
renderer = r'''
static void mlr_draw_menu_icon(lgfx::LGFXBase& g, uint8_t icon, int x, int y, uint16_t color) {
  switch (icon) {
    case 0:
      g.drawLine(x-7,y-2,x,y+5,color); g.drawLine(x,y+5,x+7,y-2,color);
      g.drawLine(x-4,y+1,x,y+5,color); g.drawLine(x,y+5,x+4,y+1,color);
      g.fillCircle(x,y+6,1,color); break;
    case 1:
      g.drawCircle(x,y,6,color); g.drawLine(x,y,x,y-4,color); g.drawLine(x,y,x+4,y+2,color); break;
    case 2:
      g.drawCircle(x,y,4,color); g.drawCircle(x,y,1,color);
      g.drawLine(x,y-7,x,y-5,color); g.drawLine(x,y+5,x,y+7,color);
      g.drawLine(x-7,y,x-5,y,color); g.drawLine(x+5,y,x+7,y,color);
      g.drawLine(x-5,y-5,x-4,y-4,color); g.drawLine(x+4,y+4,x+5,y+5,color);
      g.drawLine(x+4,y-4,x+5,y-5,color); g.drawLine(x-5,y+5,x-4,y+4,color); break;
    case 3:
      g.drawFastHLine(x-7,y-4,14,color); g.drawFastHLine(x-7,y+4,14,color);
      g.fillRect(x-5,y-2,3,3,color); g.fillRect(x+2,y-2,3,3,color); break;
    case 4:
      g.fillCircle(x-5,y,2,color); g.fillRect(x-1,y-2,7,4,color); g.fillCircle(x+8,y,2,color); break;
    case 5:
      g.drawLine(x-8,y,x-5,y-4,color); g.drawLine(x-5,y-4,x-2,y+4,color);
      g.drawLine(x-2,y+4,x+1,y-4,color); g.drawLine(x+1,y-4,x+4,y+4,color);
      g.drawLine(x+4,y+4,x+8,y,color); break;
    case 6:
      g.fillRect(x-7,y+1,3,5,color); g.fillRect(x-2,y-3,3,9,color);
      g.fillRect(x+3,y-6,3,12,color); break;
    case 7:
      g.drawFastHLine(x-7,y+5,14,color); g.drawLine(x,y-7,x-4,y+5,color);
      g.drawLine(x,y-7,x+4,y+5,color); g.drawLine(x-5,y-3,x+5,y-3,color); break;
    default:
      g.drawFastHLine(x-7,y,12,color); g.drawLine(x+1,y-5,x+6,y,color);
      g.drawLine(x+6,y,x+1,y+5,color); break;
  }
}
static bool mlr_digital_menu_cache_valid = false;
static ui_theme_id_t mlr_digital_previous_theme = UI_THEME_COUNT;
static int mlr_digital_previous_selected = -1;
static char mlr_digital_previous_values[9][48]{};
extern "C" void ui_reset_digital_menu(void) {
  mlr_digital_menu_cache_valid = false;
  mlr_digital_previous_selected = -1;
}
extern "C" void ui_draw_digital_menu(ui_theme_id_t theme_id, uint8_t selected,
                                      bool wifi_enabled, bool wifi_connected,
                                      bool ntp_enabled, bool rtty_enabled, bool cw_enabled) {
  const auto& theme = *ui_theme_get(theme_id);
  lgfx::LGFXBase& g = buffered ? static_cast<lgfx::LGFXBase&>(frame)
                              : static_cast<lgfx::LGFXBase&>(board_display_device());
  const char* labels[] = {
    "Wi-Fi", "Sincronizzazione NTP", "Configura rete / ora",
    "RTTY 45.45 baud", "CW", "PSK31", "FT8 / FT4", "NAVTEX", "Esci"
  };
  char values[9][48];
  snprintf(values[0], sizeof values[0], "%s  %s", wifi_enabled ? "ON" : "OFF",
           wifi_connected ? "CONNESSO" : wifi_enabled ? "IN ATTESA" : "SPENTO");
  snprintf(values[1], sizeof values[1], "%s", ntp_enabled ? "AUTO" : "OFF");
  snprintf(values[2], sizeof values[2], "SERIALE");
  snprintf(values[3], sizeof values[3], "%s", rtty_enabled ? "ON" : "OFF");
  snprintf(values[4], sizeof values[4], "%s", cw_enabled ? "ON" : "OFF");
  snprintf(values[5], sizeof values[5], "IN SVILUPPO");
  snprintf(values[6], sizeof values[6], "IN SVILUPPO");
  snprintf(values[7], sizeof values[7], "IN SVILUPPO");
  values[8][0] = 0;

  const bool full = !mlr_digital_menu_cache_valid || mlr_digital_previous_theme != theme_id;
  if (full) {
    g.fillScreen(theme.background);
    g.setFont(&fonts::Font0); g.setTextSize(1);
    g.setTextDatum(lgfx::textdatum_t::top_left);
    g.setTextColor(theme.accent, theme.background);
    g.drawString("STRUMENTI DIGITALI", 14, 9);
    g.drawFastHLine(12, 27, 296, theme.border_subtle);
    g.drawFastHLine(12, 207, 296, theme.border_subtle);
    g.setTextColor(theme.text_secondary, theme.background);
    g.drawString("Ruota: seleziona   Premi: conferma   Tieni: esci", 14, 218);
  }
  for (uint8_t i = 0; i < 9; ++i) {
    const bool focused = i == selected;
    const bool selection_changed = mlr_digital_previous_selected != selected;
    const bool changed = full || strcmp(mlr_digital_previous_values[i], values[i]) != 0 ||
                         (selection_changed && (mlr_digital_previous_selected == i || selected == i));
    if (!changed) continue;
    const int y = 33 + i * 19;
    const uint16_t bg = focused ? theme.border_subtle : theme.background;
    const uint16_t fg = focused ? theme.control_focus : theme.text_primary;
    g.fillRect(10, y - 2, 300, 18, bg);
    g.drawRect(13, y, 25, 13, focused ? theme.active : theme.border_subtle);
    mlr_draw_menu_icon(g, i, 25, y + 6, focused ? theme.active : theme.accent);
    g.setTextDatum(lgfx::textdatum_t::middle_left);
    g.setTextColor(fg, bg);
    g.drawString(labels[i], 45, y + 6);
    g.setTextDatum(lgfx::textdatum_t::top_right);
    g.setTextColor((i >= 5 && i <= 7) ? theme.text_muted : fg, bg);
    g.drawString(values[i], 303, y + 2);
    snprintf(mlr_digital_previous_values[i], sizeof mlr_digital_previous_values[i], "%s", values[i]);
  }
  mlr_digital_previous_selected = selected;
  mlr_digital_previous_theme = theme_id;
  mlr_digital_menu_cache_valid = true;
  if (buffered) frame.pushSprite(0, 0);
}
'''
source = source[:start] + renderer + source[end:]
ui.write_text(source, encoding="utf-8")

# Make the encoder reminder explicit at the exact connection/programming stage.
installer = ROOT / "tools/windows-installer/installer_gui.py"
replace_once(
    installer,
    '"Vuoi procedere? Premi NO per fermarti senza modificare la radio."',
    '"PROMEMORIA ENCODER: durante il collegamento iniziale tienilo premuto; rilascialo appena il programma rileva l’ESP32 e avvia la scrittura. Durante la verifica finale lascialo rilasciato.\\n\\n"\n            "Vuoi procedere? Premi NO per fermarti senza modificare la radio."',
    "installer encoder confirmation",
)
replace_once(
    installer,
    'self.emit("status", "Riconfermo modello e memoria flash prima di qualsiasi scrittura…")',
    'self.emit("status", "Collegamento iniziale: tieni premuto l’encoder durante l’ingresso in programmazione; rilascialo appena esptool rileva l’ESP32. Poi non toccare i comandi.")',
    "installer encoder live reminder",
)
replace_once(
    installer,
    'self.emit("status", "Scrittura del solo firmware applicativo a 0x10000. Non scollegare la radio…")',
    'self.emit("status", "Encoder rilasciato. Scrittura del solo firmware applicativo a 0x10000: non premere tasti e non scollegare la radio…")',
    "installer release reminder",
)

readme = ROOT / "tools/windows-installer/LEGGIMI.txt"
readme_text = readme.read_text(encoding="utf-8")
needle = "8. Se scegli di installare, conferma nella finestra. Non scollegare il cavo durante la scrittura."
replacement = needle + "\n9. Durante il collegamento iniziale alla modalità di programmazione, tieni premuto l'encoder; rilascialo appena il programma rileva l'ESP32 e avvia la scrittura. Durante scrittura e verifica non premere l'encoder e non scollegare il cavo."
if needle in readme_text:
    readme_text = readme_text.replace(needle, replacement, 1)
elif replacement not in readme_text:
    raise SystemExit("Installer readme anchor not found")
readme.write_text(readme_text, encoding="utf-8")

print("V5A usability pass applied: visible step focus, buffered digital menu with icon labels, and staged encoder instructions.")
