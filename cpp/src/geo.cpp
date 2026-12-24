#include "gris/geo.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace gris {
namespace {
constexpr double kPi = 3.14159265358979323846;

double to_radians(double degrees) { return degrees * kPi / 180.0; }

void validate_coordinate(double latitude, double longitude) {
    if (!std::isfinite(latitude) || !std::isfinite(longitude) ||
        latitude < -90.0 || latitude > 90.0 ||
        longitude < -180.0 || longitude > 180.0) {
        throw std::invalid_argument("latitude or longitude is outside valid range");
    }
}
}  // namespace

double great_circle_distance_km(double latitude_a, double longitude_a,
                                double latitude_b, double longitude_b) {
    validate_coordinate(latitude_a, longitude_a);
    validate_coordinate(latitude_b, longitude_b);

    const double lat_a = to_radians(latitude_a);
    const double lat_b = to_radians(latitude_b);
    const double delta_lat = to_radians(latitude_b - latitude_a);
    const double delta_lon = to_radians(longitude_b - longitude_a);
    const double sin_lat = std::sin(delta_lat / 2.0);
    const double sin_lon = std::sin(delta_lon / 2.0);
    const double haversine = sin_lat * sin_lat +
        std::cos(lat_a) * std::cos(lat_b) * sin_lon * sin_lon;
    const double central_angle = 2.0 * std::asin(std::sqrt(std::clamp(haversine, 0.0, 1.0)));
    return kEarthRadiusKm * central_angle;
}

}  // namespace gris
