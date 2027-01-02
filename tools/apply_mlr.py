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
                                    'run spectrum test/native/spectrum_test.c src/services/spectrum.c -lm\n' + dx_test)
    native_tests.write_text(tests_text)


# Add audio capture diagnostics and native regression test.
shutil.copy2(root / "mlr" / "mlr_audio_metrics.h", app / "mlr_audio_metrics.h")
shutil.copy2(root / "mlr" / "mlr_audio_metrics.c", app / "mlr_audio_metrics.c")
shutil.copy2(root / "test" / "native" / "audio_metrics_test.c", upstream / "test" / "native" / "audio_metrics_test.c")

# Keep the metrics test in the native test suite.
metrics_test = "run audio_metrics test/native/audio_metrics_test.c src/app/mlr_audio_metrics.c"
if metrics_test not in tests_text:
    tests_text = tests_text.replace(
        "run audio_ring test/native/audio_ring_test.c src/app/mlr_audio_ring.c",
        "run audio_ring test/native/audio_ring_test.c src/app/mlr_audio_ring.c\\n" + metrics_test
    )
    native_tests.write_text(tests_text)

# Add the portable bounded audio FIFO and native regression test.
shutil.copy2(root / "mlr" / "mlr_audio_ring.h", app / "mlr_audio_ring.h")
shutil.copy2(root / "mlr" / "mlr_audio_ring.c", app / "mlr_audio_ring.c")
shutil.copy2(root / "test" / "native" / "audio_ring_test.c", upstream / "test" / "native" / "audio_ring_test.c")

# Keep the ring-buffer test in the native test suite.
if "run audio_ring test/native/audio_ring_test.c src/app/mlr_audio_ring.c" not in tests_text:
    tests_text = tests_text.replace(
        dx_test,
        dx_test + "\n" + "run audio_ring test/native/audio_ring_test.c src/app/mlr_audio_ring.c"
    )
    native_tests.write_text(tests_text)

# Replace the spectrum-only foreground read with continuous DMA draining.
board_c = upstream / "src" / "boards" / "v5a" / "board.c"
board_text = board_c.read_text()
if '#include "app/mlr_audio_ring.h"' not in board_text:
    board_text = board_text.replace(
        '#include "board.h"',
        '#include "board.h"\n#include "app/mlr_audio_ring.h"'
    )
    board_text = board_text.replace(
        '#include <esp_sleep.h>',
        '#include <esp_sleep.h>\n#include <freertos/FreeRTOS.h>\n#include <freertos/task.h>\n#include <string.h>'
    )
    board_text = board_text.replace(
        'static bool audio_sampling = false, audio_discard = true;',
        'static bool audio_sampling = false;\nstatic volatile bool audio_discard = true;\n'
        'static mlr_audio_ring_t digital_audio_ring;\n'
        'static portMUX_TYPE audio_mux = portMUX_INITIALIZER_UNLOCKED;\n'
        'static uint16_t spectrum_block[AUDIO_BLOCK];\n'
        'static bool spectrum_block_ready = false;'
    )
    marker = 'static void audio_begin(void) {'
    task_code = '''static void audio_capture_task(void* argument) {
  (void)argument;
  uint16_t block[AUDIO_BLOCK];
  for (;;) {
    size_t bytes = 0;
    if (!audio_sampling) { vTaskDelay(pdMS_TO_TICKS(20)); continue; }
    const esp_err_t result = i2s_read(I2S_NUM_0, block, sizeof block, &bytes, portMAX_DELAY);
    if (result != ESP_OK || bytes != sizeof block) continue;
    if (audio_discard) { audio_discard = false; continue; }
    for (size_t i = 0; i < AUDIO_BLOCK; ++i) block[i] &= 0x0FFF;
    portENTER_CRITICAL(&audio_mux);
    memcpy(spectrum_block, block, sizeof spectrum_block);
    spectrum_block_ready = true;
    (void)mlr_audio_ring_push(&digital_audio_ring, block, AUDIO_BLOCK);
    portEXIT_CRITICAL(&audio_mux);
  }
}
'''
    if marker not in board_text:
        raise SystemExit("Cannot find audio_begin insertion point")
    board_text = board_text.replace(marker, task_code + marker, 1)
    board_text = board_text.replace(
        '  audio_sampling = true; audio_discard = true;',
        '  mlr_audio_ring_init(&digital_audio_ring);\n'
        '  audio_sampling = true; audio_discard = true;\n'
        '  if (xTaskCreate(audio_capture_task, "audio-capture", 4096, NULL, 2, NULL) != pdPASS) {\n'
        '    audio_sampling = false; i2s_adc_disable(I2S_NUM_0); i2s_driver_uninstall(I2S_NUM_0);\n'
        '  }'
    )
    old_read = '''bool board_audio_read(uint16_t* samples, size_t count) {
  size_t bytes = 0;
  if (!audio_sampling || count > AUDIO_BLOCK ||
      i2s_read(I2S_NUM_0, samples, count * sizeof *samples, &bytes, 0) != ESP_OK || bytes != count * sizeof *samples)
    return false;
  if (audio_discard) { audio_discard = false; return false; }
  for (size_t i = 0; i < count; ++i) samples[i] &= 0x0FFF; // Upper bits carry the channel number.
  return true;
}'''
    new_read = '''bool board_audio_read(uint16_t* samples, size_t count) {
  if (!audio_sampling || !samples || !count || count > AUDIO_BLOCK) return false;
  bool ready;
  portENTER_CRITICAL(&audio_mux);
  ready = spectrum_block_ready;
  if (ready) {
    memcpy(samples, spectrum_block, count * sizeof *samples);
    spectrum_block_ready = false;
  }
  portEXIT_CRITICAL(&audio_mux);
  return ready;
}
void board_audio_stream_enable(bool enabled) {
  portENTER_CRITICAL(&audio_mux);
  mlr_audio_ring_enable(&digital_audio_ring, enabled);
  portEXIT_CRITICAL(&audio_mux);
}
size_t board_audio_stream_read(uint16_t* samples, size_t capacity) {
  size_t count;
  portENTER_CRITICAL(&audio_mux);
  count = mlr_audio_ring_read(&digital_audio_ring, samples, capacity);
  portEXIT_CRITICAL(&audio_mux);
  return count;
}
size_t board_audio_stream_available(void) {
  size_t count;
  portENTER_CRITICAL(&audio_mux);
  count = mlr_audio_ring_available(&digital_audio_ring);
  portEXIT_CRITICAL(&audio_mux);
  return count;
}
uint32_t board_audio_stream_overruns(void) {
  uint32_t count;
  portENTER_CRITICAL(&audio_mux);
  count = mlr_audio_ring_overruns(&digital_audio_ring);
  portEXIT_CRITICAL(&audio_mux);
  return count;
}'''
    if old_read not in board_text:
        raise SystemExit("Cannot locate original board_audio_read; refusing partial audio patch")
    board_text = board_text.replace(old_read, new_read, 1)
    board_c.write_text(board_text)

    board_h = upstream / "src" / "boards" / "v5a" / "board.h"
    header_text = board_h.read_text()
    if "board_audio_stream_enable" not in header_text:
        header_text = header_text.replace(
            'bool board_audio_read(uint16_t* samples, size_t count);',
            'bool board_audio_read(uint16_t* samples, size_t count);\n'
            '/* Enable an opt-in 16 kHz digital-audio FIFO; read returns samples available. */\n'
            'void board_audio_stream_enable(bool enabled);\n'
            'size_t board_audio_stream_read(uint16_t* samples, size_t capacity);\n'
            'size_t board_audio_stream_available(void);\n'
            'uint32_t board_audio_stream_overruns(void);'
        )
        board_h.write_text(header_text)
elif "board_audio_stream_overruns" not in board_c.read_text():
    raise SystemExit("Audio FIFO include exists but board integration is incomplete")

print("MLR overlay applied: SW 2.3–26.1 MHz, DX helpers and continuous opt-in audio FIFO.")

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


# MI-MINO AIR: select high-side injection at a fixed 10.7 MHz IF.
# LO = RF + IF moves the image response to RF + 21.4 MHz; keep the
# SA602/XL9555 routing and IF chain unchanged.
board_c = upstream / "src" / "boards" / "v5a" / "board.c"
board_text = board_c.read_text()
high_air = """  // MI-MINO AIR: high-side injection; IF remains 10.7 MHz.
  // LO = RF + IF moves the corresponding image to RF + 21.4 MHz.
  const uint32_t air_lo_hz = rf_hz + AIR_IF_HZ;
  if (next != ROUTE_AIR || lo_hz == air_lo_hz) return true;
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, air_lo_hz)) return false;
  lo_hz = air_lo_hz;
  return true;"""
low_air = """  // MI-MINO AIR: low-side injection; IF remains 10.7 MHz.
  // LO = RF - IF.
  if (next != ROUTE_AIR || lo_hz == rf_hz - AIR_IF_HZ) return true;
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, rf_hz - AIR_IF_HZ)) return false;
  lo_hz = rf_hz - AIR_IF_HZ;
  return true;"""
baseline_low_air = """  if (next != ROUTE_AIR || lo_hz == rf_hz - AIR_IF_HZ) return true;
  // Low-side injection: LO = RF - IF.
  lo_hz = 0;
  if (!si5351_set_clk0(&clock_generator, rf_hz - AIR_IF_HZ)) return false;
  lo_hz = rf_hz - AIR_IF_HZ;
  return true;"""
if low_air in board_text:
    board_text = board_text.replace(low_air, high_air, 1)
elif baseline_low_air in board_text:
    board_text = board_text.replace(baseline_low_air, high_air, 1)
elif high_air not in board_text:
    raise SystemExit("Cannot find expected AIR conversion; refusing unsafe patch")
board_c.write_text(board_text)
print("MI-MINO AIR: high-side Si5351 LO = RF + 10.7 MHz; SA602/XL9555 and 10.7 MHz IF unchanged.")
