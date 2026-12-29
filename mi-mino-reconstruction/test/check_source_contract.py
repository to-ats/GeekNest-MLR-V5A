from pathlib import Path
p = Path(__file__).parents[1]
h = (p/"include"/"board_v5a.h").read_text()
d = (p/"include"/"si4732_diag.h").read_text()
c = (p/"src"/"si4732_diag.cpp").read_text()
m = (p/"src"/"main.cpp").read_text()

assert "I2C_SDA_PIN = 13" in h and "I2C_SCL_PIN = 15" in h
for a in ("0x11", "0x60", "0x20"): assert a in h
assert "CMD_GET_REV = 0x10" in d
assert "CMD_GET_STATUS = 0xE0" in d
assert "status & 0x80" in c and "status & 0x40" in c
assert "getRevision" in c
assert "identifyAlreadyPoweredSi4732" in m
assert "if (c == 'r' || c == 'R')" in m
for forbidden in ("CMD_POWER_UP", "CMD_AM_TUNE_FREQ", "POWER_UP", "AM_TUNE_FREQ"):
    assert forbidden not in d+c+m
assert "XL9555" not in c
print("OK: GET_REV serial-triggered; no power-up/tune/frontend writes")
