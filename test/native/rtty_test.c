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
static size_t emit_bit(uint16_t* out, size_t pos, int bit, float* phase) {
  return emit_tone(out, pos, BIT_SAMPLES, bit ? 2125.0f : 2295.0f, phase);
}
static size_t emit_code(uint16_t* out, size_t pos, uint8_t code, float* phase) {
  pos = emit_bit(out, pos, 0, phase); // start bit: space
  for (int i = 0; i < 5; ++i) pos = emit_bit(out, pos, (code >> i) & 1, phase);
  return emit_tone(out, pos, BIT_SAMPLES * 2, 2125.0f, phase); // mark stop and idle
}
int main(void) {
  uint16_t samples[16000];
  size_t used = emit_tone(samples, 0, 1600, 2125.0f, &(float){0});
  float phase = 0.0f;
  used = emit_tone(samples, 0, 1600, 2125.0f, &phase);
  used = emit_code(samples, used, 1, &phase);  // E
  used = emit_code(samples, used, 27, &phase); // figures shift
  used = emit_code(samples, used, 23, &phase); // 1
  used = emit_code(samples, used, 31, &phase); // letters shift
  used = emit_code(samples, used, 3, &phase);  // A

  mlr_rtty_t decoder;
  mlr_rtty_init(&decoder);
  char output[16] = {0};
  size_t decoded = 0;
  for (size_t i = 0; i < used; i += 256) {
    const size_t count = used - i < 256 ? used - i : 256;
    decoded += mlr_rtty_process(&decoder, samples + i, count, output + decoded, sizeof output - decoded);
  }
  assert(decoded == 3);
  assert(memcmp(output, "E1A", 3) == 0);
  assert(decoder.framing_errors == 0);
  puts("RTTY 45.45-baud ITA2 synthetic mark/space and FIGS/LTRS tests passed");
  return 0;
}
