#pragma once
#include "types.h"

#ifdef __wasm__
#define HELPER __attribute__((used))

typedef union {
  i128 whole;
  u64 q[2];
} Double128;

HELPER i128 __ashlti3(i128 value, int by) {
  Double128 a = { .whole = value };
  if (by & 64) a.q[1] = a.q[0] << (by & 63), a.q[0] = 0;
  else if (by) a.q[1] = a.q[1] << by | a.q[0] >> (64 - by), a.q[0] <<= by;
  return a.whole;
}

HELPER i128 __lshrti3(i128 value, int by) {
  Double128 a = { .whole = value };
  if (by & 64) a.q[0] = a.q[1] >> (by & 63), a.q[1] = 0;
  else if (by) a.q[0] = a.q[0] >> by | a.q[1] << (64 - by), a.q[1] >>= by;
  return a.whole;
}

HELPER i128 __multi3(i128 a, i128 b) {
  Double128 x = { .whole = a }, y = { .whole = b }, r;
  u64 al = (u32)x.q[0], ah = x.q[0] >> 32, bl = (u32)y.q[0], bh = y.q[0] >> 32;
  u64 ll = al * bl, lh = al * bh, hl = ah * bl, middle = (ll >> 32) + (u32)lh + (u32)hl;
  r.q[0] = middle << 32 | (u32)ll;
  r.q[1] = ah * bh + (lh >> 32) + (hl >> 32) + (middle >> 32) + x.q[1] * y.q[0] + x.q[0] * y.q[1];
  return r.whole;
}
#endif
