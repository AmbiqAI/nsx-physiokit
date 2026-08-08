/**
 * @file api_contract.c
 * @brief Runtime contract check for the non-functional nsx-physiokit v0.1.0 API.
 *
 * Links against the real nsx-physiokit objects and asserts that each of the
 * four declared-but-not-implemented entry points returns 1 and leaves its
 * output buffer byte-for-byte untouched.
 *
 * CMSIS-DSP is deliberately NOT linked here. This program only calls entry
 * points that invoke no CMSIS-DSP kernel, so the kernels are satisfied by trap
 * stubs below. Any accidental use of a real algorithm path aborts loudly rather
 * than silently validating against fake DSP.
 */

#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "pk_ecg.h"
#include "pk_filter.h"
#include "pk_hrv.h"

static int g_failures = 0;

#define CHECK(condition, message)                                              \
    do                                                                         \
    {                                                                          \
        if (!(condition))                                                      \
        {                                                                      \
            fprintf(stderr, "FAIL: %s\n", (message));                          \
            g_failures++;                                                      \
        }                                                                      \
    } while (0)

/* ------------------------------------------------------------------------- */
/* CMSIS-DSP trap stubs. Reaching any of these is a test bug, not a pass.     */
/* ------------------------------------------------------------------------- */

static void
pk_test_trap(const char *symbol)
{
    fprintf(stderr, "FATAL: %s was called; this program must not reach DSP kernels\n", symbol);
    abort();
}

#define TRAP_STUB(name, signature)                                             \
    void name signature { pk_test_trap(#name); }

TRAP_STUB(arm_abs_f32, (const float32_t *a, float32_t *b, uint32_t c))
TRAP_STUB(arm_fill_f32, (float32_t a, float32_t *b, uint32_t c))
TRAP_STUB(arm_max_f32, (const float32_t *a, uint32_t b, float32_t *c, uint32_t *d))
TRAP_STUB(arm_mean_f32, (const float32_t *a, uint32_t b, float32_t *c))
TRAP_STUB(arm_offset_f32, (const float32_t *a, float32_t b, float32_t *c, uint32_t d))
TRAP_STUB(arm_rms_f32, (const float32_t *a, uint32_t b, float32_t *c))
TRAP_STUB(arm_scale_f32, (const float32_t *a, float32_t b, float32_t *c, uint32_t d))
TRAP_STUB(arm_std_f32, (const float32_t *a, uint32_t b, float32_t *c))
TRAP_STUB(arm_sub_f32, (const float32_t *a, const float32_t *b, float32_t *c, uint32_t d))
TRAP_STUB(arm_dot_prod_f32,
          (const float32_t *a, const float32_t *b, uint32_t c, float32_t *d))
TRAP_STUB(arm_biquad_cascade_df1_f32,
          (const arm_biquad_casd_df1_inst_f32 *a, const float32_t *b, float32_t *c,
           uint32_t d))
TRAP_STUB(arm_biquad_cascade_df1_init_f32,
          (arm_biquad_casd_df1_inst_f32 *a, uint8_t b, const float32_t *c, float32_t *d))
TRAP_STUB(arm_rfft_fast_f32,
          (const arm_rfft_fast_instance_f32 *a, float32_t *b, float32_t *c,
           uint8_t d))

float32_t
arm_cos_f32(float32_t x)
{
    (void)x;
    pk_test_trap("arm_cos_f32");
    return 0.0f;
}

/* ------------------------------------------------------------------------- */
/* Contract checks                                                            */
/* ------------------------------------------------------------------------- */

#define SENTINEL_BYTE 0xA5

static int
is_untouched(const void *buffer, size_t size)
{
    const unsigned char *bytes = (const unsigned char *)buffer;
    for (size_t i = 0; i < size; ++i)
    {
        if (bytes[i] != SENTINEL_BYTE)
        {
            return 0;
        }
    }
    return 1;
}

static void
check_pk_resample_signal_f32(void)
{
    float32_t input[8];
    float32_t output[8];

    memset(input, SENTINEL_BYTE, sizeof(input));
    memset(output, SENTINEL_BYTE, sizeof(output));

    CHECK(pk_resample_signal_f32(input, output, 8, 2, 3) == 1,
          "pk_resample_signal_f32 must return 1 in v0.1.0");
    CHECK(is_untouched(output, sizeof(output)),
          "pk_resample_signal_f32 must not write its output buffer");
}

static void
check_pk_resample_categorical_u32(void)
{
    uint32_t input[8];
    uint32_t output[8];

    memset(input, SENTINEL_BYTE, sizeof(input));
    memset(output, SENTINEL_BYTE, sizeof(output));

    CHECK(pk_resample_categorical_u32(input, output, 8, 2, 3) == 1,
          "pk_resample_categorical_u32 must return 1 in v0.1.0");
    CHECK(is_untouched(output, sizeof(output)),
          "pk_resample_categorical_u32 must not write its output buffer");
}

static void
check_pk_ecg_derive_respiratory_rate(void)
{
    uint32_t peaks[4];
    uint32_t rr[4];
    float32_t resp_rate;

    memset(peaks, SENTINEL_BYTE, sizeof(peaks));
    memset(rr, SENTINEL_BYTE, sizeof(rr));
    memset(&resp_rate, SENTINEL_BYTE, sizeof(resp_rate));

    CHECK(pk_ecg_derive_respiratory_rate(peaks, rr, 4, 100, &resp_rate) == 1,
          "pk_ecg_derive_respiratory_rate must return 1 in v0.1.0");
    CHECK(is_untouched(&resp_rate, sizeof(resp_rate)),
          "pk_ecg_derive_respiratory_rate must not write *respRate");
}

static void
check_pk_hrv_compute_freq_metrics(void)
{
    uint32_t rr[4];
    uint8_t mask[4];
    union {
        max_align_t alignment;
        uint8_t bytes[8];
    } storage;

    memset(rr, SENTINEL_BYTE, sizeof(rr));
    memset(mask, 0, sizeof(mask));
    memset(storage.bytes, SENTINEL_BYTE, sizeof(storage.bytes));

    CHECK(pk_hrv_compute_freq_metrics_from_rr_intervals(
              rr, 4, mask, (hrv_fd_metrics_t *)storage.bytes) == 1,
          "pk_hrv_compute_freq_metrics_from_rr_intervals must return 1 in v0.1.0");
    CHECK(is_untouched(storage.bytes, sizeof(storage.bytes)),
          "pk_hrv_compute_freq_metrics_from_rr_intervals must not write *metrics");
}

int
main(void)
{
    check_pk_resample_signal_f32();
    check_pk_resample_categorical_u32();
    check_pk_ecg_derive_respiratory_rate();
    check_pk_hrv_compute_freq_metrics();

    if (g_failures != 0)
    {
        fprintf(stderr, "%d non-functional API contract check(s) failed\n", g_failures);
        return 1;
    }

    printf("OK: all four non-functional v0.1.0 entry points honour their contract\n");
    return 0;
}
