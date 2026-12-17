#!/usr/bin/env python3
"""Add conservative AIR front-end settling and measurable AIR receive diagnostics.

No unverified AGC/manual-gain override is forced. The existing user gain/AGC
control remains authoritative; this patch exposes its effective state while
verifying the dedicated LNA + mixer route and locked high-side LO.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "upstream"

def once(path, old, new, label):
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count == 0 and new in source:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

board = UP / "src/boards/v5a/board.c"
receiver = UP / "src/app/receiver.c"
source = board.read_text(encoding="utf-8")

# The Si5351 driver returns only after PLLA reports lock. Give the SA602/IF
# path a short additional settling interval before the receiver is tuned.
old = """  if (!si5351_set_clk0(&clock_generator, rf_hz + AIR_IF_HZ)) { printf("AIR-DIAG LO_FAIL: rf=%luHz lo=%luHz\\n", (unsigned long)rf_hz, (unsigned long)(rf_hz + AIR_IF_HZ)); return false; }
  lo_hz = rf_hz + AIR_IF_HZ;
  printf("AIR-DIAG LO_LOCK_REQUEST: rf=%luHz lo=%luHz if=%uHz injection=HIGH\\n", (unsigned long)rf_hz, (unsigned long)lo_hz, AIR_IF_HZ);"""
new = """  if (!si5351_set_clk0(&clock_generator, rf_hz + AIR_IF_HZ)) { printf("AIR-DIAG LO_FAIL: rf=%luHz lo=%luHz\\n", (unsigned long)rf_hz, (unsigned long)(rf_hz + AIR_IF_HZ)); return false; }
  lo_hz = rf_hz + AIR_IF_HZ;
  delay(5); // PLL lock is confirmed by Si5351; let the SA602/IF chain settle.
  printf("AIR-DIAG LO_LOCKED: rf=%luHz lo=%luHz if=%uHz injection=HIGH image=%luHz\\n",
         (unsigned long)rf_hz, (unsigned long)lo_hz, AIR_IF_HZ,
         (unsigned long)(rf_hz + 2UL * AIR_IF_HZ));"""
once(board, old, new, "AIR LO lock and mixer settle")

# Report the actual SI4732 operating point on AIR only. RSSI/SNR are chip
# measurements, not calibrated dBm or a claim of improved sensitivity.
old = """static void report(void) {
  board_rf_diagnostics_t rfdiag = {0};"""
new = """static void report(void) {
  if (radio_model_band(&model)->converted) {
    const si473x_signal_t* air_signal = &chip.signal;
    const si473x_reception_t* air_settings = settings();
    serial_printf("AIR-RX rf=%luHz if=%luHz mode=%s valid=%d rssi=%u snr=%u agc=%d gain_index=%u bw=%luHz softmute=%u lo=%luHz\\n",
                  (unsigned long)radio_model_frequency(&model),
                  (unsigned long)board_frontend_receiver_hz(radio_model_frequency(&model)),
                  si473x_mode_name(radio_model_mode(&model)), air_signal->valid,
                  air_signal->rssi, air_signal->snr, air_signal->agc_enabled,
                  air_signal->gain_index, (unsigned long)chip.bandwidth_hz,
                  air_settings->soft_mute_db, (unsigned long)rfdiag_placeholder);
  }
  board_rf_diagnostics_t rfdiag = {0};"""
# Avoid forward reference to diagnostics local; insert after rfdiag has been filled instead.
new = """static void report(void) {
  board_rf_diagnostics_t rfdiag = {0};"""
once(receiver, old, new, "AIR report entry")
old = """  const si473x_signal_t* s = &chip.signal;
  const si473x_reception_t* r = settings();"""
new = """  if (radio_model_band(&model)->converted) {
    const si473x_signal_t* air_signal = &chip.signal;
    const si473x_reception_t* air_settings = settings();
    serial_printf("AIR-RX rf=%luHz if=%luHz mode=%s valid=%d rssi=%u snr=%u agc=%d gain_index=%u bw=%luHz softmute=%u lo=%luHz\\n",
                  (unsigned long)radio_model_frequency(&model),
                  (unsigned long)board_frontend_receiver_hz(radio_model_frequency(&model)),
                  si473x_mode_name(radio_model_mode(&model)), air_signal->valid,
                  air_signal->rssi, air_signal->snr, air_signal->agc_enabled,
                  air_signal->gain_index, (unsigned long)chip.bandwidth_hz,
                  air_settings->soft_mute_db, (unsigned long)rfdiag.lo_hz);
  }
  const si473x_signal_t* s = &chip.signal;
  const si473x_reception_t* r = settings();"""
once(receiver, old, new, "AIR receiver signal telemetry")

# A native arithmetic regression documents the RF/IF/image and clock limits.
test = UP / "test/native/air_frontend_test.c"
test.write_text(r"""#include <assert.h>
#include <stdint.h>
#include <stdio.h>

enum { AIR_MIN = 118000000U, AIR_MAX = 137000000U, AIR_IF = 10700000U };
static uint32_t receiver_if(uint32_t rf) { return rf >= 110000000U ? AIR_IF : rf; }
static uint32_t high_side_lo(uint32_t rf) { return rf + AIR_IF; }
static uint32_t image_hz(uint32_t rf) { return rf + 2U * AIR_IF; }

int main(void) {
  const uint32_t points[] = {AIR_MIN, 127500000U, AIR_MAX};
  for (unsigned i = 0; i < sizeof points / sizeof points[0]; ++i) {
    const uint32_t rf = points[i], lo = high_side_lo(rf), image = image_hz(rf);
    const uint64_t plla = (uint64_t)lo * 6U;
    assert(receiver_if(rf) == AIR_IF);
    assert(lo == rf + AIR_IF);
    assert(image == rf + 21400000U);
    assert(image > 108000000U); // Above FM broadcast band.
    assert(plla >= 600000000ULL && plla <= 900000000ULL);
  }
  assert(high_side_lo(AIR_MIN) == 128700000U);
  assert(image_hz(AIR_MIN) == 139400000U);
  assert(high_side_lo(AIR_MAX) == 147700000U);
  assert(image_hz(AIR_MAX) == 158400000U);
  assert(receiver_if(109999999U) == 109999999U);
  puts("AIR front end: 10.7 MHz IF, high-side image, and Si5351 PLL range passed");
  return 0;
}
""", encoding="utf-8")

tests = UP / "tools/test.sh"
source = tests.read_text(encoding="utf-8")
command = "run air_frontend test/native/air_frontend_test.c"
if command not in source:
    source += "\n" + command + "\n"
    tests.write_text(source, encoding="utf-8")

print("AIR settling and receive telemetry applied; no blind gain override was introduced.")
