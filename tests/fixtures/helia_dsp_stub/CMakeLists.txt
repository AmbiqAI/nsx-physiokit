# Minimal stand-in for the helia-dsp NSX package. It provides only the
# nsx::helia_dsp target contract that nsx-physiokit consumes: the arm_math.h
# include path. It intentionally provides no CMSIS-DSP implementation, so it is
# only usable for configure-time and compile-only checks.
cmake_minimum_required(VERSION 3.20)

if(NOT DEFINED HELIA_DSP_INCLUDE_DIRS)
    message(FATAL_ERROR "HELIA_DSP_INCLUDE_DIRS must list the arm_math.h include paths.")
endif()

add_library(helia_dsp_stub INTERFACE)
target_include_directories(helia_dsp_stub INTERFACE ${HELIA_DSP_INCLUDE_DIRS})
add_library(nsx::helia_dsp ALIAS helia_dsp_stub)
