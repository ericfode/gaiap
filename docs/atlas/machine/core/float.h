#pragma once
#include "types.h"

typedef union { double g; u64 q; } Double;
typedef union { float f; u32 d; } Single;

enum { NEAREST, DOWN, UP, ZERO };
#define QUIET_D 0x0008000000000000ull
#define QUIET_F 0x00400000u
#define NAN_D 0xfff8000000000000ull
#define NAN_F 0xffc00000u

INLINE u64 raw_d(double g) { return ((Double){ .g = g }).q; }
INLINE double from_raw_d(u64 q) { return ((Double){ .q = q }).g; }
INLINE u32 raw_f(float f) { return ((Single){ .f = f }).d; }
INLINE float from_raw_f(u32 d) { return ((Single){ .d = d }).f; }
INLINE int is_nan_d(u64 q) { return (q & ~(1ull << 63)) > 0x7ff0000000000000ull; }
INLINE int is_nan_f(u32 d) { return (d & ~(1u << 31)) > 0x7f800000u; }

static u64 nan_d(u64 a, u64 b) { return is_nan_d(a) ? a | QUIET_D : is_nan_d(b) ? b | QUIET_D : NAN_D; }
static u32 nan_f(u32 a, u32 b) { return is_nan_f(a) ? a | QUIET_F : is_nan_f(b) ? b | QUIET_F : NAN_F; }

INLINE u64 settled_d(double r, u64 a, u64 b) { return LIKELY(r == r) ? raw_d(r) : nan_d(a, b); }
INLINE u32 settled_f(float r, u32 a, u32 b) { return LIKELY(r == r) ? raw_f(r) : nan_f(a, b); }

#define OPERATION(name, sign) \
  INLINE u64 name##_d(u64 a, u64 b) { return settled_d(from_raw_d(a) sign from_raw_d(b), a, b); } \
  INLINE u32 name##_f(u32 a, u32 b) { return settled_f(from_raw_f(a) sign from_raw_f(b), a, b); }
OPERATION(plus, +)
OPERATION(minus, -)
OPERATION(times, *)
OPERATION(over, /)

INLINE u64 least_d(u64 a, u64 b) { return from_raw_d(a) < from_raw_d(b) ? a : b; }
INLINE u32 least_f(u32 a, u32 b) { return from_raw_f(a) < from_raw_f(b) ? a : b; }
INLINE u64 most_d(u64 a, u64 b) { return from_raw_d(a) > from_raw_d(b) ? a : b; }
INLINE u32 most_f(u32 a, u32 b) { return from_raw_f(a) > from_raw_f(b) ? a : b; }
INLINE u64 root_d(u64 a) { return settled_d(__builtin_sqrt(from_raw_d(a)), a, a); }
INLINE u32 root_f(u32 a) { return settled_f(__builtin_sqrtf(from_raw_f(a)), a, a); }

static const u8 relations[16] = { 2, 1, 3, 8, 13, 14, 12, 7, 10, 9, 11, 0, 5, 6, 4, 15 };
INLINE int compare_d(u64 a, u64 b, int how) {
  double x = from_raw_d(a), y = from_raw_d(b);
  return relations[how & 15] & (x < y ? 1 : x == y ? 2 : x > y ? 4 : 8);
}
INLINE int compare_f(u32 a, u32 b, int how) { return compare_d(raw_d(from_raw_f(a)), raw_d(from_raw_f(b)), how); }

static double rounded(double value, int how) {
  switch (how & 3) {
    case NEAREST: return __builtin_rint(value);
    case DOWN: return __builtin_floor(value);
    case UP: return __builtin_ceil(value);
    default: return __builtin_trunc(value);
  }
}

INLINE int rounding(void) { return cpu.mxcsr >> 13 & 3; }
INLINE int chosen(int imm) { return imm & 4 ? rounding() : imm & 3; }

static u64 round_d(u64 a, int imm) {
  double r = rounded(from_raw_d(a), chosen(imm));
  return is_nan_d(a) ? a | QUIET_D : (raw_d(r) & ~(1ull << 63)) | (a & 1ull << 63);
}
static u32 round_f(u32 a, int imm) {
  float r = (float)rounded(from_raw_f(a), chosen(imm));
  return is_nan_f(a) ? a | QUIET_F : (raw_f(r) & ~(1u << 31)) | (a & 1u << 31);
}

static u64 to_int(double value, int how, int size) {
  double whole = rounded(value, how), edge = size == 8 ? 9223372036854775808.0 : 2147483648.0;
  if (whole >= -edge && whole < edge) return (u64)(i64)whole;
  return size == 8 ? 1ull << 63 : 1u << 31;
}

static u64 grow_float(u32 a) {
  if (!is_nan_f(a)) return raw_d(from_raw_f(a));
  return (u64)(a >> 31) << 63 | 0x7ff8000000000000ull | (u64)(a & 0x3fffff) << 29;
}

static u32 shrink_double(u64 a) {
  if (!is_nan_d(a)) return raw_f((float)from_raw_d(a));
  return (u32)(a >> 63) << 31 | 0x7fc00000u | (u32)(a >> 29 & 0x3fffff);
}

typedef struct {
  int sign, power;
  u64 digits;
} Parts;

static Parts parts_of(u64 raw, int digits, int powers) {
  int power = raw >> digits & ((1 << powers) - 1), sign = raw >> (digits + powers) & 1;
  u64 low = raw & ((1ull << digits) - 1);
  if (power) return (Parts){ sign, power, low | 1ull << digits };
  int gap = __builtin_clzll(low) - (63 - digits);
  return (Parts){ sign, 1 - gap, low << gap };
}

static int leading(u128 value) {
  u64 high = value >> 64;
  return high ? __builtin_clzll(high) : 64 + __builtin_clzll((u64)value);
}

static u128 shift_sticky(u128 value, int by) {
  if (by <= 0) return value;
  if (by > 127) return value != 0;
  return value >> by | ((value & (((u128)1 << by) - 1)) != 0);
}

static int bumps(int how, int sign, int odd, u128 rest, u128 middle) {
  if (how == NEAREST) return rest > middle || (rest == middle && odd);
  return rest && how != ZERO && (how == UP) != sign;
}

static int saturates(int how, int sign) { return how == ZERO || (how == UP && sign) || (how == DOWN && !sign); }

static u64 packed(int sign, int power, u128 value, int digits, int powers, int how) {
  int gap = leading(value), top = (1 << powers) - 1;
  value <<= gap;
  power += 127 - gap;
  if (power < 1) value = shift_sticky(value, 1 - power), power = 0;
  int extra = 127 - digits;
  u64 whole = (u64)(value >> extra);
  u128 rest = value & (((u128)1 << extra) - 1), middle = (u128)1 << (extra - 1);
  whole += bumps(how, sign, whole & 1, rest, middle);
  u64 body = power ? ((u64)power << digits) + (whole - (1ull << digits)) : whole;
  if (power >= top || body >> digits >= (u64)top) body = ((u64)top << digits) - saturates(how, sign);
  return body | (u64)sign << (digits + powers);
}

static u64 fused(u64 x, u64 y, u64 z, int digits, int powers) {
  Parts a = parts_of(x, digits, powers), b = parts_of(y, digits, powers), c = parts_of(z, digits, powers);
  int bias = (1 << (powers - 1)) - 1, sign = a.sign ^ b.sign, up = 125 - 2 * digits, over = 125 - digits;
  u128 product = (u128)a.digits * b.digits << up, other = (u128)c.digits << over;
  int power = a.power + b.power - bias - 2 * digits - up, theirs = c.power - digits - over;
  int base = MOST(power, theirs);
  product = shift_sticky(product, base - power);
  other = shift_sticky(other, base - theirs);
  if (sign == c.sign) return packed(sign, base, product + other, digits, powers, NEAREST);
  if (product == other) return 0;
  int ours = product > other;
  return packed(ours ? sign : c.sign, base, ours ? product - other : other - product, digits, powers, NEAREST);
}

INLINE int is_plain_d(u64 a) { return (a >> 52 & 2047) != 2047 && a << 1; }
INLINE int is_plain_f(u32 a) { return (a >> 23 & 255) != 255 && a << 1; }

static u64 fuse_d(u64 x, u64 y, u64 z) {
  if (is_plain_d(x) && is_plain_d(y) && is_plain_d(z)) return fused(x, y, z, 52, 11);
  if (is_nan_d(x) || is_nan_d(y) || is_nan_d(z)) return is_nan_d(x) ? x | QUIET_D : nan_d(y, z);
  u64 product = times_d(x, y);
  return is_plain_d(x) && is_plain_d(y) ? (z << 1 ? z : product) : plus_d(product, z);
}

static u32 fuse_f(u32 x, u32 y, u32 z) {
  if (is_plain_f(x) && is_plain_f(y) && is_plain_f(z)) return (u32)fused(x, y, z, 23, 8);
  if (is_nan_f(x) || is_nan_f(y) || is_nan_f(z)) return is_nan_f(x) ? x | QUIET_F : nan_f(y, z);
  u32 product = times_f(x, y);
  return is_plain_f(x) && is_plain_f(y) ? (z << 1 ? z : product) : plus_f(product, z);
}

static u32 half_to_float(u16 h) {
  u32 sign = (u32)(h & 0x8000) << 16, power = h >> 10 & 31, low = h & 1023;
  if (power == 31) return sign | 0x7f800000u | low << 13 | (low ? QUIET_F : 0);
  if (power) return sign | (power + 112) << 23 | low << 13;
  return sign | raw_f((float)low * 0x1p-24f);
}

static u16 float_to_half(u32 f, int how) {
  u32 sign = f >> 16 & 0x8000, body = f & 0x7fffffff;
  if (body > 0x7f800000u) return sign | 0x7e00 | (body >> 13 & 0x1ff);
  if (body == 0x7f800000u) return sign | 0x7c00;
  int up = how == NEAREST ? 0 : how == UP ? !sign : how == DOWN ? sign != 0 : 0;
  double scaled = (double)from_raw_f(body);
  int power = (int)(body >> 23) - 127;
  int unit = MOST(power, -14) - 10;
  double steps = scaled * from_raw_d((u64)(1023 - unit) << 52);
  double whole = how == NEAREST ? __builtin_rint(steps) : up ? __builtin_ceil(steps) : __builtin_floor(steps);
  u32 result = body ? (u32)whole + ((u32)(MOST(power, -14) + 14) << 10) : 0;
  if (body && result >= 0x7c00) return sign | (how == NEAREST || up ? 0x7c00 : 0x7bff);
  return sign | result;
}
