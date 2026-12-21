#!/usr/bin/env python3
"""Audit build: reassert the V5A RF switch state and log the chip mode.

Diagnostic-only additions on top of the existing patch chain:

1. board_frontend_set() rewrites the two XL9555 RF registers on every call in
   which the route class did not change. The original code wrote them only when
   the class changed, so a lost expander output (reset, supply glitch, dropped
   I2C write) stayed wrong for the whole session. When the class does change the
   original block already writes them, and it is left untouched.
2. A failed diagnostics readback no longer aborts the tune; it is logged. An
   aborted tune would hide the RF behaviour this build exists to measure.
3. SI4732-DIAG also reports the demodulation mode currently declared to the
   chip, so an AM/SW mismatch between firmware and hardware becomes visible.

RF thresholds and the AIR high-side LO stay as they are: they come from
mlr/v5a_rf_route.h and from the existing patches.

Must run after tools/apply_mlr_air_frontend.py, which owns the AIR LO anchor.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"


def once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    board = UP / "src/boards/v5a/board.c"
    receiver = UP / "src/app/receiver.c"
    if not board.is_file() or not receiver.is_file():
        raise SystemExit("Pinned TinyRadio V5A sources are missing")

    once(
        board,
        "bool board_frontend_set(uint32_t rf_hz) {\n"
        "  const enum route next = route_for(rf_hz);\n"
        "  if (next != route) {\n",
        "bool board_frontend_set(uint32_t rf_hz) {\n"
        "  const enum route next = route_for(rf_hz);\n"
        "  const bool route_changed = next != route;\n"
        "  if (route_changed) {\n",
        "V5A RF route-changed flag",
    )

    once(
        board,
        "  }\n"
        "  if (next != ROUTE_AIR || lo_hz == rf_hz + AIR_IF_HZ) return true;\n",
        "  }\n"
        "  // Audit build: reassert the switch state even when the route class is\n"
        "  // unchanged, so a lost XL9555 output is repaired at the next tune.\n"
        "  if (!route_changed) {\n"
        "    const bool air = next == ROUTE_AIR, lna = next != ROUTE_DIRECT;\n"
        "    if (!xl9555_set_outputs(&expander, 0, EXPANDER_RF_MIXER | EXPANDER_RF_LNA,\n"
        "                            (air ? EXPANDER_RF_MIXER : 0) | (lna ? EXPANDER_RF_LNA : 0)) ||\n"
        "        !xl9555_set_outputs(&expander, 1, EXPANDER_MIXER_POWER | EXPANDER_LNA_POWER,\n"
        "                            (air ? EXPANDER_MIXER_POWER : 0) | (lna ? EXPANDER_LNA_POWER : 0))) return false;\n"
        "  }\n"
        "  if (next != ROUTE_AIR || lo_hz == rf_hz + AIR_IF_HZ) return true;\n",
        "V5A RF switch reassert block",
    )

    once(
        board,
        "    if (!readback) return false;\n",
        "    if (!readback) printf(\"RF-DIAG readback-miss rf=%lu\\n\", (unsigned long)rf_hz);\n",
        "V5A RF readback soft failure",
    )

    once(
        receiver,
        "agc=%d gain=%u bw=%lu error=%s",
        "agc=%d gain=%u bw=%lu mode=%u error=%s",
        "SI4732-DIAG mode field",
    )

    once(
        receiver,
        "                (unsigned long)chip.bandwidth_hz, si473x_error_text(&chip));",
        "                (unsigned long)chip.bandwidth_hz, (unsigned)chip.mode,\n"
        "                si473x_error_text(&chip));",
        "SI4732-DIAG mode argument",
    )

    print("V5A RF audit build: switch state reasserted per frontend update, chip mode logged.")


if __name__ == "__main__":
    main()
