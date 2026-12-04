#include "app/mlr_audio_ring.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
  mlr_audio_ring_t ring;
  uint16_t in[MLR_AUDIO_RING_CAPACITY + 4], out[16];
  mlr_audio_ring_init(&ring);
  assert(mlr_audio_ring_available(&ring) == 0);
  assert(mlr_audio_ring_push(&ring, in, 1) == 0);
  mlr_audio_ring_enable(&ring, true);
  for (size_t i = 0; i < sizeof in / sizeof in[0]; ++i) in[i] = (uint16_t)i;
  assert(mlr_audio_ring_push(&ring, in, MLR_AUDIO_RING_CAPACITY + 4) == MLR_AUDIO_RING_CAPACITY + 4);
  assert(mlr_audio_ring_overruns(&ring) == 4);
  assert(mlr_audio_ring_available(&ring) == MLR_AUDIO_RING_CAPACITY);
  assert(mlr_audio_ring_read(&ring, out, 4) == 4);
  for (int i = 0; i < 4; ++i) assert(out[i] == (uint16_t)(i + 4));
  assert(mlr_audio_ring_available(&ring) == MLR_AUDIO_RING_CAPACITY - 4);
  mlr_audio_ring_enable(&ring, false);
  assert(mlr_audio_ring_available(&ring) == 0);
  assert(mlr_audio_ring_read(&ring, out, 4) == 0);
  puts("audio ring tests passed");
  return 0;
}
