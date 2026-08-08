# Nested-inclusion contract fixture.
#
# Stands in for an NSX build that has already called project() and then pulls
# nsx-physiokit in with add_subdirectory(). Asserts that the module contributes
# targets without resetting the consuming project's identity or version.
cmake_minimum_required(VERSION 3.20)

project(nsx_physiokit_nested_consumer VERSION 9.9.9 LANGUAGES C)

if(NOT DEFINED NSX_PHYSIOKIT_ROOT)
    message(FATAL_ERROR "NSX_PHYSIOKIT_ROOT is required.")
endif()
if(NOT DEFINED HELIA_DSP_INCLUDE_DIRS)
    message(FATAL_ERROR "HELIA_DSP_INCLUDE_DIRS is required.")
endif()

add_subdirectory("${NSX_PHYSIOKIT_ROOT}/tests/fixtures/helia_dsp_stub" helia-dsp-stub)
add_subdirectory("${NSX_PHYSIOKIT_ROOT}" physiokit)

if(NOT PROJECT_NAME STREQUAL "nsx_physiokit_nested_consumer")
    message(FATAL_ERROR "nested project() reran: PROJECT_NAME=${PROJECT_NAME}")
endif()
if(NOT PROJECT_VERSION STREQUAL "9.9.9")
    message(FATAL_ERROR "nested project() reran: PROJECT_VERSION=${PROJECT_VERSION}")
endif()
if(NOT CMAKE_PROJECT_NAME STREQUAL "nsx_physiokit_nested_consumer")
    message(FATAL_ERROR "nested project() reran: CMAKE_PROJECT_NAME=${CMAKE_PROJECT_NAME}")
endif()

if(NOT TARGET nsx_physiokit)
    message(FATAL_ERROR "nsx_physiokit target missing in nested mode")
endif()
if(NOT TARGET nsx::physiokit)
    message(FATAL_ERROR "nsx::physiokit alias missing in nested mode")
endif()
get_target_property(_export_name nsx_physiokit EXPORT_NAME)
if(NOT _export_name STREQUAL "physiokit")
    message(FATAL_ERROR "export name changed: '${_export_name}'")
endif()

file(STRINGS "${NSX_PHYSIOKIT_ROOT}/version.txt" _expected_version LIMIT_COUNT 1)
string(STRIP "${_expected_version}" _expected_version)
if(NOT NSX_PHYSIOKIT_VERSION STREQUAL "${_expected_version}")
    message(FATAL_ERROR
        "NSX_PHYSIOKIT_VERSION='${NSX_PHYSIOKIT_VERSION}' does not match "
        "version.txt='${_expected_version}'")
endif()

message(STATUS
    "NESTED OK: consumer ${PROJECT_NAME} ${PROJECT_VERSION}, "
    "physiokit ${NSX_PHYSIOKIT_VERSION}")
