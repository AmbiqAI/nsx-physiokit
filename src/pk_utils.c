/**
 * @file pk_utils.c
 * @author Adam Page (adam.page@ambiq.com)
 * @brief PhysioKit: Utility functions
 * @version 1.0
 * @date 2023-12-13
 *
 * @copyright Copyright (c) 2023
 *
 */

#include "pk_utils.h"

static pk_log_sink_t s_log_sink;

void pk_set_log_sink(const pk_log_sink_t *sink)
{
    if (sink == NULL)
    {
        s_log_sink.log_f32 = NULL;
        s_log_sink.log_u32 = NULL;
        s_log_sink.context = NULL;
        return;
    }

    s_log_sink = *sink;
}

void print_array_f32(const float32_t *arr, size_t len, const char *name)
{
    if (s_log_sink.log_f32 != NULL)
    {
        s_log_sink.log_f32(s_log_sink.context, arr, len, name);
    }
}

void print_array_u32(const uint32_t *arr, size_t len, const char *name)
{
    if (s_log_sink.log_u32 != NULL)
    {
        s_log_sink.log_u32(s_log_sink.context, arr, len, name);
    }
}
