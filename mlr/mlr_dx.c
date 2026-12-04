#include "mlr_dx.h"
#include <ctype.h>
#include <math.h>
#include <stddef.h>
#include <string.h>

static const double PI = 3.14159265358979323846;

bool mlr_maidenhead_to_latlon(const char *locator, double *latitude_deg, double *longitude_deg) {
  if (!locator || !latitude_deg || !longitude_deg) return false;
  const size_t n = strlen(locator);
  if (n != 4 && n != 6 && n != 8) return false;

  double lon = -180.0, lat = -90.0;
  double lon_size = 20.0, lat_size = 10.0;

  int c0 = toupper((unsigned char)locator[0]) - 'A';
  int c1 = toupper((unsigned char)locator[1]) - 'A';
  if (c0 < 0 || c0 >= 18 || c1 < 0 || c1 >= 18) return false;
  lon += c0 * lon_size; lat += c1 * lat_size;

  int c2 = locator[2] - '0', c3 = locator[3] - '0';
  if (c2 < 0 || c2 > 9 || c3 < 0 || c3 > 9) return false;
  lon_size = 2.0; lat_size = 1.0;
  lon += c2 * lon_size; lat += c3 * lat_size;

  if (n >= 6) {
    int c4 = tolower((unsigned char)locator[4]) - 'a';
    int c5 = tolower((unsigned char)locator[5]) - 'a';
    if (c4 < 0 || c4 >= 24 || c5 < 0 || c5 >= 24) return false;
    lon_size = 2.0 / 24.0; lat_size = 1.0 / 24.0;
    lon += c4 * lon_size; lat += c5 * lat_size;
  }
  if (n == 8) {
    int c6 = locator[6] - '0', c7 = locator[7] - '0';
    if (c6 < 0 || c6 > 9 || c7 < 0 || c7 > 9) return false;
    lon_size /= 10.0; lat_size /= 10.0;
    lon += c6 * lon_size; lat += c7 * lat_size;
  }

  *longitude_deg = lon + lon_size / 2.0;
  *latitude_deg = lat + lat_size / 2.0;
  return true;
}

bool mlr_dx_distance_bearing(double from_lat_deg, double from_lon_deg,
                             double to_lat_deg, double to_lon_deg,
                             double *distance_km, double *azimuth_deg) {
  if (!distance_km || !azimuth_deg ||
      !isfinite(from_lat_deg) || !isfinite(from_lon_deg) ||
      !isfinite(to_lat_deg) || !isfinite(to_lon_deg) ||
      fabs(from_lat_deg) > 90.0 || fabs(to_lat_deg) > 90.0 ||
      fabs(from_lon_deg) > 180.0 || fabs(to_lon_deg) > 180.0) return false;

  const double a1 = from_lat_deg * PI / 180.0;
  const double a2 = to_lat_deg * PI / 180.0;
  const double dlat = (to_lat_deg - from_lat_deg) * PI / 180.0;
  const double dlon = (to_lon_deg - from_lon_deg) * PI / 180.0;
  const double shlat = sin(dlat / 2.0), shlon = sin(dlon / 2.0);
  double h = shlat * shlat + cos(a1) * cos(a2) * shlon * shlon;
  if (h < 0.0) h = 0.0;
  if (h > 1.0) h = 1.0;
  *distance_km = 6371.0088 * 2.0 * atan2(sqrt(h), sqrt(1.0 - h));

  const double y = sin(dlon) * cos(a2);
  const double x = cos(a1) * sin(a2) - sin(a1) * cos(a2) * cos(dlon);
  double bearing = atan2(y, x) * 180.0 / PI;
  if (bearing < 0.0) bearing += 360.0;
  *azimuth_deg = bearing;
  return true;
}
