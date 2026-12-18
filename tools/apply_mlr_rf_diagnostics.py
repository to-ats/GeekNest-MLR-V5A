#!/usr/bin/env python3
"""Instrument the V5A RF switch and SI4732 tuning path without changing RF behavior."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"


def once(path, old, new, label):
    s = path.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one anchor, found {n}")
    path.write_text(s.replace(old, new, 1), encoding="utf-8")


def main():
    board_h = UP / "src/boards/v5a/board.h"
    board_c = UP / "src/boards/v5a/board.c"
    receiver = UP / "src/app/receiver.c"

    once(board_h,
         "uint32_t board_frontend_receiver_hz(uint32_t rf_hz);",
         """uint32_t board_frontend_receiver_hz(uint32_t rf_hz);
typedef struct {
  uint8_t input0, input1, output0, output1, config0, config1;
  bool registers_valid;
  uint8_t route;
  uint32_t lo_hz;
} board_rf_diagnostics_t;
bool board_rf_diagnostics(board_rf_diagnostics_t* diagnostics);""",
         "RF diagnostics API declaration")

    once(board_c,
         "uint32_t board_frontend_receiver_hz(uint32_t rf_hz) { return route_for(rf_hz) == ROUTE_AIR ? AIR_IF_HZ : rf_hz; }",
         """uint32_t board_frontend_receiver_hz(uint32_t rf_hz) { return route_for(rf_hz) == ROUTE_AIR ? AIR_IF_HZ : rf_hz; }
bool board_rf_diagnostics(board_rf_diagnostics_t* d) {
  if (!d) return false;
  d->route = (uint8_t)route;
  d->lo_hz = lo_hz;
  d->registers_valid =
      xl9555_read(&expander, XL9555_INPUT0, &d->input0) &&
      xl9555_read(&expander, XL9555_INPUT1, &d->input1) &&
      xl9555_read(&expander, XL9555_OUTPUT0, &d->output0) &&
      xl9555_read(&expander, XL9555_OUTPUT1, &d->output1) &&
      xl9555_read(&expander, XL9555_CONFIG0, &d->config0) &&
      xl9555_read(&expander, XL9555_CONFIG1, &d->config1);
  return d->registers_valid;
}""",
         "RF diagnostics API implementation")

    once(board_c,
         "    route = next;\\n",
         """    route = next;
    // Diagnostic readback is deliberately non-blocking: a failed I2C
    // observation must never turn a completed RF route transition into failure.
    uint8_t o0 = 0, o1 = 0, c0 = 0, c1 = 0;
    const bool readback = xl9555_read(&expander, XL9555_OUTPUT0, &o0) &&
                          xl9555_read(&expander, XL9555_OUTPUT1, &o1) &&
                          xl9555_read(&expander, XL9555_CONFIG0, &c0) &&
                          xl9555_read(&expander, XL9555_CONFIG1, &c1);
    printf("RF-DIAG route=%u rf=%lu mixer=%d lna=%d readback=%d out0=%02X out1=%02X cfg0=%02X cfg1=%02X\\n",
           (unsigned)route, (unsigned long)rf_hz, air, lna, readback, o0, o1, c0, c1);
""",
         "RF route non-blocking output/config readback")

    # Add a periodic diagnostic snapshot to the existing serial report.
    once(receiver,
         "static void report(void) {\n  const si473x_signal_t* s = &chip.signal;",
         """static void report(void) {
  board_rf_diagnostics_t rfdiag = {0};
  const bool rfdiag_ok = board_rf_diagnostics(&rfdiag);
  serial_printf("RF-DIAG-SNAPSHOT route=%u lo=%luHz regs=%d in0=%02X in1=%02X out0=%02X out1=%02X cfg0=%02X cfg1=%02X frontend_rf=%luHz receiver_hz=%luHz frontend_ok=%d\\n",
                (unsigned)rfdiag.route, (unsigned long)rfdiag.lo_hz, rfdiag_ok,
                rfdiag.input0, rfdiag.input1, rfdiag.output0, rfdiag.output1,
                rfdiag.config0, rfdiag.config1, (unsigned long)frontend_hz,
                (unsigned long)board_frontend_receiver_hz(radio_model_frequency(&model)),
                !frontend_failed);
  const si473x_signal_t* s = &chip.signal;""",
         "RF snapshot serial report")

    once(receiver,
         "  const si473x_signal_t* s = &chip.signal;\n  const si473x_reception_t* r = settings();",
         """  const si473x_signal_t* s = &chip.signal;
  const si473x_reception_t* r = settings();
  serial_printf("SI4732-DIAG requested=%lu confirmed=%lu tuning=%d powered=%d valid=%d rssi=%u snr=%u agc=%d gain=%u bw=%lu error=%s\\n",
                (unsigned long)board_frontend_receiver_hz(radio_model_frequency(&model)),
                (unsigned long)chip.confirmed_hz, chip.tuning, chip.powered,
                s->valid, s->rssi, s->snr, s->agc_enabled, s->gain_index,
                (unsigned long)chip.bandwidth_hz, si473x_error_text(&chip));""",
         "SI4732 tuning snapshot")

    print("V5A RF diagnostics instrumented: XL9555 input/output/config, route, LO and SI4732 tune/status. RF behavior unchanged.")


if __name__ == "__main__":
    main()
