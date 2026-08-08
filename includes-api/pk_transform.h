/**
 * @file pk_transform.h
 * @author Adam Page (adam.page@ambiq.com)
 * @brief PhysioKit: Transforms
 * @version 1.0
 * @date 2023-12-13
 *
 * @copyright Copyright (c) 2023
 *
 */

#ifndef __PK_TRANSFORM_H
#define __PK_TRANSFORM_H

#ifdef __cplusplus
extern "C"
{
#endif

#include "arm_math.h"

/**
 * @brief Rescale a signal to a new range
 *
 * @param pSrc Source signal
 * @param oldMin Old minimum value
 * @param oldMax Old maximum value
 * @param newMin New minimum value
 * @param newMax New maximum value
 * @param blockSize Block size
 * @param clip Clip values to new range
 * @param pRst Result signal
 * @return uint32_t
 */
uint32_t
rescale_signal_f32(
    float32_t *pSrc,
    float32_t oldMin,
    float32_t oldMax,
    float32_t newMin,
    float32_t newMax,
    uint32_t blockSize,
    uint8_t clip,
    float32_t *pRst
);

/**
 * @brief Compute the forward real FFT of a signal
 *
 * @param fftCtx Initialized CMSIS-DSP real FFT instance
 * @param pSrc Source signal, at least fftCtx->fftLenRFFT samples
 * @param pDst Destination spectrum, at least fftCtx->fftLenRFFT samples
 * @param fftLen Unused; the transform length comes from fftCtx
 * @return uint32_t Result code
 */
uint32_t
pk_compute_fft_f32(arm_rfft_fast_instance_f32 *fftCtx, float32_t *pSrc, float32_t *pDst, uint32_t fftLen);

#ifdef __cplusplus
}
#endif

#endif // __PK_TRANSFORM_H
