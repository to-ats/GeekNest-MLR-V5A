#!/usr/bin/env python3
"""Keep V5A band selectors at the top and reserve lower rows for readouts."""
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

# Keep the long-display band selectors at the top edge.
if "g.drawRect(x, 2, 26, 17, style.border);" not in source:
    raise SystemExit("Cannot find top band-bank selector rectangle")
if "g.drawString(radio_bands[i].name, x + 13, 10);" not in source:
    raise SystemExit("Cannot find top band-bank selector label")

old_ruler = "  drawRuler(g, model, view->band_locked, theme);"
new_ruler = "  // Top selector row retained; lower rows reserved for receiver readouts."
if old_ruler in source:
    source = source.replace(old_ruler, new_ruler, 1)
elif new_ruler not in source:
    raise SystemExit("Cannot locate tuning ruler call")
if "[[maybe_unused]] void drawRuler(" not in source:
    raise SystemExit("The hidden tuning ruler helper must be marked maybe_unused")
ui.write_text(source)

t = test.read_text()
# Remove only the obsolete locked-VHF ruler assertion; the top selector tests
# remain unchanged and continue to validate their actual draw coordinates.
t = t.replace('      assert(find(main, "text", 100, 10).color == theme.active); // Locked VHF.\\n', '')
test.write_text(t)
print("V5A layout applied: band selector tiles remain at top; receiver readouts use the lower rows.")
