#!/usr/bin/env python3
"""Add read-only V5A RF/SI4732 telemetry; never changes RF control behavior."""
from pathlib import Path
root = Path(__file__).resolve().parents[1]
up = root / "upstream"

def once(path, old, new, label):
    s = path.read_text(encoding="utf-8")
    if s.count(old) != 1:
        raise SystemExit(f"{label}: expected exactly one anchor")
    path.write_text(s.replace(old, new, 1), encoding="utf-8")

h = up / "src/boards/v5a/board.h"
once(h, "uint32_t board_frontend_receiver_hz(uint32_t rf_hz);",
"""uint32_t board_frontend_receiver_hz(uint32_t rf_hz);
typedef struct {
  uint8_t route, input0, input1, output0, output1, config0, config1;
  uint32_t lo_hz;
  bool registers_valid;
} board_rf_diag_t;
bool board_rf_diag_read(board_rf_diag_t* out);""", "board RF diagnostics declaration")

c = up / "src/boards/v5a/board.c"
once(c, "uint32_t board_frontend_receiver_hz(uint32_t rf_hz) { return route_for(rf_hz) == ROUTE_AIR ? AIR_IF_HZ : rf_hz; }",
"""uint32_t board_frontend_receiver_hz(uint32_t rf_hz) { return route_for(rf_hz) == ROUTE_AIR ? AIR_IF_HZ : rf_hz; }
bool board_rf_diag_read(board_rf_diag_t* d) {
  if (!d) return false;
  d->route = (uint8_t)route; d->lo_hz = lo_hz;
  d->registers_valid =
      xl9555_read(&expander, XL9555_INPUT0, &d->input0) &&
      xl9555_read(&expander, XL9555_INPUT1, &d->input1) &&
      xl9555_read(&expander, XL9555_OUTPUT0, &d->output0) &&
      xl9555_read(&expander, XL9555_OUTPUT1, &d->output1) &&
      xl9555_read(&expander, XL9555_CONFIG0, &d->config0) &&
      xl9555_read(&expander, XL9555_CONFIG1, &d->config1);
  return d->registers_valid;
}""", "board RF diagnostics implementation")

r = up / "src/app/receiver.c"
once(r, "static void report(void) {\n  const si473x_signal_t* s = &chip.signal;
  serial_printf("SI-DIAG addr=%02X mode=%s part=%02X fw=%02X.%02X patch=%04X rssi=%u snr=%u valid=%d err=%s\\n",
      chip.address, si473x_mode_name(radio_model_mode(&model)), chip.revision.part,
      chip.revision.major, chip.revision.minor, chip.revision.patch,
      chip.signal.rssi, chip.signal.snr, chip.signal.valid, si473x_error_text(&chip));",
"""static void report(void) {
  board_rf_diag_t d = {0};
  const bool diag_ok = board_rf_diag_read(&d);
  serial_printf("RF-DIAG route=%u lo=%lu regs=%d in=%02X/%02X out=%02X/%02X cfg=%02X/%02X rf=%lu rx=%lu frontend_failed=%d\\n",
      d.route, (unsigned long)d.lo_hz, diag_ok, d.input0, d.input1, d.output0, d.output1,
      d.config0, d.config1, (unsigned long)radio_model_frequency(&model),
      (unsigned long)board_frontend_receiver_hz(radio_model_frequency(&model)), frontend_failed);
  const si473x_signal_t* s = &chip.signal;""", "receiver RF report")
print("Read-only RF diagnostics added.")
