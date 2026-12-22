#pragma once
#include "types.h"

enum { SUM, DIFFERENCE, RESULT, GIVEN };
enum { CF = 1, PF = 4, AF = 16, ZF = 64, SF = 128, TF = 256, DF = 1024, OF = 2048, STATUS = CF | PF | AF | ZF | SF | OF };
enum { CARRY = 1, OVERFLOW = 2, HALF = 4 };

INLINE u32 above(int size) { return 64 - size * 8; }

INLINE void keep(u32 kind, u64 a, u64 b, int size) {
  cpu.kind = kind;
  cpu.shift = above(size);
  cpu.a = a << above(size);
  cpu.b = b << above(size);
}

INLINE void keep_result(u64 result, u32 extra, int size) {
  cpu.kind = RESULT;
  cpu.shift = above(size);
  cpu.a = result << above(size);
  cpu.b = extra;
}

INLINE void keep_given(u64 bits) {
  cpu.kind = GIVEN;
  cpu.a = bits;
}

INLINE u64 last_result(void) { return cpu.kind == DIFFERENCE ? cpu.a - cpu.b : cpu.kind == SUM ? cpu.a + cpu.b : cpu.a; }

INLINE int carry(void) {
  if (LIKELY(cpu.kind == DIFFERENCE)) return cpu.a < cpu.b;
  if (cpu.kind == SUM) return cpu.a + cpu.b < cpu.a;
  return (cpu.kind == RESULT ? cpu.b : cpu.a) & 1;
}

INLINE int zero(void) {
  if (LIKELY(cpu.kind == DIFFERENCE)) return cpu.a == cpu.b;
  if (UNLIKELY(cpu.kind == GIVEN)) return cpu.a >> 6 & 1;
  return last_result() == 0;
}

INLINE int sign(void) {
  if (UNLIKELY(cpu.kind == GIVEN)) return cpu.a >> 7 & 1;
  return last_result() >> 63;
}

INLINE int overflow(void) {
  if (cpu.kind == DIFFERENCE) return ((cpu.a ^ cpu.b) & (cpu.a ^ (cpu.a - cpu.b))) >> 63;
  if (cpu.kind == SUM) return (~(cpu.a ^ cpu.b) & (cpu.a ^ (cpu.a + cpu.b))) >> 63;
  return (cpu.kind == RESULT ? cpu.b >> 1 : cpu.a >> 11) & 1;
}

static int parity(void) {
  if (cpu.kind == GIVEN) return cpu.a >> 2 & 1;
  return !(__builtin_popcount(last_result() >> cpu.shift & 255) & 1);
}

static int half_carry(void) {
  if (cpu.kind == GIVEN) return cpu.a >> 4 & 1;
  if (cpu.kind == RESULT) return cpu.b >> 2 & 1;
  return (cpu.a ^ cpu.b ^ last_result()) >> cpu.shift >> 4 & 1;
}

INLINE int below_or_equal(void) {
  if (LIKELY(cpu.kind == DIFFERENCE)) return cpu.a <= cpu.b;
  return carry() | zero();
}

INLINE int less(void) {
  if (LIKELY(cpu.kind == DIFFERENCE)) return (i64)cpu.a < (i64)cpu.b;
  return sign() != overflow();
}

INLINE int less_or_equal(void) {
  if (LIKELY(cpu.kind == DIFFERENCE)) return (i64)cpu.a <= (i64)cpu.b;
  return zero() | (sign() != overflow());
}

INLINE int holds_true(int condition) {
  switch (condition) {
    case 0: return overflow();
    case 1: return !overflow();
    case 2: return carry();
    case 3: return !carry();
    case 4: return zero();
    case 5: return !zero();
    case 6: return below_or_equal();
    case 7: return !below_or_equal();
    case 8: return sign();
    case 9: return !sign();
    case 10: return parity();
    case 11: return !parity();
    case 12: return less();
    case 13: return !less();
    case 14: return less_or_equal();
    default: return !less_or_equal();
  }
}

static int satisfied(int condition) { return holds_true(condition); }

static u64 status(void) {
  if (cpu.kind == GIVEN) return cpu.a & STATUS;
  return carry() * CF | parity() * PF | half_carry() * AF | zero() * ZF | sign() * SF | overflow() * OF;
}

static u64 all_flags(void) { return status() | 0x202 | (cpu.step < 0 ? DF : 0); }

static void set_all_flags(u64 bits) {
  keep_given(bits & STATUS);
  cpu.step = bits & DF ? -1 : 1;
}

INLINE void change(u64 mask, u64 bits) { keep_given((status() & ~mask) | bits); }
