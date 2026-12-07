#pragma once
#include <stdint.h>

/* External-antenna policy for V5A:
 * - LW, MW, SW, HF and FM use the external LNA antenna path.
 * - AIR uses the dedicated SA602 mixer path and its antenna/LNA route.
 * The internal ferrite/direct path is intentionally not selected.
 * The board layer controls RF switch selection and LNA/mixer power together. */
enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };

static inline enum route route_for(uint32_t rf_hz) {
  return rf_hz >= 110000000UL ? ROUTE_AIR : ROUTE_LNA;
}
