#include <assert.h>
#include <stdio.h>
#include "boards/v5a/rf_route.h"

int main(void) {
  assert(route_for(153000UL) == ROUTE_DIRECT);        /* LW: direct path */
  assert(route_for(520000UL) == ROUTE_DIRECT);        /* MW: direct path */
  assert(route_for(1711000UL) == ROUTE_DIRECT);       /* SW lower edge */
  assert(route_for(7100000UL) == ROUTE_DIRECT);       /* 41 m broadcast band */
  assert(route_for(2000000UL) == ROUTE_DIRECT);       /* HF stays direct */
  assert(route_for(26100000UL) == ROUTE_DIRECT);      /* SW upper edge */
  assert(route_for(29999999UL) == ROUTE_DIRECT);      /* below VHF */
  assert(route_for(30000000UL) == ROUTE_LNA);         /* VHF/FM keeps the LNA */
  assert(route_for(64000000UL) == ROUTE_LNA);
  assert(route_for(108000000UL) == ROUTE_LNA);
  assert(route_for(109999999UL) == ROUTE_LNA);
  assert(route_for(110000000UL) == ROUTE_AIR);        /* AIR mixer */
  assert(route_for(118000000UL) == ROUTE_AIR);
  assert(route_for(137000000UL) == ROUTE_AIR);
  puts("V5A RF route: HF direct path, VHF LNA and AIR mixer thresholds passed");
  return 0;
}
