#!/usr/bin/env python3
"""Restore the original TinyRadio V5A direct/LNA/AIR routing thresholds and test them."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "upstream"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one match, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    board = UPSTREAM / "src/boards/v5a/board.c"
    if not board.is_file():
        raise SystemExit("Pinned TinyRadio V5A board.c is missing")

    target_header = UPSTREAM / "src/boards/v5a/rf_route.h"
    target_header.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "mlr/v5a_rf_route.h", target_header)

    source = board.read_text(encoding="utf-8")
    if '#include "rf_route.h"' not in source:
        replace_once(board, '#include "pins.h"\n',
                     '#include "pins.h"\n#include "rf_route.h"\n',
                     "V5A RF route header include")
    replace_once(
        board,
        'enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };\n',
        '',
        "V5A RF route enum extraction",
    )
    replace_once(
        board,
        'static enum route route_for(uint32_t rf_hz) {\n'
        '  return rf_hz >= 110000000 ? ROUTE_AIR : rf_hz >= 2000000 ? ROUTE_LNA : ROUTE_DIRECT;\n'
        '}\n',
        '',
        "V5A RF route threshold extraction",
    )

    test_target = UPSTREAM / "test/native/v5a_route_test.c"
    shutil.copy2(ROOT / "test/native/v5a_route_test.c", test_target)
    tests = UPSTREAM / "tools/test.sh"
    test_source = tests.read_text(encoding="utf-8")
    command = "run v5a_route test/native/v5a_route_test.c"
    if command not in test_source:
        replace_once(tests, "run model test/native/model_test.c src/radio/model.c\n",
                     "run model test/native/model_test.c src/radio/model.c\n" + command + "\n",
                     "V5A route regression test insertion")
    print("Original TinyRadio V5A RF route thresholds restored; route regression test installed.")


if __name__ == "__main__":
    main()
