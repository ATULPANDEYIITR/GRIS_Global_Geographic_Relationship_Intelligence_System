#include "gris/geo.hpp"

#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
bool expect(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAILED: " << message << '\n';
        return false;
    }
    return true;
}
}  // namespace

int main() {
    bool passed = true;
    const double same_point = gris::great_circle_distance_km(0, 0, 0, 0);
    passed &= expect(std::abs(same_point) < 1e-9, "same-point distance is zero");

    const double quarter_equator = gris::great_circle_distance_km(0, 0, 0, 90);
    passed &= expect(std::abs(quarter_equator - (gris::kEarthRadiusKm * 3.14159265358979323846 / 2.0)) < 1e-6,
                     "quarter-equator distance matches expected arc");

    const double dateline = gris::great_circle_distance_km(0, 179, 0, -179);
    passed &= expect(dateline > 200 && dateline < 225, "dateline uses the short arc");

    bool rejected = false;
    try {
        (void)gris::great_circle_distance_km(91, 0, 0, 0);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    passed &= expect(rejected, "invalid latitude is rejected");

    if (!passed) return 1;
    std::cout << "GRIS geospatial tests passed\n";
    return 0;
}
