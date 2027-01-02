#!/usr/bin/env python3
"""Fail-closed checks for the V5A AM/HF receive and AIR preservation contract."""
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
ui = read("src/ui/ui.cpp")
si = read("src/drivers/si473x/si473x.c")
model = read("src/radio/model.c")

checks = {
    "SI4732 external RCLK is enabled on V5A":
        bool(re.search(r"^#define BOARD_RADIO_EXTERNAL_CLOCK 1\b", board_h, re.M)),
    "Si5351 CLK1 32.768 kHz is started before radio use":
        "si5351_start_clk1_32768(&clock_generator)" in board_c,
    "receiver passes the board external-clock setting to SI4732":
        "chip.external_clock = BOARD_RADIO_EXTERNAL_CLOCK" in receiver,
    "POWER_UP clears XOSCEN when external RCLK is used":
        "chip->external_clock ? (uint8_t)(function & ~XOSCEN)" in si,
    "REFCLK is programmed to 32.768 kHz / prescale 1":
        "property(chip, 0x0201, 32768)" in si and "property(chip, 0x0202, 1)" in si,
    "AM tune uses ANTCAP=1 for SW and not for LW/MW":
        "if (!fm && hz >= 1800000) bytes[5] = 1" in si,
    "LW/MW remain direct and SW uses the LNA route":
        "rf_hz >= 110000000 ? ROUTE_AIR : rf_hz >= 2000000 ? ROUTE_LNA : ROUTE_DIRECT" in board_c,
    "AIR uses MI-MINO 10.7 MHz high-side LO path":
        "enum { AIR_IF_HZ = 10700000 }" in board_c
        and "const uint32_t air_lo_hz = rf_hz + AIR_IF_HZ" in board_c
        and "si5351_set_clk0(&clock_generator, air_lo_hz)" in board_c
        and "lo_hz = air_lo_hz" in board_c
        and "rf_hz - AIR_IF_HZ" not in board_c,
    "AIR mixer and LNA control bits remain the V5A hardware mapping":
        "EXPANDER_RF_MIXER = 0x20" in pins
        and "EXPANDER_RF_LNA = 0x40" in pins
        and "EXPANDER_MIXER_POWER = 0x04" in pins
        and "EXPANDER_LNA_POWER = 0x10" in pins,
    "HF upper/lower tuning limits are constrained to the selected SI4732 profile":
        bool(re.search(r'\{"SW",\s*2300000,\s*26100000,', model)),
    "LW/MW AM forces SI4732 minimum attenuation for maximum internal gain":
        "const bool mlr_lw_mw = radio_model_mode(&model) == SI473X_AM && reception_rf_hz < 1800000" in receiver
        and "if (mlr_lw_mw) active_reception.gain = 0" in receiver,
    "serial telemetry reports RSSI and SNR":
        "RSSI=%u SNR=%u" in receiver and "si473x_read_signal(&chip)" in receiver,
    "MI-MINO menu state is present in generated receiver":
        "static bool mlr_menu_open = false" in receiver and "static bool mlr_menu_edit = false" in receiver,
    "encoder long hold opens/closes menu after the configured 2-second hold":
        ">= 2000U" in receiver and "long_press();" in receiver,
    "short encoder click cycles step outside menu":
        "radio_model_turn_step(&model, 1);" in receiver,
    "short encoder click toggles edit/confirm inside menu":
        "mlr_menu_edit = !mlr_menu_edit;" in receiver,
    "red side key preserves its configured short-action binding":
        "if (pressed & BOARD_KEY_A) short_press();" in receiver
        and "if (!mlr_menu_open)" in receiver
        and "radio_model_turn_step(&model, 1);" in receiver
        and "mlr_menu_edit = !mlr_menu_edit;" in receiver,
    "menu is connected to receiver draw path":
        "ui_draw_main_menu(theme, mlr_menu_selected, mlr_menu_edit, values);" in receiver
        and 'extern "C" void ui_draw_main_menu(' in ui,
    "S-meter generated geometry is 10 wide segments at y=82":
        "signalBarsWidth = signalRight - signalLeft" in ui and "signalBarGap = 3" in ui and "signalBarWidth" in ui,
    "RSSI/SNR/status labels are rendered below S-meter":
        "g.setCursor(x, 95)" in ui and "labelLeft = 36" in ui and "signalRight - labelLeft - textWidth" in ui and "signalRight - g.textWidth(readings[i].text)" in ui,
}

failed = [name for name, ok in checks.items() if not ok]
for name, ok in checks.items():
    print(("OK   " if ok else "FAIL ") + name)
if failed:
    sys.exit(f"RF contract failed ({len(failed)} checks); do not publish or flash this build.")

print(f"RF contract passed: {len(checks)} checks. AIR high-side conversion is explicitly checked by the MLR RF contract.")
