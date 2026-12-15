/*
 * This copyright notice applies to this header file only:
 *
 * Copyright (c) 2016
 *
 * Permission is hereby granted, free of charge, to any person
 * obtaining a copy of this software and associated documentation
 * files (the "Software"), to deal in the Software without
 * restriction, including without limitation the rights to use,
 * copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the software, and to permit persons to whom the
 * software is furnished to do so, subject to the following
 * conditions:
 *
 * The above copyright notice and this permission notice shall be
 * included in all copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
 * EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
 * OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
 * NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
 * HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
 * WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
 * FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
 * OTHER DEALINGS IN THE SOFTWARE.
 */

/* FFmpeg 9.1 added CUDA array types after ffmpeg-sys-fframes 9.0 generated its stubs.
 * Source https://github.com/FFmpeg/nv-codec-headers/blob/master/include/ffnvcodec/dynlink_cuda.h
 * Subset for the 9.1 libavutil ABI. No CUDA runtime or device code. */
#include <stddef.h>
typedef struct CUarray_st            *CUarray;
typedef enum CUarray_format_enum {
    CU_AD_FORMAT_UNSIGNED_INT8  = 0x01,
    CU_AD_FORMAT_UNSIGNED_INT16 = 0x02,
    CU_AD_FORMAT_UNSIGNED_INT32 = 0x03,
    CU_AD_FORMAT_SIGNED_INT8    = 0x08,
    CU_AD_FORMAT_SIGNED_INT16   = 0x09,
    CU_AD_FORMAT_SIGNED_INT32   = 0x0a,
    CU_AD_FORMAT_HALF           = 0x10,
    CU_AD_FORMAT_FLOAT          = 0x20,
    CU_AD_FORMAT_NV12           = 0xb0,
    CU_AD_FORMAT_P016           = 0xa1,
    CU_AD_FORMAT_NV16           = 0xa2,
    CU_AD_FORMAT_P216           = 0xa4,
    CU_AD_FORMAT_YUV444_8BIT_SEMIPLANAR  = 0xb4,
    CU_AD_FORMAT_YUV444_16BIT_SEMIPLANAR = 0xb5,
    CU_AD_FORMAT_UINT8_PLANAR_420        = 0x59,
    CU_AD_FORMAT_UINT16_PLANAR_420       = 0x5a,
    CU_AD_FORMAT_UINT8_PLANAR_422        = 0x5b,
    CU_AD_FORMAT_UINT16_PLANAR_422       = 0x5c,
    CU_AD_FORMAT_UINT8_PLANAR_444        = 0x5d,
    CU_AD_FORMAT_UINT16_PLANAR_444       = 0x5e,
} CUarray_format;
typedef struct CUDA_ARRAY3D_DESCRIPTOR_st {
    size_t Width;
    size_t Height;
    size_t Depth;

    CUarray_format Format;
    unsigned int NumChannels;
    unsigned int Flags;
} CUDA_ARRAY3D_DESCRIPTOR;

