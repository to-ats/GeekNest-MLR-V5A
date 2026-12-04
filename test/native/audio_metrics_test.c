#include "app/mlr_audio_metrics.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
  mlr_audio_metrics_t m = {0};
  uint16_t silence[8] = {2048,2048,2048,2048,2048,2048,2048,2048};
  assert(mlr_audio_metrics_calculate(silence, 8, &m));
  assert(m.count == 8 && m.mean == 2048 && m.peak == 0 && m.rms == 0 && m.clipped == 0);

  uint16_t tone[4] = {1948,2148,1948,2148};
  assert(mlr_audio_metrics_calculate(tone, 4, &m));
  assert(m.mean == 2048 && m.peak == 100 && m.rms == 100);

  uint16_t rails[4] = {0, 2048, 4095, 2048};
  assert(mlr_audio_metrics_calculate(rails, 4, &m));
  assert(m.clipped == 2);
  assert(!mlr_audio_metrics_calculate(NULL, 4, &m));
  assert(!mlr_audio_metrics_calculate(tone, 0, &m));
  assert(!mlr_audio_metrics_calculate(tone, 4, NULL));

  puts("audio metrics tests passed");
  return 0;
}
