cmake_minimum_required(VERSION 3.20)

# Standalone configuration owns the project identity and version. When an NSX
# build pulls this module in with add_subdirectory(), the consuming project has
# already called project(); calling it again would reset the language,
# toolchain, and version state of that build. Guard it so nested inclusion is a
# pure target contribution.
if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    project(nsx_physiokit VERSION 0.1.0 LANGUAGES C)
    set(NSX_PHYSIOKIT_VERSION "${PROJECT_VERSION}")
else()
    # Nested: read the release version from the single source of truth instead
    # of restating it, and publish it to the consuming scope.
    file(STRINGS "${CMAKE_CURRENT_LIST_DIR}/version.txt" NSX_PHYSIOKIT_VERSION LIMIT_COUNT 1)
    string(STRIP "${NSX_PHYSIOKIT_VERSION}" NSX_PHYSIOKIT_VERSION)
    set(NSX_PHYSIOKIT_VERSION "${NSX_PHYSIOKIT_VERSION}" PARENT_SCOPE)
endif()

include(GNUInstallDirs)

# An NSX build always provides nsx::helia_dsp before including this module. A
# standalone configure has no such parent, so allow it to point at a helia-dsp
# source tree instead of failing with no way forward.
if(NOT TARGET nsx::helia_dsp AND NSX_PHYSIOKIT_HELIA_DSP_SOURCE_DIR)
    add_subdirectory("${NSX_PHYSIOKIT_HELIA_DSP_SOURCE_DIR}" helia-dsp)
endif()

if(NOT TARGET nsx::helia_dsp)
    message(FATAL_ERROR
        "nsx-physiokit requires the nsx::helia_dsp target. An NSX build supplies "
        "it automatically. For a standalone configure, set "
        "NSX_PHYSIOKIT_HELIA_DSP_SOURCE_DIR to a helia-dsp checkout."
    )
endif()

add_library(nsx_physiokit STATIC
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_ecg.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_filter.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_hrv.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_imu.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_interpolation.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_math.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_ppg.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_rsp.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_sort.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_transform.c
    ${CMAKE_CURRENT_LIST_DIR}/src/pk_utils.c
)
set_target_properties(nsx_physiokit PROPERTIES EXPORT_NAME physiokit)
add_library(nsx::physiokit ALIAS nsx_physiokit)

target_include_directories(nsx_physiokit
    PUBLIC
        $<BUILD_INTERFACE:${CMAKE_CURRENT_LIST_DIR}/includes-api>
        $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}/nsx/modules/nsx-physiokit/includes-api>
)

target_link_libraries(nsx_physiokit
    PUBLIC
        nsx::helia_dsp
)

target_compile_features(nsx_physiokit PUBLIC c_std_11)

install(DIRECTORY
    ${CMAKE_CURRENT_LIST_DIR}/includes-api/
    DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/nsx/modules/nsx-physiokit/includes-api
)

install(TARGETS nsx_physiokit EXPORT nsxTargets)
