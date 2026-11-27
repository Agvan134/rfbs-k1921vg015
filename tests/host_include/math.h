/* Minimal declarations for freestanding Windows host tests only.
   Actual math functions are supplied by Python callbacks; firmware uses newlib. */
#ifndef RFBS_HOST_MATH_H
#define RFBS_HOST_MATH_H
#define isfinite(x) __builtin_isfinite(x)
float sqrtf(float);
float acosf(float);
#endif
