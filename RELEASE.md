# Release policy

## `v0.1.0`

`v0.1.0` is the first coherent semantic release of this repository. The module
metadata already claimed `0.1.0`, but there were no tags, no published
releases, no license, and no provenance, so the version had nothing behind it.
This release makes the version mean something.

`0.1.0` rather than `1.0.0` is deliberate. The `pk_*` API is a preserved port
of a legacy library, four declared entry points are not implemented, and
nothing has been qualified on hardware. That is a usable first public contract,
not a stability promise.

## Version coherence

`version.txt` is the release source of truth. Three surfaces must agree and are
checked by `tests/test_release_foundation.py`:

| Surface | Location |
| --- | --- |
| Release version | `version.txt` |
| Module metadata | `module.version` in `nsx-module.yaml` |
| Standalone CMake project | `project(nsx_physiokit VERSION ... LANGUAGES C)` |

A nested NSX build reads the version from `version.txt` and publishes it as
`NSX_PHYSIOKIT_VERSION`, so there is no fourth literal to drift.

## Scope

This release includes:

- The `pk_*` ECG, PPG, respiration, IMU, HRV, filtering, interpolation,
  sorting, transform, math, and logging-sink API, unchanged in behavior.
- An exported symbol surface that exactly matches the public headers.
- Warning-clean compilation under `-Wall -Wextra -Werror` for Arm GCC,
  Armclang, and ATfE.
- Standalone and nested CMake semantics with a guarded `project()` call.
- License, notice, provenance, ownership, compatibility, API status, catalog,
  and immutable archive-release metadata.

This release does **not** include:

- implementations of the four non-functional entry points listed in
  `docs/api-status.md`;
- any algorithm change, new public API, or renamed public identifier;
- on-target runtime qualification on any board;
- registry promotion;
- publication of a tag or GitHub release by this pull request.

## Compatibility surfaces

For future changes, treat the following as the compatibility contract:

- the `pk_*` function names, signatures, and return-code conventions;
- the public struct layouts in `includes-api/`, except `hrv_fd_metrics_t`,
  which `docs/api-status.md` explicitly excludes;
- the documented behavior of the four non-functional entry points;
- the `pk_set_log_sink()` ownership and threading contract;
- the `nsx::physiokit` target name, its `physiokit` export name, and the
  `helia-dsp` dependency.

Use patch releases for fixes that preserve those surfaces, minor releases for
additive compatible changes — including implementing any of the four stubs,
because that changes documented behavior — and major releases for breaking
changes.

## Dependency policy

`nsx-physiokit` requires `nsx::helia_dsp`. `v0.1.0` is qualified against
`helia-dsp` `v1.0.0` (`07a11b73f1181201edcaee9c9453b51dfecf4dcc`). Moving to a
`helia-dsp` release that changes `arm_math.h` or CMSIS-DSP kernel behavior
requires re-running the compile and symbol qualification and recording the new
pin in `PROVENANCE.md`.

## Immutable publication

The release workflow is manual by design. A maintainer supplies the expected
version; the workflow verifies that the checked-out commit is exactly
`origin/main`, that `version.txt` matches the requested version, that
`nsx-module.yaml` and `CMakeLists.txt` agree, that the version is valid semver,
and that the exact commit already passed CI. It refuses to retarget an existing
tag by default, creates an annotated `vMAJOR.MINOR.PATCH` tag, and uploads
`nsx-physiokit-VERSION.tar.gz` plus its SHA-256 checksum.

If archive or asset publication fails after the tag is created, rerun the
workflow with `retry_existing_tag: true`. Retry is accepted only when the
existing tag is annotated, its peeled release commit is an ancestor of the
current qualified `main`, carries the requested version, and its tag object is
unchanged. Ordinary publication still targets the exact current `main`
commit. The workflow never moves, deletes, or recreates a tag. Existing release
notes are preserved; only the named archive and checksum assets are replaced
(`gh release upload --clobber`).
Archive creation and verification use files rather than pipelines so
`pipefail`/SIGPIPE cannot turn a valid archive into a false failure.

The workflow is the only supported publication path. Tags are immutable: a
mistake is corrected with a new patch version, never by moving a tag.
