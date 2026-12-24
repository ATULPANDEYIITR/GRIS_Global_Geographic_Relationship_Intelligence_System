#pragma once

namespace gris {

// Mean Earth radius in kilometres (IUGG spherical approximation).
constexpr double kEarthRadiusKm = 6371.0088;

// Throws std::invalid_argument when a coordinate is outside valid ranges.
double great_circle_distance_km(double latitude_a, double longitude_a,
                                 double latitude_b, double longitude_b);

}  // namespace gris
