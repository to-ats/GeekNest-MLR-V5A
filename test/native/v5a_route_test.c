#include <assert.h>
#include <stdio.h>
#include "boards/v5a/rf_route.h"

int main(void) {
  assert(route_for(153000UL) == ROUTE_DIRECT);        /* LW: original direct path */
  assert(route_for(520000UL) == ROUTE_DIRECT);        /* MW: original direct path */
  assert(route_for(1710999UL) == ROUTE_DIRECT);       /* below SW edge */
  assert(route_for(1711000UL) == ROUTE_DIRECT);       /* SW edge remains below 2 MHz threshold */
  assert(route_for(1999999UL) == ROUTE_DIRECT);
  assert(route_for(2000000UL) == ROUTE_LNA);          /* original LNA threshold */
  assert(route_for(30000000UL) == ROUTE_LNA);         /* HF upper edge */
  assert(route_for(64000000UL) == ROUTE_LNA);         /* VHF/FM below AIR */
  assert(route_for(108000000UL) == ROUTE_LNA);
  assert(route_for(109999999UL) == ROUTE_LNA);
  assert(route_for(110000000UL) == ROUTE_AIR);        /* AIR mixer */
  assert(route_for(118000000UL) == ROUTE_AIR);
  assert(route_for(137000000UL) == ROUTE_AIR);
  puts("V5A RF route: original TinyRadio direct/LNA/AIR thresholds passed");
  return 0;
}
