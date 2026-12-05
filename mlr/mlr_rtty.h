#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
  int16_t window[160];
  size_t write_pos;
  size_t filled;
  uint32_t samples_seen;
  uint32_t next_bit_sample;
  uint8_t data;
  uint8_t data_bits;
  uint8_t state;
  uint8_t last_tone;
  bool figures;
  bool reverse;
  uint32_t framing_errors;
} mlr_rtty_t;

void mlr_rtty_init(mlr_rtty_t* decoder);
void mlr_rtty_set_reverse(mlr_rtty_t* decoder, bool reverse);
/* Decode 45.45-baud, 170-Hz-shift ITA2 RTTY from 16 kHz unsigned 12-bit ADC audio. */
size_t mlr_rtty_process(mlr_rtty_t* decoder, const uint16_t* samples, size_t count, char* output, size_t capacity);
