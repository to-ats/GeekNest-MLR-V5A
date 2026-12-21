#pragma once
#include <stdint.h>

/* MI-MINO HF LNA audit build.
 *
 * Restores the reference threshold used by TinyRadio and by the board wiring
 * documented in the V5A schematic: from 2 MHz upward the antenna reaches the
 * SI4732 through the BGA2818 LNA, so LW and the lower MW edge stay on the
 * direct path while SW/HF share the amplified path with VHF and AIR.
 *
 * This build is the A/B partner of test/mi-mino-hf-direct, which routes
 * everything below 30 MHz on the passive direct path. Compare both on the same
 * station, same antenna, before deciding which path the HF stage should use. */
enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };

static inline enum route route_for(uint32_t rf_hz) {
  return rf_hz >= 110000000UL ? ROUTE_AIR
       : rf_hz >= 2000000UL ? ROUTE_LNA
       : ROUTE_DIRECT;
}
