# Ownership

Ambiq maintains this repository and owns the release decision for
`nsx-physiokit`.

The module is a self-contained algorithm library. It owns:

- the `pk_*` public API in `includes-api/` and its implementation in `src/`;
- the `nsx_physiokit` CMake target, the `nsx::physiokit` alias, and the
  `physiokit` export name;
- `nsx-module.yaml`, the version surfaces, and the release automation.

The module does **not** own, and does not release:

- `helia-dsp`, CMSIS-DSP, or `arm_math.h`. Kernel behavior, numerical results,
  and Arm's licensing are owned by the `helia-dsp` project and by Arm.
- `nsx-core`, `nsx-ambiq-sdk`, AmbiqSuite, or any board-support layer.
  `nsx-physiokit` deliberately does not depend on them.
- The legacy `AmbiqAI/ns-physiokit` repository. It remains the lineage record
  only; changes there are not propagated automatically.
- The neuralSPOT-X registry. It is a downstream consumer and is not modified by
  this repository's release automation.

Applications own board startup, memory placement, buffer lifetimes, and any
logging sink installed with `pk_set_log_sink()`. The module allocates nothing;
every `state`, `wBuffer`, and output pointer is caller-provided.

Release qualification requires review from an `nsx-physiokit` maintainer and a
successful CI run for the exact commit being tagged.
