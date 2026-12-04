#!/usr/bin/env python3
"""Apply V5A band limits and portable MLR/DX helpers to pinned TinyRadio."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

# Keep the channel-bank module available in the source tree, but do not remap
# any physical keys: preserve TinyRadio's original encoder and volume controls.
app = upstream / "src" / "app"
app.mkdir(parents=True, exist_ok=True)
shutil.copy2(root / "mlr" / "mlr_channel_banks.h", app / "mlr_channel_banks.h")
shutil.copy2(root / "mlr" / "mlr_channel_banks.c", app / "mlr_channel_banks.c")
shutil.copy2(root / "mlr" / "mlr_dx.h", app / "mlr_dx.h")
shutil.copy2(root / "mlr" / "mlr_dx.c", app / "mlr_dx.c")

# Keep the portable DX math test in the pinned upstream test tree.
shutil.copy2(root / "test" / "native" / "dx_test.c", upstream / "test" / "native" / "dx_test.c")

native_tests = upstream / "tools" / "test.sh"
tests_text = native_tests.read_text()
dx_test = 'run dx test/native/dx_test.c src/app/mlr_dx.c -lm'
if dx_test not in tests_text:
    tests_text = tests_text.replace('run spectrum test/native/spectrum_test.c src/services/spectrum.c -lm',
                                    'run spectrum test/native/spectrum_test.c src/services/spectrum.c -lm\\n' + dx_test)
    native_tests.write_text(tests_text)

# Restrict SW tuning to the SI4732-A10 documented range.
model = upstream / "src" / "radio" / "model.c"
model_text = model.read_text()
old_band = '{"SW", 1711000, 30000000, 7100000, false, true, false, true}'
new_band = '{"SW", 2300000, 26100000, 7100000, false, true, false, true}'
if old_band in model_text:
    model_text = model_text.replace(old_band, new_band, 1)
elif new_band not in model_text:
    raise SystemExit("Could not locate expected SW band definition; refusing unsafe patch")
model.write_text(model_text)

# Align the native radio-model test with the real SI4732-A10 SW upper limit.
test_file = upstream / "test" / "native" / "model_test.c"
test_text = test_file.read_text()
test_text = test_text.replace(
    "radio_model_set_frequency(&model, 30000000);",
    "radio_model_set_frequency(&model, 26100000);",
)
test_text = test_text.replace(
    "radio_model_frequency(&model) == 29999800",
    "radio_model_frequency(&model) == 26099800",
)
if ("radio_model_frequency(&model) == 29999800" in test_text or
        "radio_model_set_frequency(&model, 30000000)" in test_text):
    raise SystemExit("Unpatched legacy 30 MHz model expectation remains in native tests")
test_file.write_text(test_text)

print("MLR overlay applied: original controls preserved; SW 2.3–26.1 MHz; DX locator helpers added.")
