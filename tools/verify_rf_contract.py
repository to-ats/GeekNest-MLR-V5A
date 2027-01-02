#!/usr/bin/env python3
"""Fail-closed checks that MI-MINO UI changes preserve the pinned V5A RF baseline."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"


def read(path: str) -> str:
    p = UP / path
    if not p.is_file():
        sys.exit(f"RF contract: missing upstream source {path}")
    return p.read_text(encoding="utf-8")


board_h = read("src/boards/v5a/board.h")
board_c = read("src/boards/v5a/board.c")
pins = read("src/boards/v5a/pins.h")
receiver = read("src/app/receiver.c")
si = read("src/drivers/si473x/si473x.c")
model = read("src/radio/model.c")

# These checks deliberately describe the pinned upstream V5A behavior.
# MI-MINO is allowed to add only the startup logo and controls/menu.
checks = {
    "V5A external SI4732 reference clock remains enabled":
        bool(re.search(r"^#define BOARD_RADIO_EXTERNAL_CLOCK 1\\b", board_h, re.M)),
    "Si5351 32.768 kHz reference clock remains initialized":
        "si5351_start_clk1_32768(&clock_generator)" in board_c,
    "receiver keeps the board external-clock setting":
        "chip.external_clock = BOARD_RADIO_EXTERNAL_CLOCK" in receiver,
    "SI4732 POWER_UP uses external RCLK without XOSCEN":
        "chip->external_clock ? (uint8_t)(function & ~XOSCEN)" in si,
    "SI4732 REFCLK remains 32.768 kHz with prescale 1":
        "property(chip, 0x0201, 32768)" in si and "property(chip, 0x0202, 1)" in si,
    "AM ANTCAP behavior remains unchanged":
        "if (!fm && hz >= 1800000) bytes[5] = 1" in si,
    "LW/MW direct and SW LNA front-end routing remains unchanged":
        "rf_hz >= 110000000 ? ROUTE_AIR : rf_hz >= 2000000 ? ROUTE_LNA : ROUTE_DIRECT" in board_c,
    "AIR keeps the original V5A low-side 10.7 MHz conversion":
        "enum { AIR_IF_HZ = 10700000 }" in board_c
        and "rf_hz - AIR_IF_HZ" in board_c
        and "si5351_set_clk0(&clock_generator, rf_hz - AIR_IF_HZ)" in board_c
        and "rf_hz + AIR_IF_HZ" not in board_c,
    "AIR mixer and LNA expander bits remain the V5A hardware mapping":
        "EXPANDER_RF_MIXER = 0x20" in pins
        and "EXPANDER_RF_LNA = 0x40" in pins
        and "EXPANDER_MIXER_POWER = 0x04" in pins
        and "EXPANDER_LNA_POWER = 0x10" in pins,
    "HF/LW/MW tuning limits remain the original V5A band definitions":
        bool(re.search(r'\\{"LW",\\s*153000,\\s*279000,', model))
        and bool(re.search(r'\\{"MW",\\s*520000,\\s*1710000,', model))
        and bool(re.search(r'\\{"SW",\\s*1711000,\\s*30000000,', model)),
    "no MI-MINO LW/MW gain override is injected":
        "const bool mlr_lw_mw" not in receiver and "active_reception.gain = 0" not in receiver,
    "RSSI/SNR telemetry remains available":
        "RSSI=%u SNR=%u" in receiver and "si473x_read_signal(&chip)" in receiver,
}

failed = [name for name, ok in checks.items() if not ok]
for name, ok in checks.items():
    print(("OK   " if ok else "FAIL ") + name)
if failed:
    sys.exit(f"V5A RF preservation contract failed ({len(failed)} checks); do not publish or flash.")
print(f"V5A RF preservation contract passed: {len(checks)} checks.")
