#include "mlr_audio_ring.h"
#include <string.h>

#define RING_MASK (MLR_AUDIO_RING_CAPACITY - 1u)

void mlr_audio_ring_init(mlr_audio_ring_t* ring) {
  if (ring) memset(ring, 0, sizeof *ring);
}

void mlr_audio_ring_enable(mlr_audio_ring_t* ring, bool enabled) {
  if (!ring) return;
  ring->read_index = ring->write_index = 0;
  ring->overruns = 0;
  ring->enabled = enabled;
}

size_t mlr_audio_ring_available(const mlr_audio_ring_t* ring) {
  if (!ring || !ring->enabled) return 0;
  return (size_t)(ring->write_index - ring->read_index);
}

uint32_t mlr_audio_ring_overruns(const mlr_audio_ring_t* ring) {
  return ring ? ring->overruns : 0;
}

size_t mlr_audio_ring_push(mlr_audio_ring_t* ring, const uint16_t* samples, size_t count) {
  if (!ring || !samples || !ring->enabled) return 0;
  for (size_t i = 0; i < count; ++i) {
    if ((uint32_t)(ring->write_index - ring->read_index) >= MLR_AUDIO_RING_CAPACITY) {
      ++ring->read_index; /* Keep the newest audio; caller can detect the gap. */
      ++ring->overruns;
    }
    ring->samples[ring->write_index & RING_MASK] = samples[i];
    ++ring->write_index;
  }
  return count;
}

size_t mlr_audio_ring_read(mlr_audio_ring_t* ring, uint16_t* samples, size_t capacity) {
  if (!ring || !samples || !capacity || !ring->enabled) return 0;
  size_t count = mlr_audio_ring_available(ring);
  if (count > capacity) count = capacity;
  for (size_t i = 0; i < count; ++i) {
    samples[i] = ring->samples[ring->read_index & RING_MASK];
    ++ring->read_index;
  }
  return count;
}
