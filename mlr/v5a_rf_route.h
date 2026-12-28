#pragma once
#include <stdint.h>

/* MI-MINO HF direct-route audit build.
 *
 * LW, MW and HF below 30 MHz use the board's passive direct antenna path, so
 * the BGA2818 LNA - specified and matched from 100 MHz up - is out of the HF
 * signal chain. VHF/FM (30-110 MHz) and AIR (110 MHz and above) keep their
 * original routes.
 *
 * This is the A/B partner of test/mi-mino-hf-lna-audit, which sends HF through
 * the LNA. It also carries the audit diagnostics: the XL9555 RF registers are
 * rewritten on every frontend update that keeps the same route class, so a lost
 * expander output is repaired at the next tune. */
enum route { ROUTE_UNKNOWN, ROUTE_DIRECT, ROUTE_LNA, ROUTE_AIR };

static inline enum route route_for(uint32_t rf_hz) {
  return rf_hz >= 110000000UL ? ROUTE_AIR
       : rf_hz >= 30000000UL ? ROUTE_LNA
       : ROUTE_DIRECT;
}
