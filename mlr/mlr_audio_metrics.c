#include "mlr_audio_metrics.h"

static uint32_t integer_sqrt(uint64_t value) {
  uint64_t bit = (uint64_t)1 << 62;
  uint64_t root = 0;
  while (bit > value) bit >>= 2;
  while (bit) {
    if (value >= root + bit) {
      value -= root + bit;
      root = (root >> 1) + bit;
    } else {
      root >>= 1;
    }
    bit >>= 2;
  }
  return (uint32_t)root;
}

bool mlr_audio_metrics_calculate(const uint16_t* samples, size_t count,
                                 mlr_audio_metrics_t* result) {
  if (!samples || !count || !result) return false;

  uint64_t sum = 0;
  uint32_t clipped = 0;
  for (size_t i = 0; i < count; ++i) {
    const uint16_t value = samples[i] & 0x0FFFu;
    sum += value;
    if (value <= 15u || value >= 4080u) ++clipped;
  }

  const uint32_t mean = (uint32_t)(sum / count);
  uint64_t squares = 0;
  uint32_t peak = 0;
  for (size_t i = 0; i < count; ++i) {
    const int32_t centered = (int32_t)(samples[i] & 0x0FFFu) - (int32_t)mean;
    const uint32_t magnitude = (uint32_t)(centered < 0 ? -centered : centered);
    if (magnitude > peak) peak = magnitude;
    squares += (uint64_t)magnitude * magnitude;
  }

  result->count = (uint32_t)count;
  result->mean = (uint16_t)mean;
  result->peak = (uint16_t)peak;
  result->rms = (uint16_t)integer_sqrt(squares / count);
  result->clipped = clipped;
  return true;
}
