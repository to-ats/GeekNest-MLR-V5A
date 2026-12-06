#include "app/mlr_rtty.h"
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { RATE = 16000, BIT_SAMPLES = 352 };
static size_t emit_tone(uint16_t* out, size_t pos, size_t count, float hz, float* phase) {
  for (size_t i = 0; i < count; ++i) {
    out[pos + i] = (uint16_t)(2048 + 900 * sinf(*phase));
    *phase += 6.28318530718f * hz / RATE;
    if (*phase > 6.28318530718f) *phase -= 6.28318530718f;
  }
  return pos + count;
}
static size_t emit_bit(uint16_t* out, size_t pos, int bit, bool reverse, float* phase) {
  const float hz = (bit != (int)reverse) ? 2125.0f : 2295.0f;
  return emit_tone(out, pos, BIT_SAMPLES, hz, phase);
}
static size_t emit_code(uint16_t* out, size_t pos, uint8_t code, bool reverse, float* phase) {
  pos = emit_bit(out, pos, 0, reverse, phase);
  for (int i = 0; i < 5; ++i) pos = emit_bit(out, pos, (code >> i) & 1, reverse, phase);
  return emit_tone(out, pos, BIT_SAMPLES * 2, reverse ? 2295.0f : 2125.0f, phase);
}
static void check_stream(bool reverse) {
  uint16_t samples[16000];
  float phase = 0.0f;
  size_t used = emit_tone(samples, 0, 1600, reverse ? 2295.0f : 2125.0f, &phase);
  used = emit_code(samples, used, 1, reverse, &phase);  // E
  used = emit_code(samples, used, 27, reverse, &phase); // figures shift
  used = emit_code(samples, used, 23, reverse, &phase); // 1
  used = emit_code(samples, used, 31, reverse, &phase); // letters shift
  used = emit_code(samples, used, 3, reverse, &phase);  // A

  mlr_rtty_t decoder;
  mlr_rtty_init(&decoder);
  mlr_rtty_set_reverse(&decoder, reverse);
  char output[16] = {0};
  size_t decoded = 0;
  for (size_t i = 0; i < used; i += 256) {
    const size_t count = used - i < 256 ? used - i : 256;
    decoded += mlr_rtty_process(&decoder, samples + i, count, output + decoded, sizeof output - decoded);
  }
  assert(decoded == 3);
  assert(memcmp(output, "E1A", 3) == 0);
  assert(decoder.framing_errors == 0);
}
int main(void) {
  check_stream(false);
  check_stream(true);
  puts("RTTY 45.45-baud ITA2 normal/reverse mark-space and FIGS/LTRS tests passed");
  return 0;
}
