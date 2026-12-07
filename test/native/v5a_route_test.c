#include <assert.h>
#include <stdio.h>
#include "boards/v5a/rf_route.h"

int main(void) {
  assert(route_for(153000UL) == ROUTE_LNA);          /* LW: external antenna */
  assert(route_for(520000UL) == ROUTE_LNA);          /* MW: external antenna */
  assert(route_for(1710999UL) == ROUTE_LNA);         /* below SW edge: external antenna */
  assert(route_for(1711000UL) == ROUTE_LNA);         /* SW lower edge */
  assert(route_for(2000000UL) == ROUTE_LNA);
  assert(route_for(30000000UL) == ROUTE_LNA);        /* HF upper edge */
  assert(route_for(64000000UL) == ROUTE_LNA);        /* FM */
  assert(route_for(108000000UL) == ROUTE_LNA);
  assert(route_for(109999999UL) == ROUTE_LNA);
  assert(route_for(110000000UL) == ROUTE_AIR);       /* AIR mixer */
  assert(route_for(118000000UL) == ROUTE_AIR);
  assert(route_for(137000000UL) == ROUTE_AIR);
  puts("V5A RF route: external LNA antenna path on LW/MW/SW/HF/FM; AIR mixer path passed");
  return 0;
}
