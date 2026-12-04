#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
  uint32_t count;
  uint16_t mean;
  uint16_t peak;
  uint16_t rms;
  uint32_t clipped;
} mlr_audio_metrics_t;

/* Analyze unsigned 12-bit ESP32 ADC samples (0..4095).
   RMS and peak are measured around the block's DC mean.
   Samples near either ADC rail are counted as clipped. */
bool mlr_audio_metrics_calculate(const uint16_t* samples, size_t count,
                                 mlr_audio_metrics_t* result);
