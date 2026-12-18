#include "mlr_rtty.h"
#include <string.h>

enum { RTTY_IDLE = 0, RTTY_DATA = 1, RTTY_STOP = 2, RTTY_WINDOW = 160, RTTY_HOP = 80, RTTY_BIT_SAMPLES = 352 };

static float goertzel(const int16_t* samples, float coefficient) {
  float s1 = 0.0f, s2 = 0.0f, mean = 0.0f;
  for (size_t i = 0; i < RTTY_WINDOW; ++i) mean += samples[i];
  mean /= (float)RTTY_WINDOW;
  for (size_t i = 0; i < RTTY_WINDOW; ++i) {
    const float s0 = ((float)samples[i] - mean) + coefficient * s1 - s2;
    s2 = s1; s1 = s0;
  }
  return s1 * s1 + s2 * s2 - coefficient * s1 * s2;
}

static char baudot(uint8_t code, bool* figures) {
  static const char letters[32] = {
    0, 'E', '\n', 'A', ' ', 'S', 'I', 'U', '\r', 'D', 'R', 'J', 'N', 'F', 'C', 'K',
    'T', 'Z', 'L', 'W', 'H', 'Y', 'P', 'Q', 'O', 'B', 'G', 0, 'M', 'X', 'V', 0
  };
  static const char figures_table[32] = {
    0, '3', '\n', '-', ' ', '\'', '8', '7', '\r', '$', '4', '\'', ',', '!', ':', '(',
    '5', '"', ')', '2', '#', '6', '0', '1', '9', '?', '&', 0, '.', '/', ';', 0
  };
  code &= 31;
  if (code == 27) { *figures = true; return 0; }
  if (code == 31) { *figures = false; return 0; }
  return (*figures ? figures_table : letters)[code];
}

void mlr_rtty_init(mlr_rtty_t* decoder) {
  if (!decoder) return;
  memset(decoder, 0, sizeof *decoder);
  decoder->last_tone = 1; // mark idle
}

void mlr_rtty_set_reverse(mlr_rtty_t* decoder, bool reverse) {
  if (decoder) {
    decoder->reverse = reverse;
    decoder->last_tone = 1; // logical mark idle after polarity normalization
  }
}

static uint8_t classify(const int16_t* window) {
  /* 2*cos(2*pi*f/Fs), precomputed for 2125 Hz mark and 2295 Hz space. */
  const float mark = goertzel(window, 1.34311791f);
  const float space = goertzel(window, 1.24126944f);
  if (mark + space < 1000000.0f) return 0;
  if (space > mark * 1.12f) return 2;
  if (mark > space * 1.12f) return 1;
  return 0;
}

size_t mlr_rtty_process(mlr_rtty_t* d, const uint16_t* samples, size_t count, char* output, size_t capacity) {
  if (!d || (!samples && count) || (!output && capacity)) return 0;
  size_t produced = 0;
  for (size_t n = 0; n < count; ++n) {
    d->window[d->write_pos] = (int16_t)((int)samples[n] - 2048);
    d->write_pos = (d->write_pos + 1) % RTTY_WINDOW;
    if (d->filled < RTTY_WINDOW) ++d->filled;
    ++d->samples_seen;
    if (d->filled < RTTY_WINDOW || d->samples_seen % RTTY_HOP) continue;

    int16_t ordered[RTTY_WINDOW];
    for (size_t i = 0; i < RTTY_WINDOW; ++i)
      ordered[i] = d->window[(d->write_pos + i) % RTTY_WINDOW];
    uint8_t tone = classify(ordered);
    if (d->reverse && tone) tone = tone == 1 ? 2 : 1;
    const uint32_t center = d->samples_seen - RTTY_WINDOW / 2;

    if (d->state == RTTY_IDLE) {
      if (tone == 2 && d->last_tone == 1) {
        d->state = RTTY_DATA;
        d->data = 0;
        d->data_bits = 0;
        /* The first fully-space window trails the actual edge by half a window. */
        d->next_bit_sample = center - RTTY_WINDOW / 2u + (RTTY_BIT_SAMPLES * 3u) / 2u;
      }
    } else if (center >= d->next_bit_sample) {
      const uint8_t bit_tone = tone ? tone : d->last_tone;
      if (d->state == RTTY_DATA) {
        if (bit_tone == 1) d->data |= (uint8_t)(1u << d->data_bits); // ITA2 mark = binary one
        ++d->data_bits;
        d->next_bit_sample += RTTY_BIT_SAMPLES;
        if (d->data_bits == 5) d->state = RTTY_STOP;
      } else {
        if (bit_tone == 1) {
          const char c = baudot(d->data, &d->figures);
          if (c && produced < capacity) output[produced++] = c;
        } else ++d->framing_errors;
        d->state = RTTY_IDLE;
      }
    }
    if (tone) d->last_tone = tone;
  }
  return produced;
}
