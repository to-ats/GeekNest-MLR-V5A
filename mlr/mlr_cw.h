#pragma once
#include <stddef.h>
#include <stdint.h>

typedef struct {
  int16_t window[160];
  size_t write_pos;
  size_t filled;
  uint32_t samples_seen;
  uint16_t mark_frames;
  uint16_t gap_frames;
  uint8_t mark_active;
  uint8_t dit_frames;
  char symbol[8];
  uint8_t symbol_len;
  uint8_t letter_emitted;
} mlr_cw_t;

void mlr_cw_init(mlr_cw_t* decoder);
/* Decode a keyed CW audio tone near 700 Hz from 16 kHz unsigned 12-bit ADC samples. */
size_t mlr_cw_process(mlr_cw_t* decoder, const uint16_t* samples, size_t count,
                      char* output, size_t capacity);
