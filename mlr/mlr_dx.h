#pragma once
#include <stdbool.h>

/* Maidenhead locator conversion and great-circle bearing helpers.
 * Supports 4-, 6- and 8-character locators (case-insensitive).
 * Coordinates are returned at the centre of the locator cell.
 */
bool mlr_maidenhead_to_latlon(const char *locator, double *latitude_deg, double *longitude_deg);
bool mlr_dx_distance_bearing(double from_lat_deg, double from_lon_deg,
                             double to_lat_deg, double to_lon_deg,
                             double *distance_km, double *azimuth_deg);
