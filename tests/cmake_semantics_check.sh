#!/usr/bin/env bash
#
# CMake standalone and nested semantics check for nsx-physiokit.
#
# Standalone: project(nsx_physiokit VERSION <version.txt> LANGUAGES C) must run
#             and the static library must build.
# Nested:     project() must NOT rerun, the consuming project's identity and
#             version must survive, and NSX_PHYSIOKIT_VERSION must reach the
#             parent scope.
#
# Required environment:
#   NSX_PHYSIOKIT_DSP_INCLUDE    Directory containing arm_math.h (helia-dsp Include/)
#   NSX_PHYSIOKIT_CMSIS_INCLUDE  Directory containing cmsis_compiler.h (CMSIS Core Include/)
#
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_root="$repo_root/build/cmake-semantics"

: "${NSX_PHYSIOKIT_DSP_INCLUDE:?set NSX_PHYSIOKIT_DSP_INCLUDE to the helia-dsp Include directory}"
: "${NSX_PHYSIOKIT_CMSIS_INCLUDE:?set NSX_PHYSIOKIT_CMSIS_INCLUDE to the CMSIS Core Include directory}"
test -f "$NSX_PHYSIOKIT_DSP_INCLUDE/arm_math.h"
test -f "$NSX_PHYSIOKIT_CMSIS_INCLUDE/cmsis_compiler.h"

command -v cmake >/dev/null

expected_version="$(tr -d '[:space:]' < "$repo_root/version.txt")"
include_dirs="$NSX_PHYSIOKIT_DSP_INCLUDE;$NSX_PHYSIOKIT_CMSIS_INCLUDE"

rm -rf "$build_root"

echo "== standalone: configure and build"
cmake -S "$repo_root" -B "$build_root/standalone" \
    -DNSX_PHYSIOKIT_HELIA_DSP_SOURCE_DIR="$repo_root/tests/fixtures/helia_dsp_stub" \
    -DHELIA_DSP_INCLUDE_DIRS="$include_dirs" >/dev/null
cmake --build "$build_root/standalone" --parallel 2 >/dev/null

actual_name="$(sed -n 's/^CMAKE_PROJECT_NAME:STATIC=\(.*\)$/\1/p' \
    "$build_root/standalone/CMakeCache.txt")"
actual_version="$(sed -n 's/^CMAKE_PROJECT_VERSION:STATIC=\(.*\)$/\1/p' \
    "$build_root/standalone/CMakeCache.txt")"

test "$actual_name" = "nsx_physiokit" || {
    echo "standalone CMAKE_PROJECT_NAME='$actual_name', expected nsx_physiokit" >&2
    exit 1
}
test "$actual_version" = "$expected_version" || {
    echo "standalone CMAKE_PROJECT_VERSION='$actual_version', expected $expected_version" >&2
    exit 1
}

library="$(find "$build_root/standalone" -name 'libnsx_physiokit.a' -print -quit)"
test -n "$library" || { echo "standalone build produced no libnsx_physiokit.a" >&2; exit 1; }
echo "   standalone OK: $actual_name $actual_version, $(basename "$library")"

echo "== nested: configure through a consumer that already called project()"
cmake -S "$repo_root/tests/fixtures/nested_consumer" -B "$build_root/nested" \
    -DNSX_PHYSIOKIT_ROOT="$repo_root" \
    -DHELIA_DSP_INCLUDE_DIRS="$include_dirs" \
    | grep -E '^-- NESTED OK'
cmake --build "$build_root/nested" --parallel 2 >/dev/null
echo "   nested OK: consumer identity preserved and module built"

echo "== cmake semantics: PASS"
