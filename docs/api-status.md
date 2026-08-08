# `v0.1.0` API status

Everything in `includes-api/` is part of the `v0.1.0` public surface. Most of
it is implemented. Four entry points are declared but deliberately not
implemented in this release, and that is the documented contract, not a defect
to work around.

## Non-functional entry points

| Entry point | Header | Behavior in `v0.1.0` |
| --- | --- | --- |
| `pk_resample_signal_f32` | `pk_filter.h` | Returns `1`. Does no work and does not write `pResult`. |
| `pk_resample_categorical_u32` | `pk_filter.h` | Returns `1`. Does no work and does not write `pResult`. |
| `pk_ecg_derive_respiratory_rate` | `pk_ecg.h` | Returns `1`. Does no work and does not write `*respRate`. |
| `pk_hrv_compute_freq_metrics_from_rr_intervals` | `pk_hrv.h` | Returns `1`. Does no work and does not write `*metrics`. |

The `1` return value is the module's non-zero error convention: implemented
`pk_*` helpers that return a status code return `0` on success. Callers must
therefore check the return value and must not assume the output buffers were
initialized.

These four are kept rather than removed so that source ported from the legacy
`ns-physiokit` API keeps compiling. They are retained *as declared stubs*; they
are not scheduled work for `v0.1.0` and no partial implementation is shipped.

`tests/test_release_foundation.py` asserts that each of the four still returns
`1` and still leaves its output untouched, so an accidental partial
implementation or a silent behavior change fails CI. Implementing any of them
is a minor release (`0.2.0`), because it changes an observable contract that
this document promises.

### `hrv_fd_metrics_t`

`hrv_fd_metrics_t` is an empty placeholder struct that exists only so the
`pk_hrv_compute_freq_metrics_from_rr_intervals` prototype is well formed. Its
layout is not part of the `v0.1.0` compatibility surface and will change when
frequency-domain HRV is implemented.

## Parameters accepted but not used

These entry points are implemented, but ignore a parameter that the legacy API
shape requires. They are documented here so the signature is not mistaken for
unimplemented behavior.

| Entry point | Ignored parameter | Reason |
| --- | --- | --- |
| `pk_linear_downsample_f32` | `srcSize` | Bounds come from `rstSize` and the `srcFs`/`rstFs` ratio. |
| `pk_ppg_compute_spo2_in_time_f32` | `sampleRate` | AC/DC estimation is sample-rate independent. |
| `pk_compute_fft_f32` | `fftLen` | The transform length comes from the initialized `fftCtx`. |

## Symbol surface

The static library exports exactly the functions declared in `includes-api/`.
`pk_compute_fft_f32` was defined with external linkage but never declared
before `v0.1.0`; it is now declared in `pk_transform.h`. The legacy
`pk_blackman_coefs_f32` helper, superseded by the declared
`pk_blackman_window_f32`, now has internal linkage. Both are checked by
`tests/compile_symbol_smoke.sh`.

## Logging sink

`pk_set_log_sink()` installs process-wide state and is not thread or interrupt
safe. Register the sink once during single-threaded startup. The full contract
is documented on the declaration in `pk_utils.h`.
