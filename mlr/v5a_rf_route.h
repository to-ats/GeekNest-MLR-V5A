#pragma once
#include <stdint.h>

/* MI-MINO HF direct-route experiment.
 *
 * LW, MW and HF below 30 MHz use the board's direct antenna path, bypassing
 * the BGA2818 broadband LNA, whose matching network and datasheet figure are
 * specified from 100 MHz up. VHF/FM (30-110 MHz) and AIR (110 MHz and above)
 * keep the original TinyRadio routes unchanged.
 *
 * Revert to the 2 MHz LNA threshold if HF reception does not improve. */
enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };

static inline enum route route_for(uint32_t rf_hz) {
  return rf_hz >= 110000000UL ? ROUTE_AIR
       : rf_hz >= 30000000UL ? ROUTE_LNA
       : ROUTE_DIRECT;
}
