#include "app/mlr_dx.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

static int near(double a, double b, double tolerance) { return fabs(a - b) <= tolerance; }

int main(void) {
  double lat, lon, km, az;
  assert(mlr_maidenhead_to_latlon("JN45", &lat, &lon));
  assert(near(lat, 45.5, 1e-9));
  assert(near(lon, 9.0, 1e-9));
  assert(mlr_maidenhead_to_latlon("jn45ab", &lat, &lon));
  assert(near(lat, 45.5208333333, 1e-8));
  assert(near(lon, 9.0416666667, 1e-8));
  assert(mlr_maidenhead_to_latlon("JN45AB12", &lat, &lon));
  assert(mlr_dx_distance_bearing(0, 0, 0, 1, &km, &az));
  assert(near(km, 111.195, 0.02));
  assert(near(az, 90.0, 1e-8));
  assert(!mlr_maidenhead_to_latlon("JN4", &lat, &lon));
  assert(!mlr_maidenhead_to_latlon("ZZ99", &lat, &lon));
  assert(!mlr_dx_distance_bearing(91, 0, 0, 0, &km, &az));
  puts("DX locator and bearing tests passed");
  return 0;
}
