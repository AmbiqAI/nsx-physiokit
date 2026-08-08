# Changelog

All notable changes to the `nsx-physiokit` module are documented here.

## [0.1.0] - 2026-08-06

First coherent semantic release of the NSX PhysioKit module.

### Added

- Release identity: `version.txt` as the version source of truth, checked
  against `nsx-module.yaml` and the standalone `project()` version.
- `LICENSE` (BSD-3-Clause) and `NOTICE`, stating that all `pk_*` sources are
  Ambiq-authored and that CMSIS-DSP is consumed through `helia-dsp` rather than
  vendored.
- `PROVENANCE.md` with the exact legacy lineage
  (`AmbiqAI/ns-physiokit@b6eaf54fe186671e40cb3294131c52842dd64746`), the
  file-level correspondence at the audited baseline, and the `helia-dsp`
  `v1.0.0` (`07a11b73f1181201edcaee9c9453b51dfecf4dcc`) dependency pin.
- `RELEASE.md`, `OWNERS.md`, `CATALOG.md`, `docs/compatibility.md`, and
  `docs/api-status.md`.
- `pk_compute_fft_f32()` declaration in `pk_transform.h`. The function was
  already defined and exported; it now has a prototype.
- Host release-foundation tests and a compile/symbol smoke script covering
  Arm GCC, Armclang, and ATfE.
- Pinned CI and a manual, immutable annotated-tag release workflow.

### Changed

- `project()` runs only when this directory is the top-level CMake source, so a
  nested NSX `add_subdirectory()` no longer resets the consuming project's
  identity, version, language, or toolchain state. Standalone configuration
  keeps `project(nsx_physiokit VERSION 0.1.0 LANGUAGES C)`.
- Standalone configuration can now supply the required `nsx::helia_dsp` target
  through the optional `NSX_PHYSIOKIT_HELIA_DSP_SOURCE_DIR` variable instead of
  failing with no way forward. NSX builds are unaffected.
- `pk_blackman_coefs_f32()` now has internal linkage. It was exported without a
  declaration, had no callers, and is superseded by the declared
  `pk_blackman_window_f32()`.
- `nsx-module.yaml` declares the BSD-3-Clause license and the current
  qualification phase.

### Fixed

- Signed/unsigned comparison in the QRS mask loop of
  `pk_ecg_find_peaks_f32()`. Both bounds are non-negative at that point, so the
  cast is value-preserving and the emitted mask is unchanged.
- The sources now build clean under `-Wall -Wextra -Werror` on Arm GCC,
  Armclang, and ATfE.

### Documented, not implemented

Four declared entry points perform no work and return `1` in `v0.1.0`. This is
the documented contract and is enforced by tests, not a defect:

- `pk_resample_signal_f32`
- `pk_resample_categorical_u32`
- `pk_ecg_derive_respiratory_rate`
- `pk_hrv_compute_freq_metrics_from_rr_intervals`

See `docs/api-status.md`. Implementing any of them is a minor release.

The `pk_set_log_sink()` initialization and threading contract is now stated on
the declaration and in the README: the sink is process-wide, zero-initialized
state and registration is neither thread nor interrupt safe.

### Not included

- No algorithm changes, no new public API, and no renamed or removed public
  identifiers.
- No on-target runtime qualification. `v0.1.0` is qualified by compile and
  symbol checks only.
- No implementation of the four non-functional entry points.
- No registry promotion, and no tag or GitHub release published by this pull
  request.

[0.1.0]: https://github.com/AmbiqAI/nsx-physiokit/releases/tag/v0.1.0
