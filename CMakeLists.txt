cmake_minimum_required(VERSION 3.20)
project(GRIS_Global_Geographic_Relationship_Intelligence_System VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(gris_geo STATIC cpp/src/geo.cpp)
target_include_directories(gris_geo PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/cpp/include)

add_executable(gris_geo_cli main.cpp)
target_link_libraries(gris_geo_cli PRIVATE gris_geo)

if(MSVC)
    target_compile_options(gris_geo PRIVATE /W4 /permissive-)
    target_compile_options(gris_geo_cli PRIVATE /W4 /permissive-)
else()
    target_compile_options(gris_geo PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(gris_geo_cli PRIVATE -Wall -Wextra -Wpedantic)
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(gris_geo_tests cpp/tests/geo_test.cpp)
    target_link_libraries(gris_geo_tests PRIVATE gris_geo)
    add_test(NAME gris_geo_tests COMMAND gris_geo_tests)
endif()
