#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Single-producer/single-consumer audio FIFO. Caller provides synchronization
   when producer and consumer run concurrently. Capacity is a power of two. */
enum { MLR_AUDIO_RING_CAPACITY = 4096 };
typedef struct {
  uint16_t samples[MLR_AUDIO_RING_CAPACITY];
  uint32_t read_index;
  uint32_t write_index;
  uint32_t overruns;
  bool enabled;
} mlr_audio_ring_t;

void mlr_audio_ring_init(mlr_audio_ring_t* ring);
void mlr_audio_ring_enable(mlr_audio_ring_t* ring, bool enabled);
size_t mlr_audio_ring_push(mlr_audio_ring_t* ring, const uint16_t* samples, size_t count);
size_t mlr_audio_ring_read(mlr_audio_ring_t* ring, uint16_t* samples, size_t capacity);
size_t mlr_audio_ring_available(const mlr_audio_ring_t* ring);
uint32_t mlr_audio_ring_overruns(const mlr_audio_ring_t* ring);
