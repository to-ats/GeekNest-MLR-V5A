#pragma once
#include <stdint.h>

/* Wrap a signed encoder delta across a finite menu without losing detents. */
static inline uint8_t mlr_menu_next(uint8_t selected, int delta, uint8_t count) {
  if (!count) return selected;
  const int step = delta % (int)count;
  int next = ((int)selected + step) % (int)count;
  if (next < 0) next += count;
  return (uint8_t)next;
}
