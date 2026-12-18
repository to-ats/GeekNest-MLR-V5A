#pragma once
#include <stdint.h>

/* Restore the original TinyRadio V5A RF routing thresholds:
 * - LW/MW below 2 MHz use the board's original direct/ferrite path.
 * - SW/HF from 2 MHz use the original external LNA path.
 * - AIR from 110 MHz uses the dedicated mixer path.
 * Do not force the LNA route across every band. */
enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };

static inline enum route route_for(uint32_t rf_hz) {
  return rf_hz >= 110000000UL ? ROUTE_AIR
       : rf_hz >= 2000000UL ? ROUTE_LNA
       : ROUTE_DIRECT;
}
