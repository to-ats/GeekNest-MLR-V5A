#!/usr/bin/env python3
"""Preserve the original frequency tuning ruler and top band selectors."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ui = root / "upstream" / "src" / "ui" / "ui.cpp"
source = ui.read_text()

# Keep the original frequency ruler visible. The previous overlay accidentally
# removed this call, leaving the tuning scale and its frequency divisions hidden.
if "void drawRuler(" not in source:
    raise SystemExit("Frequency ruler implementation is missing")
if "drawRuler(g, model, view->band_locked, theme);" not in source:
    raise SystemExit("Frequency ruler call is missing; refusing to create a guessed replacement")

# The original long-display selectors remain at the top edge.
if "g.drawRect(x, 2, 26, 17, style.border);" not in source:
    raise SystemExit("Cannot find top band-bank selector rectangle")
if "g.drawString(radio_bands[i].name, x + 13, 10);" not in source:
    raise SystemExit("Cannot find top band-bank selector label")

print("V5A layout applied: original frequency tuning ruler and top band selectors preserved.")
