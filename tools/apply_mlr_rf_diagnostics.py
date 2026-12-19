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

    # board.c is compiled as C; diagnostics use printf and must include stdio.
    board_source = board_c.read_text(encoding="utf-8")
    if '#include <stdio.h>' not in board_source:
        if '#include "board.h"\n' not in board_source:
            raise SystemExit("Cannot find board.h include for C stdio")
        board_source = board_source.replace('#include "board.h"\n',
                                            '#include "board.h"\n#include <stdio.h>\n', 1)
        board_c.write_text(board_source, encoding="utf-8")

    once(board_h,
         "uint32_t board_frontend_receiver_hz(uint32_t rf_hz);",
         """uint32_t board_frontend_receiver_hz(uint32_t rf_hz);
typedef struct {
  uint8_t input0, input1, output0, output1, config0, config1;
  bool registers_valid;
  bool state_matches;
  bool pin_state_matches;
  uint8_t expected_output0, expected_output1;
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
  d->expected_output0 = route == ROUTE_AIR
      ? (EXPANDER_RF_MIXER | EXPANDER_RF_LNA)
      : route == ROUTE_LNA ? EXPANDER_RF_LNA : 0;
  d->expected_output1 = route == ROUTE_AIR
      ? (EXPANDER_MIXER_POWER | EXPANDER_LNA_POWER)
      : route == ROUTE_LNA ? EXPANDER_LNA_POWER : 0;
  d->state_matches = d->registers_valid &&
      (d->output0 & (EXPANDER_RF_MIXER | EXPANDER_RF_LNA)) == d->expected_output0 &&
      (d->output1 & (EXPANDER_MIXER_POWER | EXPANDER_LNA_POWER)) == d->expected_output1 &&
      (d->config0 & (EXPANDER_RF_MIXER | EXPANDER_RF_LNA)) == 0 &&
      (d->config1 & (EXPANDER_MIXER_POWER | EXPANDER_LNA_POWER)) == 0;
  /* Input registers sample the physical XL9555 pins, independently of the
     output latch. Report this separately: it is diagnostic, never a gate. */
  d->pin_state_matches = d->registers_valid &&
      (d->input0 & (EXPANDER_RF_MIXER | EXPANDER_RF_LNA)) == d->expected_output0 &&
      (d->input1 & (EXPANDER_MIXER_POWER | EXPANDER_LNA_POWER)) == d->expected_output1;
  return d->registers_valid;
}""",
         "RF diagnostics API implementation")

    once(board_c,
         "    route = next;\n",
         """    route = next;
    uint8_t o0 = 0, o1 = 0, c0 = 0, c1 = 0;
    const bool readback = xl9555_read(&expander, XL9555_OUTPUT0, &o0) &&
                          xl9555_read(&expander, XL9555_OUTPUT1, &o1) &&
                          xl9555_read(&expander, XL9555_CONFIG0, &c0) &&
                          xl9555_read(&expander, XL9555_CONFIG1, &c1);
    printf("RF-DIAG route=%u rf=%lu mixer=%d lna=%d readback=%d out0=%02X out1=%02X cfg0=%02X cfg1=%02X\\n",
           (unsigned)route, (unsigned long)rf_hz, air, lna, readback, o0, o1, c0, c1);
    /* Diagnostics must never turn a successful RF route into a failed tune. */
""",
         "RF route output/config readback")

    # Add a periodic diagnostic snapshot to the existing serial report.
    once(receiver,
         "static void report(void) {\n  const si473x_signal_t* s = &chip.signal;",
         """static void report(void) {
  board_rf_diagnostics_t rfdiag = {0};
  const bool rfdiag_ok = board_rf_diagnostics(&rfdiag);
  serial_printf("RF-DIAG-SNAPSHOT route=%u lo=%luHz regs=%d latch_match=%d pin_match=%d expected0=%02X expected1=%02X in0=%02X in1=%02X out0=%02X out1=%02X cfg0=%02X cfg1=%02X frontend_rf=%luHz receiver_hz=%luHz frontend_ok=%d\\n",
                (unsigned)rfdiag.route, (unsigned long)rfdiag.lo_hz, rfdiag_ok,
                rfdiag.state_matches, rfdiag.pin_state_matches, rfdiag.expected_output0, rfdiag.expected_output1,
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
