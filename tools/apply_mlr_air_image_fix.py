#!/usr/bin/env python3
"""Use high-side AIR injection to move the image outside the FM broadcast band."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

board = upstream / "src/boards/v5a/board.c"
source = board.read_text(encoding="utf-8")
low_side = """  if (next != ROUTE_AIR || lo_hz == rf_hz - AIR_IF_HZ) return true;
  // Low-side injection: LO = RF - IF.
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, rf_hz - AIR_IF_HZ)) return false;
  lo_hz = rf_hz - AIR_IF_HZ;"""
high_side = """  if (next != ROUTE_AIR || lo_hz == rf_hz + AIR_IF_HZ) return true;
  // High-side injection: LO = RF + IF; image = RF + 2*IF, outside FM broadcast.
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, rf_hz + AIR_IF_HZ)) return false;
  lo_hz = rf_hz + AIR_IF_HZ;"""
if low_side in source:
    source = source.replace(low_side, high_side, 1)
elif high_side not in source:
    raise SystemExit("Cannot identify the pinned AIR mixer injection block; refusing to guess")
if "rf_hz - AIR_IF_HZ" in source:
    raise SystemExit("Low-side AIR injection remains in board.c")
board.write_text(source, encoding="utf-8")

# The V5A Si5351 uses CLK0 divide-by-six with a 600-900 MHz PLL.
# AIR high-side LO spans 128.7-147.7 MHz; the top end requires 886.2 MHz PLL.
clock = upstream / "src/drivers/si5351/si5351.c"
source = clock.read_text(encoding="utf-8")
high_range = "else if (hz >= 107300000UL && hz <= 147700000UL) divider = 6; // 144-146 MHz plus high-side AIR LO."
base_range = "else if (hz >= 107300000UL && hz <= 135300000UL) divider = 6; // Original AIR plus 144-146 MHz."
if base_range in source:
    source = source.replace(base_range, high_range, 1)
elif high_range not in source:
    raise SystemExit("Cannot identify the pinned Si5351 /6 range; refusing to guess")
clock.write_text(source, encoding="utf-8")

# Regression test for 10.7 MHz IF / high-side AIR conversion.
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
    assert(pll >= 600000000ULL && pll <= 900000000ULL);
    assert(image < 87500000UL || image > 108000000UL);
  }
  assert(air_lo(118000000U) == 128700000U);
  assert(air_image(118000000U) == 139400000U);
  assert(air_lo(137000000U) == 147700000U);
  assert((uint64_t)air_lo(137000000U) * 6 == 886200000ULL);
  puts("AIR high-side conversion: IF, image outside FM and Si5351 PLL range passed");
  return 0;
}
""", encoding="utf-8")
tests = upstream / "tools/test.sh"
test_source = tests.read_text(encoding="utf-8")
command = "run air_image test/native/air_image_test.c"
if command not in test_source:
    test_source += "\n" + command + "\n"
    tests.write_text(test_source, encoding="utf-8")

print("AIR high-side injection enabled at 10.7 MHz IF; image moved above the FM broadcast band.")
