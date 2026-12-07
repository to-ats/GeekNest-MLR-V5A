#pragma once
#include <stdint.h>

/* V5A RF path selection. The model's SW lower edge is 1.711 MHz, so the
 * LNA route must be selected from that same boundary. MW/LW remain direct;
 * AIR is a separate mixer path. */
enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };

static inline enum route route_for(uint32_t rf_hz) {
  return rf_hz >= 110000000UL ? ROUTE_AIR :
         rf_hz >= 1711000UL ? ROUTE_LNA : ROUTE_DIRECT;
}
