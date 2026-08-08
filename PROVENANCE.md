# Provenance and release audit

## Release identity

| Item | Value |
| --- | --- |
| Project | `AmbiqAI/nsx-physiokit` |
| Release candidate | `v0.1.0` |
| Audited main baseline | `3a26f4c1f83adcca88b8fdaeb0e7e1c34afae1d2` |
| Baseline subject | `feat(nsx-physiokit): initial NSX module port` |
| Commits on `main` at audit time | 1 |
| Prior tags or releases | none |
| Release tag policy | immutable annotated `vMAJOR.MINOR.PATCH` tag |

The audited source is the `main` commit above. The eventual `v0.1.0` tag must
point at the later `main` commit that merges this release foundation; that
merge SHA is deliberately not guessed or published here.

## Legacy lineage

| Item | Value |
| --- | --- |
| Legacy repository | `AmbiqAI/ns-physiokit` |
| Exact lineage commit | `b6eaf54fe186671e40cb3294131c52842dd64746` |
| Lineage commit subject | `fix: Correct headers.` |
| Lineage commit date | 2024-10-02 |
| Legacy history depth at that commit | 3 commits |
| Legacy license file | none present |

`ns-physiokit` is Ambiq-authored. Applying BSD-3-Clause in this repository is
Ambiq licensing its own previously unlicensed work; it is not a relicense of
third-party code.

### File-level correspondence at the audited baseline

Comparing the 22 ported files at `3a26f4c` against `ns-physiokit@b6eaf54`:

| Category | Count | Files |
| --- | --- | --- |
| Byte-identical | 19 | all `pk_*` headers and sources except those below |
| Modified | 3 | `includes-api/pk_utils.h`, `src/pk_utils.c`, `src/pk_transform.c` |

The three modifications are:

- `includes-api/pk_utils.h` and `src/pk_utils.c` replace the legacy
  `ns_ambiqsuite_harness.h` printing dependency with the optional
  `pk_log_sink_t` callback sink, so the module has no neuralSPOT harness
  dependency.
- `src/pk_transform.c` moves `pk_compute_fft_f32()` from the deprecated
  `arm_rfft_instance_f32` / `arm_rfft_f32()` pair to
  `arm_rfft_fast_instance_f32` / `arm_rfft_fast_f32()`, and ignores the now
  redundant `fftLen` argument.

`git diff` against the legacy commit is the authoritative record. The legacy
`module.mk` was not ported; CMake and `nsx-module.yaml` replace it.

## CMSIS-DSP is consumed, not vendored

This repository contains no CMSIS-DSP source, no CMSIS-DSP header, and no
`arm_math.h` copy. Run `git ls-files` to confirm: only `src/pk_*.c`,
`includes-api/pk_*.h`, build metadata, tests, and documentation are tracked.

`arm_math.h` resolves at build time through the `nsx::helia_dsp` interface. The
CMSIS-DSP kernels the `pk_*` helpers call (`arm_mean_f32`, `arm_std_f32`,
`arm_rms_f32`, `arm_dot_prod_f32`, `arm_abs_f32`, `arm_scale_f32`,
`arm_sub_f32`, `arm_add_f32`, `arm_max_f32`, `arm_offset_f32`, `arm_fill_f32`,
`arm_cos_f32`, `arm_biquad_cascade_df1_*`, `arm_rfft_fast_*`) are linked from
`helia-dsp`, which retains Arm's Apache-2.0 license and notices.

## Dependency pins

| Dependency | Exact revision | Role |
| --- | --- | --- |
| `AmbiqAI/helia-dsp` | `v1.0.0` = `07a11b73f1181201edcaee9c9453b51dfecf4dcc` | required `nsx::helia_dsp` target: `arm_math.h` and CMSIS-DSP kernels |
| `AmbiqAI/nsx-ambiq-sdk` | `2eba24ad776096784764cbe91c8176b434dd3bdf` | CMSIS Core headers (`cmsis_compiler.h`) reached transitively through `helia-dsp` on embedded targets |

`nsx-module.yaml` records only the direct logical dependency (`helia-dsp`). The
SDK pin is a reproducibility record for the compile qualification, not a
vendored copy and not a request to update the neuralSPOT-X registry.

`helia-dsp` `v1.0.0` is the qualification pin for `v0.1.0`. Its own provenance
identifies the exact upstream CMSIS-DSP payload; this repository does not
restate it.

## Public symbol surface

The static library exports exactly the 45 functions declared in
`includes-api/`. Two symbols were reconciled during release preparation:

| Symbol | Baseline state | `v0.1.0` state |
| --- | --- | --- |
| `pk_compute_fft_f32` | defined with external linkage, never declared | declared in `pk_transform.h` |
| `pk_blackman_coefs_f32` | defined with external linkage, never declared | internal linkage (`static`) |

`pk_blackman_coefs_f32` is a legacy duplicate of the declared
`pk_blackman_window_f32` and had no callers. No existing public identifier was
renamed or removed. `tests/compile_symbol_smoke.sh` enforces the exact match
between exported symbols and header declarations.

## Behavior changes in the release foundation

Only one algorithmic source line changed relative to the audited baseline: the
QRS mask loop bounds in `pk_ecg_find_peaks_f32()` are now cast to `size_t`
before comparison. Both values are non-negative at that point, so the cast is
value-preserving and the emitted mask is unchanged. Everything else in this
release preparation is metadata, documentation, tests, CI, linkage scope, and
`(void)` parameter acknowledgements.
