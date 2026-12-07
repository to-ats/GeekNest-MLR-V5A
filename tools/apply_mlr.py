#!/usr/bin/env python3
"""Apply V5A band limits and portable MLR/DX helpers to pinned TinyRadio."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
upstream = root / "upstream"

# Give the 4 MiB V5A a single 3 MiB application slot (no OTA slot).
# The stock dual-slot layout only allows 1.25 MiB per application.
partition_src = root / "mlr" / "partitions_v5a.csv"
shutil.copy2(partition_src, upstream / "partitions_v5a.csv")
pio_ini = upstream / "platformio.ini"
pio_text = pio_ini.read_text()
section = "[env:v5a]\n"
partition_setting = "board_build.partitions = partitions_v5a.csv\n"
if partition_setting not in pio_text:
    if section not in pio_text:
        raise SystemExit("Cannot find [env:v5a] in upstream platformio.ini")
    pio_text = pio_text.replace(section, section + partition_setting, 1)
    pio_ini.write_text(pio_text)

# Keep the channel-bank module available in the source tree, but do not remap
# any physical keys: preserve TinyRadio's original encoder and volume controls.
app = upstream / "src" / "app"
app.mkdir(parents=True, exist_ok=True)
shutil.copy2(root / "mlr" / "mlr_channel_banks.h", app / "mlr_channel_banks.h")
shutil.copy2(root / "mlr" / "mlr_channel_banks.c", app / "mlr_channel_banks.c")
shutil.copy2(root / "test" / "native" / "channel_bands_test.c", upstream / "test" / "native" / "channel_bands_test.c")
shutil.copy2(root / "mlr" / "mlr_dx.h", app / "mlr_dx.h")
shutil.copy2(root / "mlr" / "mlr_dx.c", app / "mlr_dx.c")

# Keep the portable DX math test in the pinned upstream test tree.
shutil.copy2(root / "test" / "native" / "dx_test.c", upstream / "test" / "native" / "dx_test.c")

native_tests = upstream / "tools" / "test.sh"
tests_text = native_tests.read_text()
dx_test = 'run dx test/native/dx_test.c src/app/mlr_dx.c -lm'
channel_test = 'run channel_bands test/native/channel_bands_test.c src/app/mlr_channel_banks.c src/radio/model.c'
if channel_test not in tests_text:
    tests_text += chr(10) + channel_test
    native_tests.write_text(tests_text)
if dx_test not in tests_text:
    tests_text = tests_text.replace('run spectrum test/native/spectrum_test.c src/services/spectrum.c -lm',
                                    'run spectrum test/native/spectrum_test.c src/services/spectrum.c -lm\n' + dx_test)
    native_tests.write_text(tests_text)


# Add audio capture diagnostics and native regression test.
shutil.copy2(root / "mlr" / "mlr_audio_metrics.h", app / "mlr_audio_metrics.h")
shutil.copy2(root / "mlr" / "mlr_audio_metrics.c", app / "mlr_audio_metrics.c")
shutil.copy2(root / "test" / "native" / "audio_metrics_test.c", upstream / "test" / "native" / "audio_metrics_test.c")

# Add native-testable ITA2 RTTY and Morse CW audio decoders.
shutil.copy2(root / "mlr" / "mlr_rtty.h", app / "mlr_rtty.h")
shutil.copy2(root / "mlr" / "mlr_rtty.c", app / "mlr_rtty.c")
shutil.copy2(root / "test" / "native" / "rtty_test.c", upstream / "test" / "native" / "rtty_test.c")
shutil.copy2(root / "mlr" / "mlr_cw.h", app / "mlr_cw.h")
shutil.copy2(root / "mlr" / "mlr_cw.c", app / "mlr_cw.c")
shutil.copy2(root / "test" / "native" / "cw_test.c", upstream / "test" / "native" / "cw_test.c")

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

# Keep the audio metrics test in the native test suite.
metrics_test = "run audio_metrics test/native/audio_metrics_test.c src/app/mlr_audio_metrics.c"
if metrics_test not in tests_text:
    tests_text = tests_text.replace(
        "run audio_ring test/native/audio_ring_test.c src/app/mlr_audio_ring.c",
        "run audio_ring test/native/audio_ring_test.c src/app/mlr_audio_ring.c" + "\n" + metrics_test
    )
    native_tests.write_text(tests_text)

# Run the synthetic RTTY decoder regression test in the native suite.
rtty_test = "run rtty test/native/rtty_test.c src/app/mlr_rtty.c -lm"
if rtty_test not in tests_text:
    tests_text += chr(10) + rtty_test
    native_tests.write_text(tests_text)
cw_test = "run cw test/native/cw_test.c src/app/mlr_cw.c -lm"
if cw_test not in tests_text:
    tests_text += chr(10) + cw_test + chr(10)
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
        'static volatile bool audio_sampling = false;\nstatic volatile bool audio_discard = true;\nstatic bool audio_capture_task_started = false;\n'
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
    const esp_err_t result = i2s_read(I2S_NUM_0, block, sizeof block, &bytes, pdMS_TO_TICKS(20));
    if (result != ESP_OK || bytes != sizeof block) {
      vTaskDelay(pdMS_TO_TICKS(1));
      continue;
    }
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
        '  audio_capture_task_started = (xTaskCreate(audio_capture_task, "audio-capture", 4096, NULL, 2, NULL) == pdPASS);'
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
  if (!audio_capture_task_started) {
    size_t bytes = 0;
    if (i2s_read(I2S_NUM_0, samples, count * sizeof *samples, &bytes, 0) != ESP_OK || bytes != count * sizeof *samples)
      return false;
    if (audio_discard) { audio_discard = false; return false; }
    for (size_t i = 0; i < count; ++i) samples[i] &= 0x0FFF;
    return true;
  }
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



# Integrate the lightweight RTTY decoder into the V5A receiver and main text area.
receiver = upstream / "src" / "app" / "receiver.c"
receiver_text = receiver.read_text()
if '#include "app/mlr_rtty.h"' not in receiver_text:
    receiver_text = receiver_text.replace(
        '#include "receiver.h"',
        '#include "receiver.h"' + chr(10) + '#include "app/mlr_rtty.h"'
    )
if '#include "app/mlr_channel_banks.h"' not in receiver_text:
    receiver_text = receiver_text.replace(
        '#include "receiver.h"',
        '#include "receiver.h"' + chr(10) + '#include "app/mlr_channel_banks.h"'
    )
if "static mlr_rtty_t rtty_decoder;" not in receiver_text:
    receiver_text = receiver_text.replace(
        "static si473x_t chip;",
        "static si473x_t chip;" + chr(10) +
        "static mlr_rtty_t rtty_decoder;" + chr(10) +
        "static bool rtty_enabled = false;" + chr(10) +
        "static bool rtty_stream_active = false;" + chr(10) +
        "static bool meter_preset_mode = false;" + chr(10) +
        "static char rtty_text[128];"
    )

radio_message_old = """static const char* radio_message(void) {
  return rds_enhanced_text(&chip.rds)[0] ? rds_enhanced_text(&chip.rds) : rds_radio_text(&chip.rds);
}"""
radio_message_new = """static const char* radio_message(void) {
  if (rtty_enabled) return rtty_text;
  return rds_enhanced_text(&chip.rds)[0] ? rds_enhanced_text(&chip.rds) : rds_radio_text(&chip.rds);
}"""
if radio_message_old in receiver_text:
    receiver_text = receiver_text.replace(radio_message_old, radio_message_new, 1)
elif radio_message_new not in receiver_text:
    raise SystemExit("Cannot locate radio_message() for RTTY text display")

changed_old = """static void changed_configuration(void) {
  if (chip.seeking && !si473x_cancel_seek(&chip)) fail();
  seek_mode = false; pending_seek = seek_direction = 0;
  reconfigure = true; edited_at = millis(); dirty = true;
}"""
changed_new = """static void changed_configuration(void) {
  if (rtty_stream_active) board_audio_stream_enable(false);
  rtty_stream_active = false;
  if (rtty_enabled && !si473x_is_ssb(radio_model_mode(&model))) {
    rtty_enabled = false;
    serial_println("RTTY disabled: select LSB or USB");
  }
  if (chip.seeking && !si473x_cancel_seek(&chip)) fail();
  seek_mode = false; pending_seek = seek_direction = 0;
  reconfigure = true; edited_at = millis(); dirty = true;
}"""
if changed_old in receiver_text:
    receiver_text = receiver_text.replace(changed_old, changed_new, 1)
elif changed_new not in receiver_text:
    raise SystemExit("Cannot find changed_configuration() for safe RTTY integration")

if "static void set_rtty_enabled(bool enabled)" not in receiver_text:
    helper = """static void set_rtty_enabled(bool enabled) {
  if (enabled && !si473x_is_ssb(radio_model_mode(&model))) {
    serial_println("RTTY requires LSB or USB; choose a sideband mode first");
    return;
  }
  if (enabled) { cw_enabled = false; cw_stream_active = false; board_audio_stream_enable(false); }
  rtty_enabled = enabled;
  mlr_rtty_init(&rtty_decoder);
  mlr_rtty_set_reverse(&rtty_decoder, radio_model_mode(&model) == SI473X_LSB);
  rtty_text[0] = 0;
  rtty_stream_active = enabled && audio_ready && !reconfigure;
  board_audio_stream_enable(rtty_stream_active);
  serial_println(enabled ? "RTTY decoder ON (45.45 baud, 170 Hz shift)" : "RTTY decoder OFF");
  dirty = true;
}
static void append_rtty_text(const char* text, size_t count) {
  for (size_t i = 0; i < count; ++i) {
    if ((unsigned char)text[i] == 13) continue;
    size_t length = strlen(rtty_text);
    if (length >= sizeof rtty_text - 2) {
      memmove(rtty_text, rtty_text + 1, sizeof rtty_text - 2);
      length = sizeof rtty_text - 2;
    }
    rtty_text[length] = text[i];
    rtty_text[length + 1] = 0;
  }
}
"""
    receiver_text = receiver_text.replace("static void long_press(void) {", helper+"static void long_press(void) {", 1)

receiver_text = receiver_text.replace(
    "  } else if (field == UI_FIELD_VOLUME) toggle_mute();",
    "  } else if (field == UI_FIELD_MODE) set_rtty_enabled(!rtty_enabled);" + chr(10) +
    "  else if (field == UI_FIELD_STEP) { if (meter_preset_mode) mlr_channel_bank_turn(1); meter_preset_mode = true; if (mlr_channel_step(&model, 0)) changed_configuration(); dirty = true; }" + chr(10) +
    "  else if (field == UI_FIELD_VOLUME) toggle_mute();",
    1
)
receiver_text = receiver_text.replace(
    "  else { field = (ui_field_t)((field + 1) % UI_FIELD_COUNT); dirty = true; }",
    "  else { if (field == UI_FIELD_STEP && meter_preset_mode) meter_preset_mode = false; field = (ui_field_t)((field + 1) % UI_FIELD_COUNT); dirty = true; }",
    1
)
receiver_text = receiver_text.replace(
    "    case UI_FIELD_STEP: radio_model_turn_step(&model, delta); break;",
    "    case UI_FIELD_STEP: if (meter_preset_mode) { if (mlr_channel_step(&model, delta)) changed_configuration(); } else radio_model_turn_step(&model, delta); break;",
    1
)
receiver_text = receiver_text.replace(
    "    else if (c == 'm') toggle_mute();",
    "    else if (c == 'd') set_rtty_enabled(!rtty_enabled);" + chr(10) +
    "    else if (c == 'm') toggle_mute();",
    1
)
receiver_text = receiver_text.replace(
    "  view.ps = rds_ps(&chip.rds); view.message = radio_message();",
    '  view.ps = rtty_enabled ? "RTTY 45.45" : rds_ps(&chip.rds); view.message = radio_message();',
    1
)
receiver_text = receiver_text.replace(
    '  view.notice = power_pending ? "Release to power off" : theme_notice ? theme_text : NULL;',
    '  view.notice = power_pending ? "Release to power off" : theme_notice ? theme_text : (strcmp(mlr_channel_bank_name(), "Radioamatori") == 0 ? "BANCO HF: RADIOAMATORI" : "BANCO HF: BROADCAST");',
    1
)
receiver_text = receiver_text.replace(
    "  radio_model_init(&model);" + chr(10) + "  load_settings();",
    "  radio_model_init(&model);" + chr(10) +
    "  mlr_rtty_init(&rtty_decoder);" + chr(10) +
    "  load_settings();",
    1
)
receiver_text = receiver_text.replace(
    "      if (set_audio_muted(muted)) { audio_ready = true; board_speaker_set_enabled(true); }",
    """      if (set_audio_muted(muted)) {
        audio_ready = true; board_speaker_set_enabled(true);
        /* The foreground stream-state check enables a clean FIFO after tuning. */
      }""",
    1
)
audio_marker = "  if (BOARD_AUDIO_RATE && now - last_spectrum >= 66) {"
if "mlr_rtty_process(&rtty_decoder" not in receiver_text:
    audio_code = """  if (rtty_enabled && (reconfigure || chip.tuning || chip.seeking || !audio_ready)) {
    if (rtty_stream_active) board_audio_stream_enable(false);
    rtty_stream_active = false;
  } else if (rtty_enabled && audio_ready && !rtty_stream_active) {
    mlr_rtty_init(&rtty_decoder);
    mlr_rtty_set_reverse(&rtty_decoder, radio_model_mode(&model) == SI473X_LSB);
    board_audio_stream_enable(true);
    rtty_stream_active = true;
  }
  if (rtty_enabled && rtty_stream_active && audio_ready && !reconfigure && !chip.tuning && !chip.seeking) {
    /* Drain at most two 16 ms blocks per UI pass: catch up after brief delays
       without allowing digital DSP to monopolize the foreground loop. */
    uint16_t audio_samples[256];
    for (uint8_t batch = 0; batch < 2; ++batch) {
      const size_t audio_count = board_audio_stream_read(audio_samples, 256);
      if (!audio_count) break;
      char decoded[32];
      const size_t decoded_count = mlr_rtty_process(&rtty_decoder, audio_samples, audio_count, decoded, sizeof decoded);
      if (decoded_count) {
        append_rtty_text(decoded, decoded_count);
        dirty = true;
      }
    }
  }
"""
    if audio_marker not in receiver_text:
        raise SystemExit("Cannot locate receiver audio update point")
    receiver_text = receiver_text.replace(audio_marker, audio_code+audio_marker, 1)

if "board_audio_stream_read(audio_samples, 256)" not in receiver_text:
    raise SystemExit("RTTY audio consumer insertion failed")
if receiver_text.count("set_rtty_enabled(!rtty_enabled)") != 2:
    raise SystemExit("RTTY controls were not inserted in long-press and serial input")
if 'view.ps = rtty_enabled ? "RTTY 45.45"' not in receiver_text:
    raise SystemExit("RTTY label was not connected to the display")
if "if (rtty_enabled) return rtty_text;" not in receiver_text:
    raise SystemExit("RTTY decoded text was not connected to the display")
if receiver_text.count("mlr_rtty_set_reverse(&rtty_decoder") < 2:
    raise SystemExit("RTTY sideband polarity handling missing")
if "board_audio_stream_enable(true)" not in receiver_text:
    raise SystemExit("RTTY audio FIFO is not re-enabled after tuning")

# Add a second, lightweight CW decoder to the same opt-in audio stream.
if '#include "app/mlr_cw.h"' not in receiver_text:
    receiver_text = receiver_text.replace('#include "app/mlr_rtty.h"',
        '#include "app/mlr_rtty.h"\n#include "app/mlr_cw.h"', 1)
if "static mlr_cw_t cw_decoder;" not in receiver_text:
    receiver_text = receiver_text.replace(
        "static mlr_rtty_t rtty_decoder;",
        "static mlr_rtty_t rtty_decoder;\nstatic mlr_cw_t cw_decoder;\n"
        "static bool cw_enabled = false;\nstatic bool cw_stream_active = false;\n"
        "static char cw_text[128];", 1)
receiver_text = receiver_text.replace(
    "  if (rtty_enabled) return rtty_text;",
    "  if (cw_enabled) return cw_text;\n  if (rtty_enabled) return rtty_text;", 1)
if "static void set_cw_enabled(bool enabled)" not in receiver_text:
    cw_helper = """static void set_cw_enabled(bool enabled) {
  if (enabled && !si473x_is_ssb(radio_model_mode(&model))) {
    serial_println("CW requires USB or LSB; select a sideband mode first");
    return;
  }
  if (enabled) { rtty_enabled = false; rtty_stream_active = false; board_audio_stream_enable(false); }
  cw_enabled = enabled;
  mlr_cw_init(&cw_decoder);
  cw_text[0] = 0;
  cw_stream_active = enabled && audio_ready && !reconfigure;
  board_audio_stream_enable(cw_stream_active);
  serial_println(enabled ? "CW decoder ON (700 Hz audio tone)" : "CW decoder OFF");
  dirty = true;
}
static void append_cw_text(const char* text, size_t count) {
  for (size_t i = 0; i < count; ++i) {
    size_t length = strlen(cw_text);
    if (length >= sizeof cw_text - 2) {
      memmove(cw_text, cw_text + 1, sizeof cw_text - 2);
      length = sizeof cw_text - 2;
    }
    cw_text[length] = text[i];
    cw_text[length + 1] = 0;
  }
}
"""
    receiver_text = receiver_text.replace("static void long_press(void) {", cw_helper + "static void long_press(void) {", 1)
receiver_text = receiver_text.replace(
    "if (rtty_stream_active) board_audio_stream_enable(false);\n  rtty_stream_active = false;",
    "if (rtty_stream_active || cw_stream_active) board_audio_stream_enable(false);\n  rtty_stream_active = false; cw_stream_active = false;", 1)
receiver_text = receiver_text.replace(
    'view.ps = rtty_enabled ? "RTTY 45.45" : rds_ps(&chip.rds);',
    'view.ps = cw_enabled ? "CW MORSE" : rtty_enabled ? "RTTY 45.45" : rds_ps(&chip.rds);', 1)
# Keep CW independently selectable from the digital tools menu over the same FIFO.
receiver_text = receiver_text.replace(
    '    else if (c == \'d\') set_rtty_enabled(!rtty_enabled);',
    '    else if (c == \'d\') set_rtty_enabled(!rtty_enabled);\n    else if (c == \'c\') set_cw_enabled(!cw_enabled);', 1)
# Extend the existing bounded audio consumer; the receiver still owns all tuning/audio controls.
receiver_text = receiver_text.replace(
    'if (rtty_enabled && (reconfigure || chip.tuning || chip.seeking || !audio_ready)) {',
    'if ((rtty_enabled || cw_enabled) && (reconfigure || chip.tuning || chip.seeking || !audio_ready)) {', 1)
receiver_text = receiver_text.replace(
    '    rtty_stream_active = false;\n  } else if (rtty_enabled && audio_ready && !rtty_stream_active) {',
    '    rtty_stream_active = false; cw_stream_active = false;\n  } else if ((rtty_enabled || cw_enabled) && audio_ready && !rtty_stream_active && !cw_stream_active) {', 1)
receiver_text = receiver_text.replace(
    '    mlr_rtty_init(&rtty_decoder);\n    mlr_rtty_set_reverse(&rtty_decoder, radio_model_mode(&model) == SI473X_LSB);',
    '    if (rtty_enabled) { mlr_rtty_init(&rtty_decoder); mlr_rtty_set_reverse(&rtty_decoder, radio_model_mode(&model) == SI473X_LSB); }\n    if (cw_enabled) mlr_cw_init(&cw_decoder);', 1)
receiver_text = receiver_text.replace(
    '    rtty_stream_active = true;\n  }\n  if (rtty_enabled && rtty_stream_active && audio_ready && !reconfigure && !chip.tuning && !chip.seeking) {',
    '    rtty_stream_active = rtty_enabled; cw_stream_active = cw_enabled;\n  }\n  if ((rtty_enabled || cw_enabled) && (rtty_stream_active || cw_stream_active) && audio_ready && !reconfigure && !chip.tuning && !chip.seeking) {', 1)
receiver_text = receiver_text.replace(
    '      const size_t decoded_count = mlr_rtty_process(&rtty_decoder, audio_samples, audio_count, decoded, sizeof decoded);',
    '      const size_t decoded_count = rtty_enabled ? mlr_rtty_process(&rtty_decoder, audio_samples, audio_count, decoded, sizeof decoded) : mlr_cw_process(&cw_decoder, audio_samples, audio_count, decoded, sizeof decoded);', 1)
receiver_text = receiver_text.replace(
    '        append_rtty_text(decoded, decoded_count);',
    '        if (rtty_enabled) append_rtty_text(decoded, decoded_count); else append_cw_text(decoded, decoded_count);', 1)
receiver_text = receiver_text.replace(
    'if (rtty_enabled && (reconfigure || chip.tuning || chip.seeking || !audio_ready))',
    'if ((rtty_enabled || cw_enabled) && (reconfigure || chip.tuning || chip.seeking || !audio_ready))', 1)
receiver_text = receiver_text.replace(
    '  } else if (rtty_enabled && audio_ready && !rtty_stream_active) {',
    '    cw_stream_active = false;\n  } else if ((rtty_enabled || cw_enabled) && audio_ready && !rtty_stream_active && !cw_stream_active) {', 1)
receiver_text = receiver_text.replace(
    '  if (rtty_enabled && rtty_stream_active && audio_ready && !reconfigure && !chip.tuning && !chip.seeking) {',
    '  if ((rtty_enabled || cw_enabled) && (rtty_stream_active || cw_stream_active) && audio_ready && !reconfigure && !chip.tuning && !chip.seeking) {', 1)
receiver_text = receiver_text.replace(
    '    rtty_stream_active = true;',
    '    rtty_stream_active = rtty_enabled; cw_stream_active = cw_enabled;', 1)
receiver_text = receiver_text.replace(
    '      const size_t decoded_count = mlr_rtty_process(&rtty_decoder, audio_samples, audio_count, decoded, sizeof decoded);\n      if (decoded_count) {\n        append_rtty_text(decoded, decoded_count);',
    '      const size_t decoded_count = rtty_enabled ? mlr_rtty_process(&rtty_decoder, audio_samples, audio_count, decoded, sizeof decoded) : mlr_cw_process(&cw_decoder, audio_samples, audio_count, decoded, sizeof decoded);\n      if (decoded_count) {\n        if (rtty_enabled) append_rtty_text(decoded, decoded_count); else append_cw_text(decoded, decoded_count);', 1)
# Extend the generated digital menu to expose the CW decoder.
receiver_text = receiver_text.replace(
    'case 4: case 5: case 6: case 7:\n      serial_println("Decoder non ancora disponibile in questa build.");',
    'case 4: set_cw_enabled(!cw_enabled); break;\n    case 5: case 6: case 7:\n      serial_println("Decoder non ancora disponibile in questa build.");', 1)
receiver_text = receiver_text.replace(
    'wifi_connected, bool ntp_enabled, bool rtty_enabled) {',
    'wifi_connected, bool ntp_enabled, bool rtty_enabled, bool cw_enabled) {', 1)
receiver_text = receiver_text.replace(
    'case 4: case 5: case 6: case 7: snprintf(value, sizeof value, "NON DISP."); break;',
    'case 4: snprintf(value, sizeof value, "%s", cw_enabled ? "ON" : "OFF"); break;\n      case 5: case 6: case 7: snprintf(value, sizeof value, "NON DISP."); break;', 1)
receiver_text = receiver_text.replace(
    'mlr_clock_network_ntp_enabled(), rtty_enabled, cw_enabled);',
    'mlr_clock_network_ntp_enabled(), rtty_enabled, cw_enabled);', 1)
if "mlr_cw_process(&cw_decoder" not in receiver_text:
    raise SystemExit("CW decoder consumer insertion failed")
receiver.write_text(receiver_text)



# Add the Wi-Fi/NTP service in C++: receiver.c is compiled as C and must
# never include Arduino C++ headers such as WiFi.h or Preferences.h.
receiver = upstream / "src" / "app" / "receiver.c"
receiver_text = receiver.read_text()
if '#include "services/mlr_network_clock.h"' not in receiver_text:
    receiver_text = receiver_text.replace('#include "services/device_clock.h"',
        '#include "services/device_clock.h"\n#include "services/calendar.h"\n#include "services/mlr_network_clock.h"', 1)
if "clock_command_active" not in receiver_text:
    receiver_text = receiver_text.replace(
        "static void serial_input(void) {",
        "static char clock_command[112]; static size_t clock_command_length = 0; static bool clock_command_active = false;\nstatic void clock_wifi_save(const char* args);\nstatic void clock_set_manual_utc(const char* args);\nstatic void serial_input(void) {", 1)
    receiver_text = receiver_text.replace(
        "    if (c < 0) break;\n    if (c >= '0' && c <= '4')",
        """    if (c < 0) break;
    if (clock_command_active) {
      if (c == '\\r' || c == '\\n') {
        clock_command[clock_command_length] = 0;
        if (clock_command[0] == 'W') clock_wifi_save(clock_command + 1);
        else if (clock_command[0] == 'T') clock_set_manual_utc(clock_command + 1);
        clock_command_active = false; clock_command_length = 0;
      } else if (clock_command_length + 1 < sizeof clock_command) clock_command[clock_command_length++] = (char)c;
      continue;
    }
    if (c == 'W' || c == 'T') { clock_command_active = true; clock_command[0] = (char)c; clock_command_length = 1; continue; }
    if (c >= '0' && c <= '4')""", 1)
network_c = r'''
static void clock_wifi_save(const char* args) {
  const char* comma = strchr(args, ',');
  if (!comma || comma == args || (size_t)(comma - args) > 32 || strlen(comma + 1) > 64) {
    serial_println("Clock Wi-Fi: use W<SSID>,<PASSWORD>"); return;
  }
  char ssid[33] = {0};
  memcpy(ssid, args, (size_t)(comma - args));
  if (!mlr_clock_network_save_wifi(ssid, comma + 1)) serial_println("Clock Wi-Fi: save failed");
  else serial_println("Clock Wi-Fi: saved; connecting");
}
static void clock_set_manual_utc(const char* args) {
  int year, month, day, hour, minute, second;
  char tail;
  if (sscanf(args, "%4d%2d%2d%2d%2d%2d%c", &year, &month, &day, &hour, &minute, &second, &tail) != 6 ||
      year < 2000 || year > 2099 || month < 1 || month > 12 || day < 1 || day > 31 ||
      hour < 0 || hour > 23 || minute < 0 || minute > 59 || second < 0 || second > 59) {
    serial_println("Clock: use TYYYYMMDDhhmmss (UTC)"); return;
  }
  static const uint8_t month_days[] = {31,28,31,30,31,30,31,31,30,31,30,31};
  const bool leap = (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
  if (day > month_days[month - 1] + (month == 2 && leap ? 1 : 0)) {
    serial_println("Clock: invalid calendar date"); return;
  }
  const int64_t utc = calendar_days(year, (unsigned)month, (unsigned)day) * 86400 +
                      hour * 3600 + minute * 60 + second;
  device_clock_synchronize(&device_clock, utc, TIME_SOURCE_MANUAL, hal_monotonic_ms());
  if (BOARD_HAS_RTC && !board_rtc_write(utc)) serial_println("Clock: RTC write failed");
  else serial_println("Clock: manual UTC time set");
  dirty = true;
}
'''
if "static void clock_wifi_save(const char* args) {" not in receiver_text:
    receiver_text = receiver_text.replace("static void log_line(const char* line)", network_c + "\nstatic void log_line(const char* line)", 1)
receiver_text = receiver_text.replace(
    "char clock_text[6], date_text[24];", "char clock_text[6], date_text[40];")
receiver_text = receiver_text.replace(
    'snprintf(date_text, sizeof date_text, "%04d-%02u-%02u %02u:%02u:%02u", (int)(time.year % 10000), time.month % 13u,',
    'snprintf(date_text, sizeof date_text, "%04d-%02u-%02u %02u:%02u:%02u %s", (int)(time.year % 10000), time.month % 13u,')
receiver_text = receiver_text.replace(
    'time.day % 32u, time.hour % 24u, time.minute % 60u, time.second % 60u);',
    'time.day % 32u, time.hour % 24u, time.minute % 60u, time.second % 60u, time_source_name(time.source));')
receiver_text = receiver_text.replace(
    'if (rds_clock_sync_update(&rds_clock_sync, rds_clock_time(&chip.rds), &device_clock, hal_monotonic_ms()) && BOARD_HAS_RTC)',
    'if (device_clock.source != TIME_SOURCE_NTP && rds_clock_sync_update(&rds_clock_sync, rds_clock_time(&chip.rds), &device_clock, hal_monotonic_ms()) && BOARD_HAS_RTC)')
receiver_text = receiver_text.replace(
    'if (BOARD_HAS_RTC) restore_clock();',
    'if (BOARD_HAS_RTC) restore_clock();\n  mlr_clock_network_begin();')
receiver_text = receiver_text.replace(
    '  const uint32_t now = millis();\n  if (theme_notice',
    '''  const uint32_t now = millis();
  int64_t ntp_utc; int16_t ntp_offset;
  if (mlr_clock_network_update(&ntp_utc, &ntp_offset)) {
    device_clock_set_utc_offset(&device_clock, ntp_offset);
    device_clock_synchronize(&device_clock, ntp_utc, TIME_SOURCE_NTP, hal_monotonic_ms());
    if (BOARD_HAS_RTC) board_rtc_write(ntp_utc);
    dirty = true;
  }
  if (theme_notice''', 1)
if "mlr_clock_network_update(&ntp_utc, &ntp_offset)" not in receiver_text or "clock_set_manual_utc" not in receiver_text:
    raise SystemExit("Clock/NTP integration did not apply cleanly")
receiver.write_text(receiver_text)

clock_h = upstream / "src" / "services" / "device_clock.h"
clock_text = clock_h.read_text().replace(
    "TIME_SOURCE_NONE, TIME_SOURCE_RDS, TIME_SOURCE_NTP, TIME_SOURCE_RTC",
    "TIME_SOURCE_NONE, TIME_SOURCE_RDS, TIME_SOURCE_NTP, TIME_SOURCE_RTC, TIME_SOURCE_MANUAL")
clock_h.write_text(clock_text)
clock_c = upstream / "src" / "services" / "device_clock.c"
clock_text = clock_c.read_text().replace(
    'source == TIME_SOURCE_RTC ? "RTC" : "NONE"',
    'source == TIME_SOURCE_RTC ? "RTC" : source == TIME_SOURCE_MANUAL ? "MANUAL" : "NONE"')
clock_c.write_text(clock_text)

network_h = upstream / "src" / "services" / "mlr_network_clock.h"
network_h.write_text("""#pragma once
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
void mlr_clock_network_begin(void);
bool mlr_clock_network_save_wifi(const char* ssid, const char* password);
bool mlr_clock_network_update(int64_t* utc_seconds, int16_t* utc_offset_minutes);
#ifdef __cplusplus
}
#endif
""")
network_cpp = upstream / "src" / "services" / "mlr_network_clock.cpp"
network_cpp.write_text(r'''#include "mlr_network_clock.h"
#include <Arduino.h>
#include <Preferences.h>
#include <WiFi.h>
#include <time.h>
#include <stdio.h>
#include <string.h>

static Preferences prefs;
static bool prefs_ready = false, ntp_configured = false;
static uint32_t retry_at = 0, last_sync = 0;
static char saved_ssid[33] = {0}, saved_password[65] = {0};

void mlr_clock_network_begin(void) {
  if (!prefs.begin("mlr-clock", false)) return;
  prefs_ready = true;
  prefs.getString("ssid", saved_ssid, sizeof saved_ssid);
  prefs.getString("password", saved_password, sizeof saved_password);
  if (saved_ssid[0]) {
    WiFi.mode(WIFI_STA); WiFi.setSleep(true); WiFi.begin(saved_ssid, saved_password);
    retry_at = millis() + 30000;
  }
}

bool mlr_clock_network_save_wifi(const char* ssid, const char* password) {
  if (!ssid || !password || !ssid[0] || strlen(ssid) > 32 || strlen(password) > 64) return false;
  if (!prefs_ready && !prefs.begin("mlr-clock", false)) return false;
  prefs_ready = true;
  if (!prefs.putString("ssid", ssid) || !prefs.putString("password", password)) return false;
  snprintf(saved_ssid, sizeof saved_ssid, "%s", ssid);
  snprintf(saved_password, sizeof saved_password, "%s", password);
  ntp_configured = false;
  WiFi.mode(WIFI_STA); WiFi.setSleep(true); WiFi.disconnect();
  WiFi.begin(saved_ssid, saved_password); retry_at = millis() + 30000;
  return true;
}

bool mlr_clock_network_update(int64_t* utc_seconds, int16_t* utc_offset_minutes) {
  if (!saved_ssid[0] || !utc_seconds || !utc_offset_minutes) return false;
  const uint32_t now = millis();
  if (WiFi.status() != WL_CONNECTED) {
    ntp_configured = false;
    if ((int32_t)(now - retry_at) >= 0) {
      WiFi.disconnect(); WiFi.begin(saved_ssid, saved_password); retry_at = now + 30000;
    }
    return false;
  }
  if (!ntp_configured) {
    configTzTime("CET-1CEST,M3.5.0,M10.5.0/3", "pool.ntp.org", "time.google.com");
    ntp_configured = true;
  }
  if (last_sync && now - last_sync < 60000) return false;
  const time_t utc = time(nullptr);
  if (utc < 1760000000) return false;
  struct tm local_time;
  if (!localtime_r(&utc, &local_time)) return false;
  struct tm utc_time;
  if (!gmtime_r(&utc, &utc_time)) return false;
  const time_t local_as_local = mktime(&local_time);
  const time_t utc_as_local = mktime(&utc_time);
  *utc_seconds = (int64_t)utc;
  *utc_offset_minutes = (int16_t)((local_as_local - utc_as_local) / 60);
  last_sync = now;
  return true;
}
''')
print("MLR overlay applied: C-safe manual UTC command and isolated C++ Wi-Fi/NTP service.")

# Preserve the pinned TinyRadio V5A frequency model. It explicitly supports
# SW 1.711–30 MHz and enables converted AIR 118–137 MHz on BOARD_HAS_AIR.
# Do not clamp SW to the SI4732 short-data-sheet range: the upstream firmware
# intentionally uses the chip's wider accepted tuning range, which still needs
# end-to-end verification on the physical V5A.
model = upstream / "src" / "radio" / "model.c"
model_text = model.read_text()
expected_band = '{"SW", 1711000, 30000000, 7100000, false, true, false, true}'
if expected_band not in model_text:
    raise SystemExit("Expected upstream SW range 1.711–30 MHz not found; refusing to alter band limits")

# Preserve the upstream AIR AM default of 25 kHz. The model exposes 1 kHz
# and 5 kHz as selectable steps; the native regression test verifies that
# the initial default remains 25 kHz and that the step selector reaches 1 kHz.

# Keep the upstream boundary regression test intact: it checks 30 MHz and
# the transition to the following band. Do not rewrite it to 26.1 MHz.
test_file = upstream / "test" / "native" / "model_test.c"
test_text = test_file.read_text()
if "radio_model_set_frequency(&model, 30000000);" not in test_text or "radio_model_frequency(&model) == 29999800" not in test_text:
    raise SystemExit("Expected 30 MHz native boundary test not found")

print("MLR overlay applied: SW 1.711–30 MHz preserved; V5A converted AIR 118–137 MHz preserved; DX helpers and opt-in audio FIFO added.")


# Add a dedicated encoder-driven Wi-Fi / digital-modes menu to the V5A UI.
# Unsupported decoders are displayed as unavailable, never as working toggles.
receiver = upstream / "src" / "app" / "receiver.c"
receiver_text = receiver.read_text()
ui_h = upstream / "src" / "ui" / "ui.h"
ui_header = ui_h.read_text()
menu_decl = """void ui_draw_digital_menu(ui_theme_id_t theme, uint8_t selected, bool wifi_enabled,
                          bool wifi_connected, bool ntp_enabled, bool rtty_enabled, bool cw_enabled);
"""
if "ui_draw_digital_menu" not in ui_header:
    ui_header = ui_header.replace("void ui_capture(void);", "void ui_capture(void);\n" + menu_decl)
    ui_h.write_text(ui_header)

ui_cpp = upstream / "src" / "ui" / "ui.cpp"
ui_source = ui_cpp.read_text()

# Give the first MLR test build a visible, restrained visual identity without
# changing screen geometry, controls, or the underlying receiver UI.
if "MLR V5A visual frame" not in ui_source:
    old_header = '  g.fillScreen(theme.background); g.setFont(&fonts::Font0); g.setTextSize(1);'
    new_header = old_header + """
  // MLR V5A visual frame: accent rule, framed frequency area and build tag.
  g.drawRect(4, 21, 312, 48, theme.border_subtle);
  g.fillRect(4, 21, 312, 2, theme.accent);
  g.setTextDatum(lgfx::textdatum_t::top_right);
  g.setTextColor(theme.accent, theme.background);
  g.drawString("MLR V5A", 310, 24);
  g.setTextDatum(lgfx::textdatum_t::top_left);
"""
    if old_header not in ui_source:
        raise SystemExit("Cannot find main UI header for MLR visual frame")
    ui_source = ui_source.replace(old_header, new_header, 1)
    old_frequency_color = 'g.setTextColor(failed ? theme.status_danger : view->seek_mode ? theme.active : view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.text_primary, theme.background);'
    new_frequency_color = 'g.setTextColor(failed ? theme.status_danger : view->seek_mode ? theme.active : view->field == UI_FIELD_FREQUENCY ? theme.control_focus : theme.accent, theme.background);'
    if old_frequency_color not in ui_source:
        raise SystemExit("Cannot find frequency color expression for MLR accent")
    ui_source = ui_source.replace(old_frequency_color, new_frequency_color, 1)
    if 'g.drawString("MLR V5A", 310, 24);' not in ui_source:
        raise SystemExit("MLR visual frame tag insertion failed")
    ui_cpp.write_text(ui_source)

# Keep the selected modulation and the active HF memory bank explicit on screen.
if "MLR modulation and HF bank labels" not in ui_source:
    mode_anchor = """  g.setTextDatum(lgfx::textdatum_t::middle_center);
  for (int i = 0; i < 4; ++i) {
    const auto mode = static_cast<si473x_mode_t>(i); const int x = 3 + i * 28;
    const bool selected = currentMode == mode;
    const auto style = controlStyle(theme, {radio_mode_allowed(band, mode), selected, selected && view->field == UI_FIELD_MODE, false});
    g.drawRect(x, 70, 26, 17, style.border);
    g.setTextColor(style.text, theme.background); g.drawString(si473x_mode_name(mode), x + 13, 78);
  }"""
    mode_replacement = """  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString("MODULAZIONE", 3, 59);
  g.setTextDatum(lgfx::textdatum_t::middle_center);
  for (int i = 0; i < 4; ++i) {
    const auto mode = static_cast<si473x_mode_t>(i); const int x = 3 + i * 28;
    const bool selected = currentMode == mode;
    const auto style = controlStyle(theme, {radio_mode_allowed(band, mode), selected, selected && view->field == UI_FIELD_MODE, false});
    if (selected) g.fillRect(x + 1, 71, 24, 15, theme.active);
    g.drawRect(x, 70, 26, 17, style.border);
    g.setTextColor(style.text, theme.background);
    g.drawString(si473x_mode_name(mode), x + 13, 78);
  }"""
    if mode_anchor not in ui_source:
        raise SystemExit("Cannot find modulation row for safe styling")
    ui_source = ui_source.replace(mode_anchor, mode_replacement, 1)
    if 'g.drawString("MODULAZIONE", 3, 59);' not in ui_source:
        raise SystemExit("Modulation label insertion failed")
    ui_cpp.write_text(ui_source)

# Replace the upstream 10-step display-only RSSI bar with 30 segments.
# This normalizes the SI4732's reported 0..127 dBµV range; it is deliberately
# not presented as calibrated S-units until measured RF levels are available.
if "MLR 30-segment RSSI meter" not in ui_source:
    old_meter = """  constexpr int signalLeft = 6, signalRight = rightControlX - 6, signalBarsWidth = 29;
  const int bars = stable ? constrain((signal.rssi + 5) / 6, 0, 10) : 0;
  for (int i = 0; i < 10; ++i)
    g.fillRect(signalLeft + i * 3, 95, 2, 8, i < bars ? theme.status_positive : theme.border_subtle);"""
    new_meter = """  // MLR 30-segment RSSI meter: full scale is raw SI4732 RSSI 127 dBµV.
  // This is a readable linear display, not a calibrated amateur S-meter.
  constexpr int signalLeft = 6, signalRight = rightControlX - 6, signalBarsWidth = 60;
  const int bars = stable ? constrain((static_cast<int>(signal.rssi) * 30 + 63) / 127, 0, 30) : 0;
  for (int i = 0; i < 30; ++i)
    g.fillRect(signalLeft + i * 2, 95, 1, 8, i < bars ? theme.status_positive : theme.border_subtle);"""
    if old_meter not in ui_source:
        raise SystemExit("Cannot find upstream RSSI meter; refusing an unsafe UI patch")
    ui_source = ui_source.replace(old_meter, new_meter, 1)
    if "MLR 30-segment RSSI meter" not in ui_source:
        raise SystemExit("30-segment RSSI meter patch did not apply")
    ui_cpp.write_text(ui_source)

menu_renderer = r'''
extern "C" void ui_draw_digital_menu(ui_theme_id_t theme_id, uint8_t selected,
                                      bool wifi_enabled, bool wifi_connected,
                                      bool ntp_enabled, bool rtty_enabled, bool cw_enabled) {
  const auto& theme = *ui_theme_get(theme_id);
  auto& g = board_display_device();
  g.fillScreen(theme.background);
  g.setFont(&fonts::Font0); g.setTextSize(1);
  g.setTextDatum(lgfx::textdatum_t::top_left);
  g.setTextColor(theme.accent, theme.background);
  g.drawString("DIGITALI / WIFI", 14, 9);
  g.drawFastHLine(12, 27, 296, theme.border_subtle);
  const char* labels[] = {
    "Wi-Fi", "Sincronizzazione NTP", "Configura rete / ora",
    "RTTY 45.45 baud", "CW", "PSK31", "FT8 / FT4", "NAVTEX", "Esci"
  };
  char value[48];
  for (uint8_t i = 0; i < 9; ++i) {
    const int y = 33 + i * 19;
    const bool focused = i == selected;
    const uint16_t fg = focused ? theme.control_focus : theme.text_primary;
    if (focused) {
      g.fillRect(10, y - 2, 300, 18, theme.border_subtle);
    }
    g.setTextColor(fg, focused ? theme.border_subtle : theme.background);
    g.drawString(labels[i], 17, y + 2);
    switch (i) {
      case 0: snprintf(value, sizeof value, "%s  %s", wifi_enabled ? "ON" : "OFF",
                       wifi_connected ? "CONNESSO" : wifi_enabled ? "IN ATTESA" : "SPENTO"); break;
      case 1: snprintf(value, sizeof value, "%s", ntp_enabled ? "AUTO" : "OFF"); break;
      case 2: snprintf(value, sizeof value, "SERIALE"); break;
      case 3: snprintf(value, sizeof value, "%s", rtty_enabled ? "ON" : "OFF"); break;
      case 4: snprintf(value, sizeof value, "%s", cw_enabled ? "ON" : "OFF"); break;
      case 5: case 6: case 7: snprintf(value, sizeof value, "NON DISP."); break;
      default: value[0] = 0; break;
    }
    g.setTextDatum(lgfx::textdatum_t::top_right);
    g.setTextColor((i >= 4 && i <= 7) ? theme.control_disabled : fg,
                   focused ? theme.border_subtle : theme.background);
    g.drawString(value, 301, y + 2);
    g.setTextDatum(lgfx::textdatum_t::top_left);
  }
  g.drawFastHLine(12, 207, 296, theme.border_subtle);
  g.setTextColor(theme.text_secondary, theme.background);
  g.drawString("Ruota: seleziona   Premi: conferma   Tieni: esci", 14, 218);
}
'''
if "extern \"C\" void ui_draw_digital_menu" not in ui_source:
    ui_source += "\n" + menu_renderer
    ui_cpp.write_text(ui_source)

net_h = upstream / "src" / "services" / "mlr_network_clock.h"
net_header = net_h.read_text()
if "mlr_clock_network_set_enabled" not in net_header:
    net_header = net_header.replace(
        "bool mlr_clock_network_update(int64_t* utc_seconds, int16_t* utc_offset_minutes);",
        "bool mlr_clock_network_update(int64_t* utc_seconds, int16_t* utc_offset_minutes);\n"
        "void mlr_clock_network_set_enabled(bool enabled);\n"
        "bool mlr_clock_network_enabled(void);\n"
        "bool mlr_clock_network_connected(void);\n"
        "void mlr_clock_network_set_ntp_enabled(bool enabled);\n"
        "bool mlr_clock_network_ntp_enabled(void);"
    )
    net_h.write_text(net_header)

net_cpp = upstream / "src" / "services" / "mlr_network_clock.cpp"
net_source = net_cpp.read_text()
if "static bool network_enabled" not in net_source:
    net_source = net_source.replace(
        "static bool prefs_ready = false, ntp_configured = false;",
        "static bool prefs_ready = false, ntp_configured = false;\nstatic bool network_enabled = true, ntp_enabled = true;"
    )
    net_source = net_source.replace(
        '  prefs.getString("password", saved_password, sizeof saved_password);\n  if (saved_ssid[0]) {',
        '  prefs.getString("password", saved_password, sizeof saved_password);\n  network_enabled = prefs.getBool("enabled", true);\n  ntp_enabled = prefs.getBool("ntp", true);\n  if (saved_ssid[0] && network_enabled) {'
    )
    net_source = net_source.replace(
        '  if (!prefs.putString("ssid", ssid) || !prefs.putString("password", password)) return false;',
        '  if (!prefs.putString("ssid", ssid) || !prefs.putString("password", password) || !prefs.putBool("enabled", true)) return false;\n  network_enabled = true;'
    )
    net_source = net_source.replace(
        '  if (!saved_ssid[0] || !utc_seconds || !utc_offset_minutes) return false;',
        '  if (!network_enabled || !ntp_enabled || !saved_ssid[0] || !utc_seconds || !utc_offset_minutes) return false;'
    )
    net_source += r'''

void mlr_clock_network_set_enabled(bool enabled) {
  if (!prefs_ready && prefs.begin("mlr-clock", false)) prefs_ready = true;
  network_enabled = enabled;
  if (prefs_ready) prefs.putBool("enabled", enabled);
  ntp_configured = false;
  if (!enabled) { WiFi.disconnect(true); WiFi.mode(WIFI_OFF); return; }
  if (saved_ssid[0]) { WiFi.mode(WIFI_STA); WiFi.setSleep(true); WiFi.begin(saved_ssid, saved_password); retry_at = millis() + 30000; }
}
bool mlr_clock_network_enabled(void) { return network_enabled; }
bool mlr_clock_network_connected(void) { return network_enabled && WiFi.status() == WL_CONNECTED; }
void mlr_clock_network_set_ntp_enabled(bool enabled) {
  if (!prefs_ready && prefs.begin("mlr-clock", false)) prefs_ready = true;
  ntp_enabled = enabled;
  if (prefs_ready) prefs.putBool("ntp", enabled);
  ntp_configured = false;
}
bool mlr_clock_network_ntp_enabled(void) { return ntp_enabled; }
'''
    net_cpp.write_text(net_source)

if "digital_menu_open" not in receiver_text:
    receiver_text = receiver_text.replace(
        "static bool theme_notice = false;",
        "static bool theme_notice = false;\nstatic bool digital_menu_open = false;\nstatic uint8_t digital_menu_selected = 0;"
    )

# Open the menu with a long press while MODE has focus; preserve all other long-press actions.
receiver_text = receiver_text.replace(
    "  } else if (field == UI_FIELD_MODE) set_rtty_enabled(!rtty_enabled);",
    "  } else if (field == UI_FIELD_MODE) { digital_menu_open = true; digital_menu_selected = 0; dirty = true; }"
)
# Menu actions: only Wi-Fi, NTP, and the already implemented RTTY decoder are actionable.
if "static void digital_menu_activate(void)" not in receiver_text:
    action = r'''static void digital_menu_activate(void) {
  switch (digital_menu_selected) {
    case 0: mlr_clock_network_set_enabled(!mlr_clock_network_enabled()); break;
    case 1: mlr_clock_network_set_ntp_enabled(!mlr_clock_network_ntp_enabled()); break;
    case 2:
      serial_println("Wi-Fi: invia W<SSID>,<PASSWORD> + Enter. Ora manuale UTC: TYYYYMMDDhhmmss + Enter. Non condividere la password.");
      break;
    case 3: set_rtty_enabled(!rtty_enabled); break;
    case 4: set_cw_enabled(!cw_enabled); break;
    case 5: case 6: case 7:
      serial_println("Decoder non ancora disponibile in questa build.");
      break;
    case 8: digital_menu_open = false; break;
    default: break;
  }
  dirty = true;
}
'''
    receiver_text = receiver_text.replace("static void long_press(void) {", action + "\nstatic void long_press(void) {", 1)

receiver_text = receiver_text.replace(
    "static void long_press(void) {\n",
    "static void long_press(void) {\n  if (digital_menu_open) { digital_menu_open = false; dirty = true; return; }\n",
    1
)
receiver_text = receiver_text.replace(
    "static void short_press(void) {\n",
    "static void short_press(void) {\n  if (digital_menu_open) { digital_menu_activate(); return; }\n",
    1
)
receiver_text = receiver_text.replace(
    "static void turn(int delta) {\n",
    "static void turn(int delta) {\n  if (digital_menu_open) { digital_menu_selected = (uint8_t)((digital_menu_selected + (delta > 0 ? 1 : 8)) % 9); dirty = true; return; }\n",
    1
)
# Keep the normal radio UI and its spectrum intact outside the menu.
receiver_text = receiver_text.replace(
    "if (lcd && !dirty) draw(true);",
    "if (lcd && !dirty && !digital_menu_open) draw(true);"
)
receiver_text = receiver_text.replace(
    "if (dirty && now - last_draw >= 50) { dirty = false; last_draw = now; if (lcd) draw(false); }",
    """if (dirty && now - last_draw >= 50) {
    dirty = false; last_draw = now;
    if (lcd) {
      if (digital_menu_open)
        ui_draw_digital_menu(theme, digital_menu_selected, mlr_clock_network_enabled(),
                             mlr_clock_network_connected(), mlr_clock_network_ntp_enabled(), rtty_enabled, cw_enabled);
      else draw(false);
    }
  }"""
)
if "ui_draw_digital_menu(theme, digital_menu_selected" not in receiver_text:
    raise SystemExit("Digital menu draw hook did not apply")
if "case 3: set_rtty_enabled(!rtty_enabled);" not in receiver_text:
    raise SystemExit("RTTY menu action missing")
if "digital_menu_open = true" not in receiver_text:
    raise SystemExit("Digital menu entry shortcut missing")
if 'view.ps = cw_enabled ? "CW MORSE" : rtty_enabled ? "RTTY 45.45" : rds_ps(&chip.rds);' not in receiver_text:
    raise SystemExit("Live RDS PS source missing from display")
receiver.write_text(receiver_text)

print("MLR overlay applied: encoder menu for Wi-Fi/NTP and available digital decoders.")

# The custom V5A partition table places phy_init at 0xE000. The upstream
# generic packager also writes OTA boot_app0 there; that would overwrite it.
# V5A uses one factory app slot, so remove boot_app0 from every package output.
package_script = upstream / "tools" / "package_firmware.py"
package_text = package_script.read_text()
package_text = package_text.replace(
    '        "boot_app0.bin": framework / "tools/partitions/boot_app0.bin",\n', ""
)
package_text = package_text.replace(
    '               "boot_app0.bin": 0xE000, "firmware.bin": 0x10000}',
    '               "firmware.bin": 0x10000}'
)
package_text = package_text.replace(
    'Multi-file installation (use all four files from this same package):',
    'Multi-file installation (use all three files from this same package):'
)
package_text = package_text.replace(
    '{hex(board["bootloader"])} {prefix}-bootloader.bin 0x8000 {prefix}-partitions.bin 0xe000 {prefix}-boot_app0.bin 0x10000 {prefix}-firmware.bin',
    '{hex(board["bootloader"])} {prefix}-bootloader.bin 0x8000 {prefix}-partitions.bin 0x10000 {prefix}-firmware.bin'
)
if '"boot_app0.bin": build' in package_text or '"boot_app0.bin": 0xE000' in package_text:
    raise SystemExit("V5A package patch failed to remove boot_app0")
if '"firmware.bin": 0x10000' not in package_text:
    raise SystemExit("V5A firmware offset missing after package patch")
package_script.write_text(package_text)


# Final fail-closed check: the generated human instructions must use the same
# three-payload layout as the binaries. The upstream template uses single
# quotes in its f-string, so patch the literal payload fragment independently.
package_text = package_script.read_text()
package_text = package_text.replace(
    "Multi-file installation (use all four files from this same package):",
    "Multi-file installation (use all three files from this same package):"
)
package_text = package_text.replace(
    "0xe000 {prefix}-boot_app0.bin ",
    ""
)
if "boot_app0.bin" in package_text or "all four files" in package_text or "0xe000" in package_text:
    raise SystemExit("V5A package instructions still contain obsolete OTA boot_app0/0xE000 entry")
if "all three files" not in package_text:
    raise SystemExit("V5A package instructions do not describe the three-file layout")
package_script.write_text(package_text)


# Add an isolated, receive-only VHF frequency-conversion planner.
# It computes the low-side Si5351 LO for the existing 10.7 MHz IF concept;
# it does not touch the live radio tuning path until hardware is validated.
vhf_app = upstream / "src" / "app"
shutil.copy2(root / "mlr" / "mlr_vhf_converter.h", vhf_app / "mlr_vhf_converter.h")
shutil.copy2(root / "mlr" / "mlr_vhf_converter.c", vhf_app / "mlr_vhf_converter.c")
shutil.copy2(root / "test" / "native" / "vhf_converter_test.c", upstream / "test" / "native" / "vhf_converter_test.c")
vhf_tests = native_tests.read_text()
vhf_test_command = "run vhf_converter test/native/vhf_converter_test.c src/app/mlr_vhf_converter.c"
if vhf_test_command not in vhf_tests:
    vhf_tests += chr(10) + vhf_test_command + chr(10)
    native_tests.write_text(vhf_tests)


# Extend the existing Si5351 CLK0 driver with a validated VHF divider plan.
# Keep the original AIR frequencies on MS0 /6; use MS0 /12 only for the
# 70-80 MHz conversion LO range. Both keep PLLA inside its 600-900 MHz spec.
clock_driver = upstream / "src" / "drivers" / "si5351" / "si5351.c"
clock_text = clock_driver.read_text()
clock_start = clock_text.find("bool si5351_set_clk0(")
clock_end = clock_text.find("\nbool si5351_disable_clk0", clock_start)
if clock_start < 0 or clock_end < 0:
    raise SystemExit("Cannot locate Si5351 CLK0 driver; refusing partial VHF clock patch")
clock_function = r'''bool si5351_set_clk0(const si5351_t* chip, uint32_t hz) {
  uint32_t divider;
  if (hz >= 59300000UL && hz <= 69300000UL) divider = 12; // 70-80 MHz RF -> 10.7 MHz IF.
  else if (hz >= 107300000UL && hz <= 135300000UL) divider = 6; // Original AIR plus 144-146 MHz.
  else return false;

  const uint64_t pll = (uint64_t)hz * divider;
  if (pll < 600000000ULL || pll > 900000000ULL) return false;
  uint32_t a = (uint32_t)(pll / CRYSTAL_HZ), c = 1000000;
  uint32_t b = (uint32_t)(((pll % CRYSTAL_HZ) * c + CRYSTAL_HZ / 2) / CRYSTAL_HZ);
  if (b >= c) { ++a; b = 0; }
  if (a < 24 || a > 36) return false; // 25 MHz crystal; PLLA must be 600-900 MHz.
  const uint32_t f = (uint32_t)((uint64_t)128 * b / c);
  const uint32_t p1 = 128 * a + f - 512, p2 = 128 * b - c * f;
  const uint8_t pll_registers[] = {(uint8_t)(c >> 8), (uint8_t)c, (uint8_t)(p1 >> 16), (uint8_t)(p1 >> 8), (uint8_t)p1,
                                   (uint8_t)(((c >> 12) & 0xF0) | ((p2 >> 16) & 0x0F)), (uint8_t)(p2 >> 8), (uint8_t)p2};
  const uint32_t ms_p1 = 128 * divider - 512;
  const uint8_t ms[] = {0, 1, (uint8_t)(ms_p1 >> 16), (uint8_t)(ms_p1 >> 8), (uint8_t)ms_p1, 0, 0, 0};
  /* Integer mode is limited to /4, /6 and /8. Encode /12.0 in fractional mode. */
  const uint8_t clk0_control = divider == 12 ? 0x0F : 0x4F;
  uint8_t enable, status;
  if (!si5351_read(chip, REG_OUTPUT_ENABLE, &enable, 1)) return false;
  // Disable CLK0 while reprogramming; 10 pF load; MS0 from PLLA, 8 mA.
  if (!write_byte(chip, REG_OUTPUT_ENABLE, enable | 1) || !write_byte(chip, REG_CRYSTAL_LOAD, 0x92) ||
      !si5351_write(chip, REG_PLLA, pll_registers, sizeof pll_registers) || !si5351_write(chip, REG_MS0, ms, sizeof ms) ||
      !write_byte(chip, REG_CLK0_CONTROL, clk0_control)) return false;
  const uint8_t reset_plla = 0x20;
  if (!write_raw(chip, REG_PLL_RESET, &reset_plla, 1)) return false;
  const uint32_t started = millis();
  do {
    delay(1);
    if (!si5351_read(chip, REG_STATUS, &status, 1)) return false;
    if (!(status & (STATUS_SYS_INIT | STATUS_LOL_A))) return write_byte(chip, REG_OUTPUT_ENABLE, enable & ~1);
  } while (millis() - started < 300);
  return false;
}'''
clock_text = clock_text[:clock_start] + clock_function + clock_text[clock_end:]
clock_driver.write_text(clock_text)

clock_header = upstream / "src" / "drivers" / "si5351" / "si5351.h"
header_text = clock_header.read_text()
header_text = header_text.replace(
    '// Drives CLK0 at hz (about 100-150 MHz) from PLLA with an integer MS0 = 6,\n// waiting up to 300 ms for PLLA to lock. CLK1/PLLB are left running.',
    '// Drives CLK0 for the V5A converter: 59.3-69.3 MHz uses MS0 = 12.0 in fractional mode;\n// 107.3-135.3 MHz uses MS0 = 6. PLLA is kept at 600-900 MHz; waits up to\n// 300 ms for lock. CLK1/PLLB are left running.'
)
clock_header.write_text(header_text)

# Strengthen the native fake-clock test: PLLA and PLLB lock bits are independent,
# and both supported divider ratios plus invalid requests are checked.
clock_test = upstream / "test" / "native" / "si5351_test.c"
clock_test_text = clock_test.read_text()
clock_test_text = clock_test_text.replace(
    'bool reset_pllb; bool locked;',
    'bool reset_pllb; bool locked_a, locked_b;'
)
clock_test_text = clock_test_text.replace(
    'data[i] = reg == 0 ? (chip->locked ? 0 : 0x40) : chip->registers[reg];',
    'data[i] = reg == 0 ? (uint8_t)((chip->locked_a ? 0 : 0x20) | (chip->locked_b ? 0 : 0x40)) : chip->registers[reg];'
)
clock_test_text = clock_test_text.replace(
    'fake.registers[3] = 0xff; fake.registers[15] = 0x0c; fake.registers[149] = 0x80; fake.locked = true;',
    'fake.registers[3] = 0xff; fake.registers[15] = 0x0c; fake.registers[149] = 0x80; fake.locked_a = true; fake.locked_b = true;'
)
clock_test_text = clock_test_text.replace(
    '  assert(!si5351_start_clk1_32768(&chip) && fake.registers[3] == 0xff);\n  puts("Si5351 32.768 kHz reference: PLLB, MS1, output enable and lock check passed");',
    '''  fake.locked_a = true;
  assert(!si5351_start_clk1_32768(&chip) && fake.registers[3] == 0xff);

  // Low VHF LO uses PLLA 711.6 MHz and MS0 ratio 12.0 in fractional mode.
  memset(&fake, 0, sizeof fake); fake.registers[3] = 0xff;
  fake.locked_a = true; fake.locked_b = true;
  assert(si5351_set_clk0(&chip, 59300000UL));
  const uint8_t ms12[] = {0, 1, 0, 4, 0, 0, 0, 0};
  const uint8_t pll_7116[] = {0x42, 0x40, 0, 0x0c, 0x3b, 0xf5, 0xfb, 0x40};
  assert(!memcmp(fake.registers + 42, ms12, sizeof ms12));
  assert(!memcmp(fake.registers + 26, pll_7116, sizeof pll_7116));
  assert(fake.registers[16] == 0x0f && fake.registers[3] == 0xfe);

  // Upper VHF and the original AIR LO both retain integer MS0 /6.
  memset(&fake, 0, sizeof fake); fake.registers[3] = 0xff;
  fake.locked_a = true; fake.locked_b = true;
  assert(si5351_set_clk0(&chip, 135300000UL));
  const uint8_t ms6[] = {0, 1, 0, 1, 0, 0, 0, 0};
  const uint8_t pll_8118[] = {0x42, 0x40, 0, 0x0e, 0x3c, 0xf6, 0x59, 0x00};
  assert(!memcmp(fake.registers + 42, ms6, sizeof ms6));
  assert(!memcmp(fake.registers + 26, pll_8118, sizeof pll_8118));
  memset(&fake, 0, sizeof fake); fake.registers[3] = 0xff;
  fake.locked_a = true; fake.locked_b = true;
  assert(si5351_set_clk0(&chip, 107300000UL));
  assert(!memcmp(fake.registers + 42, ms6, sizeof ms6));

  // Reject out-of-plan LO values before touching the I2C register file.
  uint8_t before[256]; memcpy(before, fake.registers, sizeof before);
  assert(!si5351_set_clk0(&chip, 59300000UL - 1));
  assert(!si5351_set_clk0(&chip, 69300000UL + 1));
  assert(!si5351_set_clk0(&chip, 107299999UL));
  assert(!si5351_set_clk0(&chip, 135300001UL));
  assert(!memcmp(before, fake.registers, sizeof before));

  // A PLLA unlock must not enable CLK0.
  memset(&fake, 0, sizeof fake); fake.registers[3] = 0xff;
  fake.locked_b = true;
  assert(!si5351_set_clk0(&chip, 59300000UL) && fake.registers[3] == 0xff);
  puts("Si5351: reference clock, PLLA lock, VHF /12 fractional, AIR/VHF /6 integer and range guards passed");'''
)
if "const uint8_t ms12[]" not in clock_test_text or "locked_a" not in clock_test_text or "fake.locked =" in clock_test_text:
    raise SystemExit("Si5351 native regression test patch did not apply")
clock_test.write_text(clock_test_text)

print("MLR VHF clock patch applied: tested Si5351 CLK0 /12 and /6 plans; original AIR divider remains /6.")
