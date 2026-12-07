#include "mlr_cw.h"
#include <stdbool.h>
#include <string.h>

enum { CW_FRAME = 160, CW_INITIAL_DIT_FRAMES = 10 };

static float tone_power(const int16_t* samples) {
  const float coefficient = 1.92491047f; /* 2*cos(2*pi*700/16000) */
  float s1 = 0.0f, s2 = 0.0f, mean = 0.0f;
  for (size_t i = 0; i < CW_FRAME; ++i) mean += samples[i];
  mean /= (float)CW_FRAME;
  for (size_t i = 0; i < CW_FRAME; ++i) {
    const float s0 = ((float)samples[i] - mean) + coefficient * s1 - s2;
    s2 = s1; s1 = s0;
  }
  return s1 * s1 + s2 * s2 - coefficient * s1 * s2;
}

static char morse_decode(const char* code, size_t length) {
  static const struct { const char* code; char value; } table[] = {
    {".-", 'A'}, {"-...", 'B'}, {"-.-.", 'C'}, {"-..", 'D'}, {".", 'E'},
    {"..-.", 'F'}, {"--.", 'G'}, {"....", 'H'}, {"..", 'I'}, {".---", 'J'},
    {"-.-", 'K'}, {".-..", 'L'}, {"--", 'M'}, {"-.", 'N'}, {"---", 'O'},
    {".--.", 'P'}, {"--.-", 'Q'}, {".-.", 'R'}, {"...", 'S'}, {"-", 'T'},
    {"..-", 'U'}, {"...-", 'V'}, {".--", 'W'}, {"-..-", 'X'}, {"-.--", 'Y'},
    {"--..", 'Z'}, {"-----", '0'}, {".----", '1'}, {"..---", '2'},
    {"...--", '3'}, {"....-", '4'}, {".....", '5'}, {"-....", '6'},
    {"--...", '7'}, {"---..", '8'}, {"----.", '9'}, {"..--..", '?'},
    {".-.-.-", '.'}, {"--..--", ','}, {"-.-.--", '!'}, {"-....-", '-'},
    {".-.-.", '+'}, {"-..-.", '/'} 
  };
  for (size_t i = 0; i < sizeof table / sizeof table[0]; ++i)
    if (strlen(table[i].code) == length && memcmp(table[i].code, code, length) == 0)
      return table[i].value;
  return '?';
}

void mlr_cw_init(mlr_cw_t* d) {
  if (d) {
    memset(d, 0, sizeof *d);
    d->dit_frames = CW_INITIAL_DIT_FRAMES;
  }
}

static void emit_letter(mlr_cw_t* d, char* out, size_t cap, size_t* used) {
  if (!d->symbol_len || *used >= cap) return;
  out[(*used)++] = morse_decode(d->symbol, d->symbol_len);
  d->symbol_len = 0;
  d->letter_emitted = 1;
}

size_t mlr_cw_process(mlr_cw_t* d, const uint16_t* samples, size_t count,
                      char* output, size_t capacity) {
  if (!d || (!samples && count) || (!output && capacity)) return 0;
  size_t produced = 0;
  for (size_t i = 0; i < count; ++i) {
    d->window[d->write_pos] = (int16_t)((int)(samples[i] & 0x0FFFu) - 2048);
    d->write_pos = (d->write_pos + 1u) % CW_FRAME;
    if (d->filled < CW_FRAME) ++d->filled;
    ++d->samples_seen;
    if (d->filled < CW_FRAME || d->samples_seen % CW_FRAME) continue;

    int16_t ordered[CW_FRAME];
    for (size_t k = 0; k < CW_FRAME; ++k)
      ordered[k] = d->window[(d->write_pos + k) % CW_FRAME];
    const bool tone = tone_power(ordered) > 100000000.0f;
    if (tone) {
      if (!d->mark_active) {
        if (d->gap_frames >= (uint16_t)(d->dit_frames * 3u))
          emit_letter(d, output, capacity, &produced);
        if (d->gap_frames >= (uint16_t)(d->dit_frames * 7u) &&
            d->letter_emitted && produced < capacity)
          output[produced++] = ' ';
        d->gap_frames = 0;
        d->mark_frames = 0;
        d->mark_active = 1;
        d->letter_emitted = 0;
      }
      if (d->mark_frames < 1000) ++d->mark_frames;
    } else {
      if (d->mark_active) {
        const uint16_t duration = d->mark_frames;
        if (duration > 0) {
          if (duration <= (uint16_t)(d->dit_frames * 2u)) {
            d->symbol[d->symbol_len < sizeof d->symbol - 1 ? d->symbol_len++ : sizeof d->symbol - 1] = '.';
            d->dit_frames = (uint8_t)((d->dit_frames * 3u + duration + 2u) / 4u);
          } else {
            if (d->symbol_len < sizeof d->symbol - 1) d->symbol[d->symbol_len++] = '-';
            const uint16_t estimate = (uint16_t)((duration + 1u) / 3u);
            if (estimate >= 3 && estimate <= 40)
              d->dit_frames = (uint8_t)((d->dit_frames * 3u + estimate + 2u) / 4u);
          }
        }
        d->mark_active = 0;
        d->mark_frames = 0;
        d->gap_frames = 1; /* Count the first silent frame at the transition. */
      } else if (d->gap_frames < 1000) {
        ++d->gap_frames;
        if (d->gap_frames == (uint16_t)(d->dit_frames * 3u))
          emit_letter(d, output, capacity, &produced);
        if (d->gap_frames == (uint16_t)(d->dit_frames * 7u) &&
            d->letter_emitted && produced < capacity) {
          output[produced++] = ' ';
          d->letter_emitted = 0;
        }
      }
    }
  }
  return produced;
}
