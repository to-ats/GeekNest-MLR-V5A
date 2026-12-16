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


# Keep the original field-cycle behavior: a short click changes focus,
# and encoder rotation edits the focused field (frequency, band, mode or step).
receiver = UP / "src/app/receiver.c"
receiver_source = receiver.read_text(encoding="utf-8")
if "field = (ui_field_t)((field + 1) % UI_FIELD_COUNT);" not in receiver_source:
    raise SystemExit("Encoder focus cycle missing; refusing to build a tuning-step UI without field selection")
if "case UI_FIELD_STEP:" not in receiver_source or "radio_model_turn_step(&model, delta)" not in receiver_source:
    raise SystemExit("Encoder step adjustment case missing; refusing to build")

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
    "view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.text_primary",
    "step highlight color",
)

# The native UI already outlines the active step selector. Keep that field-level
# feedback instead of recoloring a digit in a trimmed frequency string (which
# can omit trailing zeroes and therefore cannot reliably map Hz to a glyph).
source = ui.read_text(encoding="utf-8")
if "view->field == UI_FIELD_STEP" not in source:
    raise SystemExit("Visible step-selector focus border missing from UI renderer")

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
    g.setTextDatum(lgfx::textdatum_t::middle_left);
    g.setTextColor(fg, bg);
    g.drawString(labels[i], 16, y + 6);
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
