#include "gris/geo.hpp"

#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {
double parse_number(const char* value) {
    std::size_t consumed = 0;
    const std::string input(value);
    const double number = std::stod(input, &consumed);
    if (consumed != input.size()) {
        throw std::invalid_argument("coordinates must be numeric values");
    }
    return number;
}

void print_usage(const char* program) {
    std::cerr << "Usage:\n  " << program
              << " distance <lat1> <lon1> <lat2> <lon2>\n";
}
}  // namespace

int main(int argc, char* argv[]) {
    if (argc != 6 || std::string(argv[1]) != "distance") {
        print_usage(argv[0]);
        return 2;
    }

    try {
        const double distance = gris::great_circle_distance_km(
            parse_number(argv[2]), parse_number(argv[3]),
            parse_number(argv[4]), parse_number(argv[5]));
        std::cout << std::fixed << std::setprecision(2) << distance << " km\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 1;
    }
}
