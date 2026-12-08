#!/usr/bin/env python3
"""Expose an on-demand V5A RF/front-end snapshot in the serial report.

Diagnostic only: this patch does not change antenna routing, LNA/mixer power,
SI4732 settings, AGC, gain, soft mute, frequency conversion or audio.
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
    board_h = UPSTREAM / "src/boards/v5a/board.h"
    board_c = UPSTREAM / "src/boards/v5a/board.c"
    receiver = UPSTREAM / "src/app/receiver.c"
    for path in (board_h, board_c, receiver):
        if not path.is_file():
            raise SystemExit(f"Pinned V5A source missing: {path}")

    replace_once(
        board_h,
        "uint32_t board_frontend_receiver_hz(uint32_t rf_hz);",
        """uint32_t board_frontend_receiver_hz(uint32_t rf_hz);
const char* board_frontend_route_name(void);
uint32_t board_frontend_lo_hz(void);
bool board_frontend_read_expander(uint8_t* output0, uint8_t* output1,
                                  uint8_t* config0, uint8_t* config1);""",
        "V5A front-end diagnostic declarations",
    )

    replace_once(
        board_c,
        "uint32_t board_frontend_receiver_hz(uint32_t rf_hz) { return route_for(rf_hz) == ROUTE_AIR ? AIR_IF_HZ : rf_hz; }",
        """uint32_t board_frontend_receiver_hz(uint32_t rf_hz) { return route_for(rf_hz) == ROUTE_AIR ? AIR_IF_HZ : rf_hz; }
const char* board_frontend_route_name(void) {
  switch (route) {
    case ROUTE_DIRECT: return "DIRECT";
    case ROUTE_LNA: return "LNA";
    case ROUTE_AIR: return "AIR";
    default: return "UNKNOWN";
  }
}
uint32_t board_frontend_lo_hz(void) { return lo_hz; }
bool board_frontend_read_expander(uint8_t* output0, uint8_t* output1,
                                  uint8_t* config0, uint8_t* config1) {
  if (!output0 || !output1 || !config0 || !config1) return false;
  return xl9555_read(&expander, XL9555_OUTPUT0, output0) &&
         xl9555_read(&expander, XL9555_OUTPUT1, output1) &&
         xl9555_read(&expander, XL9555_CONFIG0, config0) &&
         xl9555_read(&expander, XL9555_CONFIG1, config1);
}""",
        "V5A front-end diagnostic accessors",
    )

    replace_once(
        receiver,
        "  const device_time_t time = device_clock_read(&device_clock, hal_monotonic_ms());\n  serial_printf(",
        """  const device_time_t time = device_clock_read(&device_clock, hal_monotonic_ms());
  // One on-demand hardware snapshot accompanies the existing RADIO RSSI/SNR/AGC report.
  uint8_t rf_out0 = 0, rf_out1 = 0, rf_cfg0 = 0, rf_cfg1 = 0;
  const bool rf_io_ok = board_frontend_read_expander(&rf_out0, &rf_out1, &rf_cfg0, &rf_cfg1);
  const uint32_t rf_hz = radio_model_frequency(&model);
  serial_printf("RF_FRONTEND rf=%luHz receiver=%luHz route=%s lo=%luHz XL9555_ok=%d out0=%02x out1=%02x cfg0=%02x cfg1=%02x\\n",
    (unsigned long)rf_hz, (unsigned long)board_frontend_receiver_hz(rf_hz),
    board_frontend_route_name(), (unsigned long)board_frontend_lo_hz(),
    rf_io_ok, rf_out0, rf_out1, rf_cfg0, rf_cfg1);
  serial_printf(""",
        "on-demand RF snapshot in report()",
    )

    print("V5A RF snapshot added to the existing serial report; RF behavior unchanged.")


if __name__ == "__main__":
    main()
