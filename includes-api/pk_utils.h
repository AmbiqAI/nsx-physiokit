/**
 * @file pk_utils.h
 * @author Adam Page (adam.page@ambiq.com)
 * @brief PhysioKit: Utility functions
 * @version 1.0
 * @date 2023-12-13
 *
 * @copyright Copyright (c) 2023
 *
 */

#ifndef __PK_UTILS_H
#define __PK_UTILS_H

#ifdef __cplusplus
extern "C" {
#endif

#include <stddef.h>
#include <stdint.h>
#include "arm_math.h"

typedef void (*pk_log_f32_array_fn_t)(
    void *context,
    const float32_t *arr,
    size_t len,
    const char *name
);

typedef void (*pk_log_u32_array_fn_t)(
    void *context,
    const uint32_t *arr,
    size_t len,
    const char *name
);

typedef struct {
    pk_log_f32_array_fn_t log_f32;
    pk_log_u32_array_fn_t log_u32;
    void *context;
} pk_log_sink_t;

/**
 * @brief Register optional logging callbacks for PhysioKit debug helpers.
 *
 * Passing NULL clears the registered sink and makes the print helpers no-ops.
 *
 * Initialization and threading contract:
 * - The sink is process-wide module state, not per-context state. There is one
 *   sink for all PhysioKit callers in a link unit.
 * - No initialization call is required. Before the first pk_set_log_sink()
 *   call the sink has static storage duration and is zero initialized, so
 *   print_array_f32() and print_array_u32() are no-ops.
 * - This function is not thread safe or interrupt safe. It copies the sink
 *   struct without synchronization, so a concurrent print_array_* call can
 *   observe a partially updated sink. Register the sink once during
 *   single-threaded startup, before any thread or ISR calls a print helper,
 *   and do not swap sinks while logging can run.
 * - The sink pointer itself is not retained; the struct contents are copied.
 *   The `context` pointer is stored as is and must outlive the registration.
 * - Callbacks are invoked synchronously on the caller's thread or ISR, so they
 *   must be safe for that context.
 *
 * @param sink Logging sink to copy, or NULL to disable logging
 */
void
pk_set_log_sink(const pk_log_sink_t *sink);

/**
 * @brief Print a float32_t array
 *
 * Dispatches to the registered sink, or does nothing when no sink is set.
 * Runs synchronously on the calling thread or ISR.
 *
 * @param arr Array to print
 * @param len Length of array
 * @param name Name of array
 */
void
print_array_f32(const float32_t *arr, size_t len, const char *name);

/**
 * @brief Print a uint32_t array
 *
 * Dispatches to the registered sink, or does nothing when no sink is set.
 * Runs synchronously on the calling thread or ISR.
 *
 * @param arr Array to print
 * @param len Length of array
 * @param name Name of array
 */
void
print_array_u32(const uint32_t *arr, size_t len, const char *name);

#ifdef __cplusplus
}
#endif

#endif // __PK_UTILS_H
