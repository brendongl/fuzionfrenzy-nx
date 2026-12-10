#pragma once
#include <arm_neon.h>

using __m128i = uint8x16_t;

inline __m128i _mm_setzero_si128() { return vdupq_n_u8(0); }
inline __m128i _mm_loadu_si128(const __m128i* p) { return vld1q_u8(reinterpret_cast<const uint8_t*>(p)); }
inline __m128i _mm_or_si128(__m128i a, __m128i b) { return vorrq_u8(a, b); }
inline __m128i _mm_xor_si128(__m128i a, __m128i b) { return veorq_u8(a, b); }
inline int _mm_testz_si128(__m128i a, __m128i b) { return vmaxvq_u8(vandq_u8(a, b)) == 0; }
