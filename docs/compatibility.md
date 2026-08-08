# `v0.1.0` compatibility matrix

`nsx-physiokit` is a board-agnostic algorithm library. It contains no board,
RTOS, UART, stdio, or `nsx-core` coupling and performs no dynamic allocation,
so its real portability constraint is whichever targets `helia-dsp` supports.

**`v0.1.0` is qualified by compile and symbol checks only.** No board was
flashed and no runtime measurement was taken for this release. Rows below say
exactly what was verified.

## Qualification performed

Reproduce with `tests/compile_symbol_smoke.sh <toolchain>`. Every run compiles
all 11 module sources with `-Wall -Wextra -Werror -std=c11` and asserts that
the exported symbol set is exactly the 45 functions declared by the public
headers.

| Toolchain | Version exercised | Target | Result |
| --- | --- | --- | --- |
| Host `cc` | Apple clang 21.0.0 (clang-2100.1.1.101) | native arm64 macOS | **Pass** — 45/45 symbols; non-functional API contract program ran and passed |
| `arm-none-eabi-gcc` | Arm GNU Toolchain 15.2.Rel1, gcc 15.2.1 20251203 | Cortex-M55, thumb, hard float | **Pass** — 45/45 symbols |
| `armclang` | Arm Compiler for Embedded 6.24 | Cortex-M55, hard float | **Pass** — 45/45 symbols |
| `atfe` | Arm Toolchain for Embedded 22.1.0, clang 22.1.0 | Cortex-M55, hard float | **Pass** — 45/45 symbols |

ATfE was present locally at qualification time and **was run**. It is not
carried as unqualified.

Public hosted CI independently checks the host and Arm GNU rows against the
exact public CMSIS-DSP `v1.17.0` API baseline
(`e366b0761557f07c759c9e238a44b3b10bb1914b`) and CMSIS Core `v6.2.0`
(`6f0a58d01aa9bd2feba212097f9afe7acd991d52`). The release workflow inspects
the exact main-commit CI run and requires the host contracts, both public API
compile/symbol jobs, and CMake semantics job to pass. Armclang and ATfE evidence
uses the exact private `helia-dsp v1.0.0` headers and is recorded from the local
qualification run; it is not represented as a hosted CI result.

The hosted native build uses CMSIS-DSP's documented `__GNUC_PYTHON__` host
mode, which preserves its public types while disabling Arm-only CMSIS Core
intrinsics. The Arm GNU job installs Newlib explicitly so standard C headers are
present in the bare-metal sysroot.

Cortex-M55 is the qualification target because it is the widest instruction-set
surface in the declared SoC list, so it exercises the MVE and FPU code paths
that `helia-dsp` selects on. Compiling clean there does not by itself prove
correct numerical behavior on any core.

### Dependency used for qualification

| Item | Value |
| --- | --- |
| `helia-dsp` | `v1.0.0` = `07a11b73f1181201edcaee9c9453b51dfecf4dcc` (`Include/arm_math.h`) |
| CMSIS Core headers | `nsx-ambiq-sdk` `2eba24ad776096784764cbe91c8176b434dd3bdf` (`modules/nsx-cmsis-core/Include`) |
| Public hosted API baseline | CMSIS-DSP `v1.17.0` = `e366b0761557f07c759c9e238a44b3b10bb1914b`; CMSIS Core `v6.2.0` = `6f0a58d01aa9bd2feba212097f9afe7acd991d52` |

## CMake integration

| Scenario | Verified behavior |
| --- | --- |
| Standalone (`cmake -S . -B build`) | `project(nsx_physiokit VERSION 0.1.0 LANGUAGES C)` runs; `CMAKE_PROJECT_VERSION` is `0.1.0`; `libnsx_physiokit.a` builds and exports 45 symbols. Requires `NSX_PHYSIOKIT_HELIA_DSP_SOURCE_DIR`. |
| Nested (`add_subdirectory`) | `project()` does **not** rerun. A consumer at `VERSION 9.9.9` keeps its name and version; `nsx::physiokit` is created; `NSX_PHYSIOKIT_VERSION` is published to the parent scope as `0.1.0`. |

## Declared compatibility

`nsx-module.yaml` declares `boards: ["*"]` and the SoCs below with
`arm-none-eabi-gcc`, `armclang`, and `atfe`.

| SoC | Declared | Qualification state |
| --- | --- | --- |
| Apollo3, Apollo3P, Apollo4L, Apollo4P | Yes | Dependency/catalog support. Not compiled for these cores and not run on hardware. |
| Apollo5B, Apollo510, Apollo510B, Apollo510L | Yes | Cortex-M55 compile and symbol qualification covers this instruction-set family. Not run on hardware. |
| Apollo330P, Atomiq110 | Yes | Dependency/catalog support. Not compiled for these cores and not run on hardware. |

A declared row means the module has no coupling that would prevent use there
and `helia-dsp` advertises support. It is **not** a claim of hardware
validation.

## Not qualified

The following are explicitly outside `v0.1.0` qualification and must not be
claimed:

- Any on-target runtime execution, timing, power, or numerical-accuracy result.
- Numerical equivalence against the legacy `ns-physiokit` build. The port
  changed `pk_compute_fft_f32()` from `arm_rfft_f32()` to
  `arm_rfft_fast_f32()`; that path has not been compared numerically.
- Behavior of the four non-functional entry points beyond "returns 1 and writes
  nothing" (see `docs/api-status.md`).
- Compilation for Cortex-M4F, Cortex-M33, or any non-M55 core.
- Zephyr. `nsx-module.yaml` declares `zephyr: false`.

## Raising a claim

To promote a row from declared to validated, run the compile and symbol smoke
for that core's flags, then exercise the module in a real application on the
board and record the result here, in `PROVENANCE.md`, and in the `phase` field
of `nsx-module.yaml`.
