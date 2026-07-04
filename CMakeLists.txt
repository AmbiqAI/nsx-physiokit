cmake_minimum_required(VERSION 3.20)

project(nsx_physiokit LANGUAGES C)

include(GNUInstallDirs)

if(NOT TARGET nsx::helia_dsp)
    message(FATAL_ERROR "nsx-physiokit requires the nsx::helia_dsp target.")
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
