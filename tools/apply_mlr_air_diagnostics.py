#!/usr/bin/env python3
"""Add serial diagnostics for GeekNest V5A AIR/FM/HF transitions.

Instrumentation only: no RF switching, SI4732 setup, power-latch, or tuning
behavior is changed. Markers distinguish MCU boot/reset, SI4732 engine
reconfiguration, and AIR RF-route / local-oscillator transitions.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "upstream"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one insertion point, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    board = UPSTREAM / "src/boards/v5a/board.c"
    receiver = UPSTREAM / "src/app/receiver.c"
    if not board.is_file() or not receiver.is_file():
        raise SystemExit("Pinned TinyRadio V5A sources are missing")

    # board.c is C, not the Arduino C++ translation unit: use the C stdio
    # interface explicitly and never reference the C++ Serial object here.
    board_source = board.read_text(encoding="utf-8")
    if '#include <stdio.h>' not in board_source:
        board_source = board_source.replace('#include "board.h"\n',
                                            '#include "board.h"\n#include <stdio.h>\n', 1)
    board_source = board_source.replace('Serial.printf(', 'printf(')
    board.write_text(board_source, encoding="utf-8")

    replace_once(
        board,
        "void board_radio_reset(void) {\n  if (!reference_ready) board_radio_begin();",
        "void board_radio_reset(void) {\n  printf(\"AIR-DIAG RADIO_RESET: XL9555 SI4732 reset pulse\\n\");\n  if (!reference_ready) board_radio_begin();",
        "SI4732 reset marker",
    )
    replace_once(
        board,
        "  if (next != route) {\n    const bool air = next == ROUTE_AIR, lna = next != ROUTE_DIRECT;\n    route = ROUTE_UNKNOWN;",
        "  if (next != route) {\n    const enum route previous = route;\n    const bool air = next == ROUTE_AIR, lna = next != ROUTE_DIRECT;\n    route = ROUTE_UNKNOWN;",
        "RF route transition capture",
    )
    replace_once(
        board,
        "    if (air) delay(10); // Let the SA602 supply settle before locking the LO.\n    route = next;",
        "    if (air) delay(10); // Let the SA602 supply settle before locking the LO.\n    route = next;\n    printf(\"AIR-DIAG RF_ROUTE: %d->%d rf=%luHz mixer=%d lna=%d\\n\", (int)previous, (int)next, (unsigned long)rf_hz, air, lna);\n    uint8_t out0 = 0, out1 = 0, cfg0 = 0, cfg1 = 0;\n    const bool xl_ok = xl9555_read(&expander, XL9555_OUTPUT0, &out0) && xl9555_read(&expander, XL9555_OUTPUT1, &out1) && xl9555_read(&expander, XL9555_CONFIG0, &cfg0) && xl9555_read(&expander, XL9555_CONFIG1, &cfg1);\n    printf(\"AIR-DIAG XL9555: ok=%d out0=%02x out1=%02x cfg0=%02x cfg1=%02x\\n\", xl_ok, out0, out1, cfg0, cfg1);",
        "RF route marker",
    )
    replace_once(
        board,
        "  if (!si5351_set_clk0(&clock_generator, rf_hz + AIR_IF_HZ)) return false;\n  lo_hz = rf_hz + AIR_IF_HZ;",
        "  if (!si5351_set_clk0(&clock_generator, rf_hz + AIR_IF_HZ)) { printf(\"AIR-DIAG LO_FAIL: rf=%luHz lo=%luHz\\n\", (unsigned long)rf_hz, (unsigned long)(rf_hz + AIR_IF_HZ)); return false; }\n  lo_hz = rf_hz + AIR_IF_HZ;\n  printf(\"AIR-DIAG LO_LOCK_REQUEST: rf=%luHz lo=%luHz if=%uHz injection=HIGH\\n\", (unsigned long)rf_hz, (unsigned long)lo_hz, AIR_IF_HZ);",
        "AIR LO marker",
    )
    replace_once(
        board,
        "  digitalWrite(PIN_POWER_HOLD, LOW);",
        "  printf(\"AIR-DIAG BOARD_POWER_OFF: releasing GPIO4 latch\\n\");\n  digitalWrite(PIN_POWER_HOLD, LOW);",
        "power-off marker",
    )
    replace_once(
        receiver,
        "    if (!si473x_configure(&chip, radio_model_mode(&model), volume)) fail();\n    else {",
        "    serial_printf(\"AIR-DIAG MODE_CONFIG: from=%s to=%s si4732_powered=%d\\n\", si473x_mode_name(chip.mode), si473x_mode_name(radio_model_mode(&model)), chip.powered);\n    if (!si473x_configure(&chip, radio_model_mode(&model), volume)) fail();\n    else {\n      serial_printf(\"AIR-DIAG MODE_CONFIG_DONE: mode=%s si4732_powered=%d\\n\", si473x_mode_name(chip.mode), chip.powered);",
        "SI4732 mode transition markers",
    )
    print("V5A AIR diagnostics applied: reset, power latch, RF route, LO and SI4732 mode changes.")


if __name__ == "__main__":
    main()
