#!/usr/bin/env python3
"""Safer weak-signal defaults for V5A AM reception and verify side-key mapping."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

# Add an explicit AM AUTO choice without renumbering existing manual filters.
# AUTO resolves to 3 kHz on SW and 6 kHz on LW/MW/AIR.
si_settings = upstream / "src" / "drivers" / "si473x" / "settings.h"
si_source = si_settings.read_text()
old_am = "static const si473x_bandwidth_t am[] = {{1000,4},{1800,5},{2000,3},{2500,6},{3000,2},{4000,1},{6000,0}};"
new_am = "static const si473x_bandwidth_t am[] = {{1000,4},{1800,5},{2000,3},{2500,6},{3000,2},{4000,1},{6000,0},{0,2}};"
if old_am in si_source:
    si_source = si_source.replace(old_am, new_am, 1)
elif new_am not in si_source:
    raise SystemExit("Cannot find expected AM bandwidth table; refusing to guess filter codes")
si_settings.write_text(si_source)

# The first reception preset is AM AUTO, AGC AUTO, soft mute OFF.
# Manual AM filters remain available in the receiver menu.
settings = upstream / "src" / "radio" / "saved_settings.c"
source = settings.read_text()
old = "static const si473x_reception_t reception[4] = {{7, -1, 0}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
new = "static const si473x_reception_t reception[4] = {{0, -1, 0}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Cannot find expected AM default reception preset; refusing to guess field order")
settings.write_text(source)

# The preceding side-key patch must already have assigned A to bank
# selection. Verify that action and preserve the original B/C volume handler.
receiver = upstream / "src" / "app" / "receiver.c"
r = receiver.read_text()

# Match the in-memory defaults used before NVS restoration.
old_rx_default = "static si473x_reception_t reception[4] = {{0, -1, 16}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
new_rx_default = "static si473x_reception_t reception[4] = {{7, -1, 0}, {4, -1, 0}, {3, -1, 0}, {3, -1, 0}};"
if old_rx_default in r:
    r = r.replace(old_rx_default, new_rx_default, 1)
elif new_rx_default not in r:
    raise SystemExit("Cannot find receiver AM default; refusing to guess reception state")

# Resolve AUTO only when applying settings to the SI4732; the UI retains AUTO.
settings_anchor = "static si473x_reception_t* settings(void) { return &reception[radio_model_mode(&model)]; }"
settings_code = """static si473x_reception_t* settings(void) { return &reception[radio_model_mode(&model)]; }
static si473x_reception_t effective_settings(void) {
  si473x_reception_t effective = *settings();
  if (radio_model_mode(&model) == SI473X_AM && effective.bandwidth == 7) {
    // SI4732 AM filters: 3 kHz is a useful SW default; 6 kHz suits LW/MW broadcast and AIR voice.
    effective.bandwidth = model.band == 2 ? 4 : 6;
  }
  return effective;
}"""
if settings_anchor in r:
    r = r.replace(settings_anchor, settings_code, 1)
elif "static si473x_reception_t effective_settings(void)" not in r:
    raise SystemExit("Cannot find settings() insertion point")

# Upgrade old persisted AM bandwidth index 0 (the former 1 kHz default) to AUTO once.
old_load = """  if (storage_ready && hal_settings_load(&storage, SETTINGS_KEY, bytes, sizeof bytes) && radio_settings_decode(bytes, &saved)) {
    radio_model_restore(&model, &saved.tuning); volume = saved.volume; brightness = saved.brightness; muted = saved.muted;
    theme = saved.theme;
    memcpy(reception, saved.reception, sizeof reception);
    settings_stored = true;
  }"""
new_load = """  if (storage_ready && hal_settings_load(&storage, SETTINGS_KEY, bytes, sizeof bytes) && radio_settings_decode(bytes, &saved)) {
    const bool migrate_am_bandwidth = saved.reception[SI473X_AM].bandwidth == 0;
    if (migrate_am_bandwidth) saved.reception[SI473X_AM].bandwidth = 7;
    radio_model_restore(&model, &saved.tuning); volume = saved.volume; brightness = saved.brightness; muted = saved.muted;
    theme = saved.theme;
    memcpy(reception, saved.reception, sizeof reception);
    settings_stored = true;
    if (migrate_am_bandwidth) { save_pending = true; last_settings_change = millis() - 2000; }
  }"""
if old_load in r:
    r = r.replace(old_load,new_load,1)
elif "migrate_am_bandwidth" not in r:
    raise SystemExit("Cannot find NVS load block for safe AM bandwidth migration")

old_apply = "if (!si473x_set_reception(&chip, settings())) fail(); else reception_dirty = false;"
new_apply = "const si473x_reception_t effective = effective_settings();\n      if (!si473x_set_reception(&chip, &effective)) fail(); else reception_dirty = false;"
if old_apply in r:
    r = r.replace(old_apply,new_apply,1)
elif "effective_settings();" not in r:
    raise SystemExit("Cannot find SI4732 reception-apply call")

expected = "  const uint8_t volume_keys = (pressed | repeats) & (BOARD_KEY_B | BOARD_KEY_C);"

if expected not in r:
    raise SystemExit("V5A B/C volume key binding changed; refusing to alter side-key behavior")
if "radio_model_turn_band(&model, 1);" not in r or "BOARD_KEY_A" not in r:
    raise SystemExit("Red side-key A is not configured for frequency-bank selection")
print("V5A: AM AUTO filter (3 kHz SW / 6 kHz LW-MW-AIR), AGC AUTO, soft mute OFF; old 1 kHz default migrated; side keys verified.")
