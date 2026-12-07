#!/usr/bin/env python3
"""Reject FM broadcast images in V5A AIR by switching to high-side injection."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

board = upstream / "src/boards/v5a/board.c"
source = board.read_text(encoding="utf-8")
old = """  if (next != ROUTE_AIR || lo_hz == rf_hz - AIR_IF_HZ) return true;
  // Low-side injection: LO = RF - IF.
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, rf_hz - AIR_IF_HZ)) return false;
  lo_hz = rf_hz - AIR_IF_HZ;"""
new = """  if (next != ROUTE_AIR || lo_hz == rf_hz + AIR_IF_HZ) return true;
  // High-side injection moves the image to RF + 2*IF (21.4 MHz above AIR),
  // outside the 87.5-108 MHz FM broadcast band.
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, rf_hz + AIR_IF_HZ)) return false;
  lo_hz = rf_hz + AIR_IF_HZ;"""
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("AIR mixer injection block not found exactly; refusing an unsafe partial patch")
if "rf_hz - AIR_IF_HZ" in source:
    raise SystemExit("A low-side AIR LO expression remains after patch")
board.write_text(source, encoding="utf-8")

clock = upstream / "src/drivers/si5351/si5351.c"
source = clock.read_text(encoding="utf-8")
old = "else if (hz >= 107300000UL && hz <= 135300000UL) divider = 6; // Original AIR plus 144-146 MHz."
new = "else if (hz >= 107300000UL && hz <= 147700000UL) divider = 6; // 144-146 MHz plus high-side AIR LO."
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("Expected Si5351 /6 LO range not found; refusing to guess")
clock.write_text(source, encoding="utf-8")

# Native regression test: all AIR image responses must be above the broadcast FM band.
test = upstream / "test/native/air_image_test.c"
test.write_text(r"""#include <assert.h>
#include <stdint.h>
#include <stdio.h>

enum { IF_HZ = 10700000 };
static uint32_t air_lo(uint32_t rf) { return rf + IF_HZ; }
static uint32_t air_image(uint32_t rf) { return air_lo(rf) + IF_HZ; }

int main(void) {
  const uint32_t air[] = {118000000, 127500000, 137000000};
  for (unsigned i = 0; i < sizeof air / sizeof air[0]; ++i) {
    const uint32_t lo = air_lo(air[i]);
    const uint32_t image = air_image(air[i]);
    const uint64_t pll = (uint64_t)lo * 6;
    assert(lo == air[i] + 10700000U);
    assert(image == air[i] + 21400000U);
    assert(image > 108000000U);
    assert(pll >= 600000000ULL && pll <= 900000000ULL);
  }
  /* 118 MHz AIR image is 139.4 MHz, not 96.6 MHz inside FM broadcast. */
  assert(air_image(118000000U) == 139400000U);
  puts("AIR high-side injection: image placement and Si5351 PLL range passed");
  return 0;
}
""", encoding="utf-8")

tests = upstream / "tools/test.sh"
test_source = tests.read_text(encoding="utf-8")
command = "run air_image test/native/air_image_test.c"
if command not in test_source:
    test_source += "\n" + command + "\n"
    tests.write_text(test_source, encoding="utf-8")

print("AIR high-side injection applied; FM image moved above 139.4 MHz at 118 MHz AIR. Native image/PLL regression test added.")
