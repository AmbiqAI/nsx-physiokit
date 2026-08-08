# nsx-physiokit

`nsx-physiokit` is the NSX module port of the legacy neuralSPOT `ns-physiokit`
library.

This first pass keeps the existing `pk_*` public API and focuses on making the
library reusable as a standalone NSX module rather than changing algorithms or
reshaping the API surface.

## What it provides

`nsx-physiokit` is a small algorithm library for embedded physiologic signal
processing. It currently packages helpers for:

- ECG processing
- PPG processing
- respiration processing
- IMU feature helpers
- filtering, interpolation, transforms, sorting, and basic math
- HRV metric helpers

Current scope:

- ECG, PPG, respiration, IMU, interpolation, filtering, sorting, and HRV helpers
- CMSIS-DSP based signal-processing primitives, consumed via `helia-dsp`
- Standalone NSX packaging with CMake + `nsx-module.yaml`
- No dependency on the old neuralSPOT harness

Four declared entry points are intentionally **not implemented** in `v0.1.0`
and return `1` without doing any work. See [`docs/api-status.md`](docs/api-status.md).

## Dependency

This module requires an `nsx::helia_dsp` target and declares that dependency
in `nsx-module.yaml` as `helia-dsp`.

CMSIS-DSP is **consumed through `helia-dsp`, not vendored here**. This
repository contains no CMSIS-DSP sources, headers, or `arm_math.h` copy. The
`arm_math.h` include used throughout `includes-api/` resolves to the copy that
`helia-dsp` exports on the `nsx::helia_dsp` interface. `helia-dsp` also is not
pulled from the core Ambiq SDK provider; it is a separate NSX module with its
own license and provenance, pinned in `PROVENANCE.md`.

## Build / integration model

`nsx-physiokit` is intentionally narrow in scope:

- it depends on `helia-dsp` for CMSIS-DSP kernels and `arm_math.h`
- it does not require `nsx-core` for normal algorithm use
- it does not assume any board, RTOS, UART, or stdio backend

That keeps the module easy to reuse in bare algorithm pipelines and lets
applications decide whether to add NSX runtime/debug facilities on top.

### Standalone and nested CMake

The root `CMakeLists.txt` supports both entry paths:

- **Standalone**: configuring this directory directly runs
  `project(nsx_physiokit VERSION 0.1.0 LANGUAGES C)`, so `PROJECT_VERSION` and
  the standalone build tree are available for local development and tooling.
- **Nested**: when an NSX build `add_subdirectory()`s this module, the
  `project()` call is skipped so the consuming project's language setup,
  toolchain, and version are not reset. The `nsx_physiokit` target,
  `nsx::physiokit` alias, include directories, and install rules are identical
  in both cases.

The guard is `CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR`.
`NSX_PHYSIOKIT_VERSION` is defined in both paths and is checked against
`version.txt` and `nsx-module.yaml` by `tests/test_release_foundation.py`.

## Basic usage

```c
#include "pk_ecg.h"
#include "pk_math.h"
#include "pk_hrv.h"

float32_t mean = 0.0f;
pk_mean_f32(signal, &mean, signal_len);
```

Another simple example:

```c
#include "pk_filter.h"

float32_t standardized[256];
pk_standardize_f32(input, standardized, 256, 1e-6f);
```

## Logging

`print_array_f32()` and `print_array_u32()` no longer assume `stdio` or an SDK
print backend. They dispatch through an optional `pk_log_sink_t` registered with
`pk_set_log_sink()`. With no sink installed, the helpers are no-ops.

### Initialization and threading contract

`pk_set_log_sink()` installs **process-wide** module state, not per-context
state. There is one sink for all PhysioKit callers in a link unit.

- No initialization call is required. The sink has static storage duration and
  is zero initialized, so the print helpers are no-ops until a sink is set.
- `pk_set_log_sink()` is **not thread safe or interrupt safe**. It copies the
  sink struct without synchronization, so a concurrent `print_array_*` call can
  observe a partially updated sink. Register the sink once during
  single-threaded startup, before any thread or ISR calls a print helper, and
  do not swap sinks while logging can run.
- The `pk_log_sink_t` pointer is not retained; its contents are copied. The
  `context` pointer is stored as is and must outlive the registration.
- Callbacks run synchronously on the caller's thread or ISR and must be safe
  for that context.

That keeps the core module portable while still allowing applications to bridge
those helpers to `nsx_printf`, host-side `printf`, a UART logger, or any other
integration-specific output path.

### No-op by default

If no sink is registered, the print helpers do nothing:

```c
print_array_f32(signal, signal_len, "signal");  // no-op until a sink is installed
```

### Registering a custom sink

```c
#include "pk_utils.h"

static void log_f32_array(void *context, const float32_t *arr, size_t len, const char *name)
{
    (void)context;
    (void)arr;
    (void)len;
    (void)name;
    /* Application-specific logging here */
}

static void log_u32_array(void *context, const uint32_t *arr, size_t len, const char *name)
{
    (void)context;
    (void)arr;
    (void)len;
    (void)name;
    /* Application-specific logging here */
}

pk_log_sink_t sink = {
    .log_f32 = log_f32_array,
    .log_u32 = log_u32_array,
    .context = NULL,
};

pk_set_log_sink(&sink);
```

### Optional NSX print bridge

If your application already depends on `nsx-core`, you can bridge the PhysioKit
debug helpers to `nsx_printf()` from the app side instead of making
`nsx-physiokit` depend on `nsx-core` directly.

```c
#include "nsx_core.h"
#include "pk_utils.h"

static void nsx_log_f32_array(void *context, const float32_t *arr, size_t len, const char *name)
{
    (void)context;

    nsx_printf("%s = np.array([", name);
    for (size_t i = 0; i < len; ++i) {
        nsx_printf("%f, ", arr[i]);
    }
    nsx_printf("])\n");
}

static void nsx_log_u32_array(void *context, const uint32_t *arr, size_t len, const char *name)
{
    (void)context;

    nsx_printf("%s = np.array([", name);
    for (size_t i = 0; i < len; ++i) {
        nsx_printf("%lu, ", (unsigned long)arr[i]);
    }
    nsx_printf("])\n");
}

void physiokit_logging_init(void)
{
    pk_log_sink_t sink = {
        .log_f32 = nsx_log_f32_array,
        .log_u32 = nsx_log_u32_array,
        .context = NULL,
    };

    pk_set_log_sink(&sink);
}
```

To disable logging again:

```c
pk_set_log_sink(NULL);
```

Clearing the sink has the same threading contract as installing one: do it
while no thread or ISR can be inside a print helper.

## Current limitations

- This is a straight initial port; the public `pk_*` API is preserved.
- Four declared entry points are not implemented and return `1` without doing
  work. See [`docs/api-status.md`](docs/api-status.md) for the exact list and
  the contract they promise.
- No dedicated NSX adapter module exists yet for logging or higher-level app glue.
- The README examples focus on integration shape, not algorithm tuning guidance.

## Release

`nsx-physiokit` is released as a whole repository at a single semantic version.

| Surface | Location |
| --- | --- |
| Version source of truth | `version.txt` |
| Module metadata version | `nsx-module.yaml` |
| CMake project version | `CMakeLists.txt` (`project(... VERSION ...)`) |
| Changelog | `CHANGELOG.md` |
| License and notices | `LICENSE`, `NOTICE` |
| Lineage and dependency pins | `PROVENANCE.md` |
| Release policy and publication | `RELEASE.md` |
| Ownership | `OWNERS.md` |
| Registry catalog view | `CATALOG.md` |
| Compatibility matrix | `docs/compatibility.md` |
| API status | `docs/api-status.md` |

## Notes

- The legacy `pk_utils.c` printing helpers were decoupled from
  `ns_ambiqsuite_harness.h` and now use an optional logging sink instead.
- The public header names and function names remain unchanged for compatibility.
- `pk_compute_fft_f32()` is now declared in `pk_transform.h`; it was previously
  exported without a prototype.
