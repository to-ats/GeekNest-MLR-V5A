#!/usr/bin/env python3
"""Fail closed when the V5A external SI4732 reference clock did not start."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
receiver = root / "upstream/src/app/receiver.c"
source = receiver.read_text(encoding="utf-8")

old = """  const bool radio_ready = board_radio_begin();
  board_radio_set_powered(true); board_radio_reset();
  si473x_init(&chip, board_radio_bus());
  chip.log = log_line; chip.external_clock = BOARD_RADIO_EXTERNAL_CLOCK;
  failed = !si473x_begin(&chip);
  serial_printf("Receiver boot: board=%s LCD=%d framebuffer=%d largestblock=%u radiohw=%d I2C=0x%02x found=%d\\n", BOARD_NAME, lcd, buffered,
                (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_8BIT), radio_ready, chip.address, !failed);"""

new = """  const bool radio_ready = board_radio_begin();
  si473x_init(&chip, board_radio_bus());
  chip.log = log_line; chip.external_clock = BOARD_RADIO_EXTERNAL_CLOCK;
  if (!radio_ready) {
    failed = true;
    serial_println("Receiver boot: Si5351 32.768 kHz RCLK failed; SI4732 startup aborted");
  } else {
    board_radio_set_powered(true);
    board_radio_reset();
    failed = !si473x_begin(&chip);
  }
  serial_printf("Receiver boot: board=%s LCD=%d framebuffer=%d largestblock=%u radiohw=%d I2C=0x%02x found=%d\\n", BOARD_NAME, lcd, buffered,
                (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_8BIT), radio_ready, chip.address, !failed);"""

if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("RCLK guard: receiver startup anchor changed; refusing a blind patch")

if "Si5351 32.768 kHz RCLK failed; SI4732 startup aborted" not in source:
    raise SystemExit("RCLK guard: fail-closed diagnostic missing")
guard_block = source[source.index("if (!radio_ready)"):source.index('serial_printf("Receiver boot:')]
if guard_block.index("if (!radio_ready)") > guard_block.index("board_radio_reset();") if "board_radio_reset();" in guard_block else False:
    raise SystemExit("RCLK guard: radio reset still occurs before clock validation")
if "if (!radio_ready)" not in guard_block or guard_block.index("if (!radio_ready)") > guard_block.index("else {") or guard_block.index("board_radio_reset();") < guard_block.index("else {"):
    raise SystemExit("RCLK guard: startup guard order is invalid")

receiver.write_text(source, encoding="utf-8")
print("RCLK startup guard applied: SI4732 is not reset/started unless the 32.768 kHz reference clock locks.")
