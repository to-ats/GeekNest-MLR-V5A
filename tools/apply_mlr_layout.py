#!/usr/bin/env python3
"""Move V5A band-bank selectors to the lower edge of the main screen."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"
ui = upstream / "src" / "ui" / "ui.cpp"
test = upstream / "test" / "native" / "ui_theme_test.cpp"
source = ui.read_text()

# The ruler is intentionally not drawn in the lower-bank layout, but keep the
# helper compiled without triggering -Werror=unused-function.
old_decl = "void drawRuler("
new_decl = "[[maybe_unused]] void drawRuler("
if old_decl in source:
    source = source.replace(old_decl, new_decl, 1)
elif new_decl not in source:
    raise SystemExit("Cannot find drawRuler declaration")

old_rect = "g.drawRect(x, 2, 26, 17, style.border);"
new_rect = "g.drawRect(x, 145, 26, 17, style.border);"
old_text = "g.drawString(radio_bands[i].name, x + 13, 10);"
new_text = "g.drawString(radio_bands[i].name, x + 13, 153);"
if old_rect in source:
    source = source.replace(old_rect, new_rect, 1)
elif new_rect not in source:
    raise SystemExit("Cannot find band-bank selector rectangle")
if old_text in source:
    source = source.replace(old_text, new_text, 1)
elif new_text not in source:
    raise SystemExit("Cannot find band-bank selector label")
# The lower bank row occupies the former tuning-ruler strip; the large
# frequency, signal meter and upper control tiles remain unobstructed.
old_ruler = "  drawRuler(g, model, view->band_locked, theme);"
new_ruler = "  // Bank selectors occupy the lower edge; keep the central readout uncluttered."
if old_ruler in source:
    source = source.replace(old_ruler, new_ruler, 1)
elif new_ruler not in source:
    raise SystemExit("Cannot locate tuning ruler call")
if '[[maybe_unused]] void drawRuler(' not in source:
    raise SystemExit('The hidden tuning ruler helper must be marked maybe_unused')
ui.write_text(source)

t = test.read_text()
replacements = {
  'find(main, "rect", 3, 2)': 'find(main, "rect", 3, 145)',
  'find(main, "text", 16, 10)': 'find(main, "text", 16, 153)',
  'find(main, "rect", 87, 2)': 'find(main, "rect", 87, 145)',
  'find(main, "rect", 115, 2)': 'find(main, "rect", 115, 145)',
  'find(PANEL, "rect", 115, 2)': 'find(PANEL, "rect", 115, 145)',
  'find(PANEL, "text", 128, 10)': 'find(PANEL, "text", 128, 153)',
  'find(PANEL, "rect", 31, 2)': 'find(PANEL, "rect", 31, 145)',
  'find(PANEL, "text", 44, 10)': 'find(PANEL, "text", 44, 153)',
  'draw.y == 2': 'draw.y == 145',
}
for old, new in replacements.items():
    t = t.replace(old, new)
required = [
    'find(main, "rect", 3, 145)', 'find(main, "text", 16, 153)',
    'find(main, "rect", 87, 145)', 'find(PANEL, "rect", 31, 145)',
    'find(PANEL, "text", 44, 153)', 'find(PANEL, "text", 128, 153)',
]
if not all(item in t for item in required):
    raise SystemExit("Band-row regression assertions did not update")
test.write_text(t)
print("V5A layout applied: bank tiles at bottom; frequency, S-meter and receiver controls remain in the main area.")
