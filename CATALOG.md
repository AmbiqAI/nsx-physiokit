# Module catalog entry

This is the exact catalog view intended for downstream neuralSPOT-X registry
promotion **after** the release is published. The registry should point at this
project and use the immutable tag, not a moving branch.

| Module | Metadata | CMake target | Required dependencies | Release version |
| --- | --- | --- | --- | --- |
| `nsx-physiokit` | `nsx-module.yaml` | `nsx::physiokit` | `helia-dsp` | `0.1.0` |

## Summary

Physiologic signal-processing primitives for ECG, PPG, respiration, IMU, and
HRV workflows. Pure algorithm library: no board, RTOS, UART, stdio, or
`nsx-core` dependency, and no dynamic allocation.

## Dependency

`helia-dsp` supplies `arm_math.h` and the CMSIS-DSP kernels through the
`nsx::helia_dsp` target. `v0.1.0` is qualified against `helia-dsp` `v1.0.0`
(`07a11b73f1181201edcaee9c9453b51dfecf4dcc`). CMSIS-DSP is not vendored here.

## Compatibility

`nsx-module.yaml` declares `boards: ["*"]` and the Apollo3, Apollo3P, Apollo4L,
Apollo4P, Apollo5B, Apollo330P, Apollo510, Apollo510B, Apollo510L, and
Atomiq110 SoCs, with `arm-none-eabi-gcc`, `armclang`, and `atfe` toolchains.
That breadth is honest for a board-agnostic algorithm library: it has no board
coupling, so its real constraint is whichever targets `helia-dsp` supports.

Catalog support is **not** a claim of hardware validation. `v0.1.0` is
qualified by compile and symbol checks only; see `docs/compatibility.md` for
the exact qualification state per toolchain.

## Caveats for catalog consumers

- Four declared entry points are not implemented and return `1`. See
  `docs/api-status.md`.
- `pk_set_log_sink()` installs process-wide state and is not thread or
  interrupt safe.
- No registry, legacy repository, HPX, or application repository is changed by
  this release-preparation branch.
