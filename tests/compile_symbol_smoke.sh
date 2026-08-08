#!/usr/bin/env bash
#
# Compile and symbol qualification for nsx-physiokit.
#
# Compiles every module source with -Wall -Wextra -Werror for the requested
# toolchain, archives them, and asserts that the exported symbol set is exactly
# the set declared by the public headers. Also links and runs a host contract
# program that exercises the four non-functional v0.1.0 entry points.
#
# Usage:
#   tests/compile_symbol_smoke.sh <toolchain>
#
# Toolchains: host | arm-none-eabi-gcc | armclang | atfe
#
# Required environment:
#   NSX_PHYSIOKIT_DSP_INCLUDE    Directory containing arm_math.h (helia-dsp Include/)
#   NSX_PHYSIOKIT_CMSIS_INCLUDE  Directory containing cmsis_compiler.h (CMSIS Core Include/)
#
# Optional environment:
#   ATFE_ROOT                    Arm Toolchain for Embedded install root (atfe only)
#
set -euo pipefail

toolchain=${1:?usage: compile_symbol_smoke.sh <host|arm-none-eabi-gcc|armclang|atfe>}
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="$repo_root/build/smoke-${toolchain}"

: "${NSX_PHYSIOKIT_DSP_INCLUDE:?set NSX_PHYSIOKIT_DSP_INCLUDE to the helia-dsp Include directory}"
: "${NSX_PHYSIOKIT_CMSIS_INCLUDE:?set NSX_PHYSIOKIT_CMSIS_INCLUDE to the CMSIS Core Include directory}"
test -f "$NSX_PHYSIOKIT_DSP_INCLUDE/arm_math.h"
test -f "$NSX_PHYSIOKIT_CMSIS_INCLUDE/cmsis_compiler.h"

# Cortex-M55 is the qualification target: it is the widest instruction-set
# surface in the declared SoC list, so it exercises the MVE/FPU code paths that
# helia-dsp selects on.
# Bash 3.2 (still the system shell on macOS) errors on "${empty[@]}" under
# `set -u`, so the host arch flags are expanded with the ${arr[@]+...} guard
# below rather than assumed non-empty.
declare -a cc nm_candidates compile_defines
declare -a arch_flags=()
compile_defines=(-DDISABLEFLOAT16)
case "$toolchain" in
    host)
        cc=("${CC:-cc}")
        arch_flags=()
        # CMSIS-DSP's supported non-Arm host mode disables its CMSIS Core
        # dependency and Arm intrinsics while preserving the public API types.
        compile_defines+=(-D__GNUC_PYTHON__)
        nm_candidates=(nm llvm-nm)
        ;;
    arm-none-eabi-gcc)
        cc=(arm-none-eabi-gcc)
        arch_flags=(-mcpu=cortex-m55 -mthumb -mfloat-abi=hard)
        nm_candidates=(arm-none-eabi-nm llvm-nm nm)
        ;;
    armclang)
        cc=(armclang --target=arm-arm-none-eabi)
        arch_flags=(-mcpu=cortex-m55 -mfloat-abi=hard)
        nm_candidates=(arm-none-eabi-nm llvm-nm)
        ;;
    atfe)
        : "${ATFE_ROOT:?set ATFE_ROOT to the Arm Toolchain for Embedded install root}"
        cc=("$ATFE_ROOT/bin/clang" --target=arm-none-eabi)
        arch_flags=(-mcpu=cortex-m55 -mfloat-abi=hard)
        nm_candidates=("$ATFE_ROOT/bin/llvm-nm" llvm-nm arm-none-eabi-nm)
        ;;
    *)
        echo "unsupported toolchain: $toolchain" >&2
        exit 2
        ;;
esac

command -v "${cc[0]}" >/dev/null 2>&1 || test -x "${cc[0]}" || {
    echo "toolchain not available: ${cc[0]}" >&2
    exit 3
}

nm_tool=""
for candidate in "${nm_candidates[@]}"; do
    if command -v "$candidate" >/dev/null 2>&1 || test -x "$candidate"; then
        nm_tool="$candidate"
        break
    fi
done
test -n "$nm_tool" || { echo "no usable nm for $toolchain" >&2; exit 3; }

rm -rf "$build_dir"
mkdir -p "$build_dir"

warning_flags=(-Wall -Wextra -Werror)
include_flags=(
    -I"$repo_root/includes-api"
    -I"$NSX_PHYSIOKIT_DSP_INCLUDE"
    -I"$NSX_PHYSIOKIT_CMSIS_INCLUDE"
)

echo "== $toolchain: compiling with ${warning_flags[*]}"
objects=()
for source in "$repo_root"/src/*.c; do
    object="$build_dir/$(basename "${source%.c}").o"
    "${cc[@]}" ${arch_flags[@]+"${arch_flags[@]}"} -std=c11 "${warning_flags[@]}" \
        "${include_flags[@]}" "${compile_defines[@]}" -c "$source" -o "$object"
    objects+=("$object")
done

echo "== $toolchain: checking exported symbols"
"$nm_tool" --defined-only --extern-only "${objects[@]}" \
    | awk '$2 == "T" || $2 == "t" { print $3 }' \
    | sed 's/^_//' | sort -u > "$build_dir/exported.txt"

PYTHONPATH="$repo_root/tests" python3 - "$build_dir/exported.txt" <<'PY'
import sys
from pathlib import Path

from public_api import declared_functions, defined_functions

exported = {line.strip() for line in Path(sys.argv[1]).read_text().split() if line.strip()}
declared = declared_functions()
parsed = set(defined_functions())

undeclared = sorted(exported - declared)
if undeclared:
    sys.exit(f"FAIL: exported without a public declaration: {undeclared}")

drift = sorted(exported ^ parsed)
if drift:
    sys.exit(
        "FAIL: the source parser used by the host tests disagrees with real "
        f"linker symbols: {drift}"
    )

print(f"OK: {len(exported)} exported symbols, all publicly declared")
PY

if [ "$toolchain" = "host" ]; then
    echo "== host: running the non-functional API contract program"
    # The CMSIS-DSP trap stubs in api_contract.c deliberately ignore every
    # argument, so -Wunused-parameter is relaxed for that translation unit
    # only. The library objects above are still built with the full gate.
    "${cc[@]}" -std=c11 "${warning_flags[@]}" -Wno-unused-parameter \
        "${include_flags[@]}" "${compile_defines[@]}" \
        "$repo_root/tests/smoke/api_contract.c" "${objects[@]}" \
        -lm -o "$build_dir/api_contract"
    "$build_dir/api_contract"
fi

echo "== $toolchain: PASS"
