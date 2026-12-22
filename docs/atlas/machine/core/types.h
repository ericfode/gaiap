#pragma once
#include <stddef.h>
#include <stdint.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t i8;
typedef int16_t i16;
typedef int32_t i32;
typedef int64_t i64;
typedef unsigned __int128 u128;
typedef __int128 i128;
typedef uintptr_t uptr;
typedef u16 __attribute__((aligned(1), may_alias)) loose16;
typedef u32 __attribute__((aligned(1), may_alias)) loose32;
typedef u64 __attribute__((aligned(1), may_alias)) loose64;

#define INLINE static inline __attribute__((always_inline))
#define COLD static __attribute__((noinline))
#define LIKELY(x) __builtin_expect(!!(x), 1)
#define UNLIKELY(x) __builtin_expect(!!(x), 0)
#define COUNT(list) (sizeof(list) / sizeof *(list))
#define LEAST(a, b) ((a) < (b) ? (a) : (b))
#define MOST(a, b) ((a) > (b) ? (a) : (b))
#define copy(to, from, size) __builtin_memcpy(to, from, size)
#define shift_bytes(to, from, size) __builtin_memmove(to, from, size)
#define fill(to, byte, size) __builtin_memset(to, byte, size)

typedef union {
  u8 b[16];
  u16 w[8];
  u32 d[4];
  u64 q[2];
  i8 B[16];
  i16 W[8];
  i32 D[4];
  i64 Q[2];
  float f[4];
  double g[2];
} Half;

typedef union {
  Half h[2];
  u8 b[32];
  u16 w[16];
  u32 d[8];
  u64 q[4];
  float f[8];
  double g[4];
} Vec;

typedef struct Insn Insn;
typedef Insn *(*Run)(Insn *i);
struct Insn {
  Run run;
  union {
    Insn *link;
    const void *with;
  };
  u8 dst, src, base, index, scale, size, other, width, mode, length, step, kind, fast;
  i64 disp, imm;
  u64 next;
};

enum { RAX, RCX, RDX, RBX, RSP, RBP, RSI, RDI, R8, R9, R10, R11, R12, R13, R14, R15, NONE, FS, GS, TEMP, SLOTS };
enum { MEMORY = 1, LEGACY = 2, LOOSE = 4 };

static struct {
  u64 r[SLOTS];
  u64 a, b;
  u32 kind, shift;
  i64 step;
  u64 rip;
  u32 mxcsr;
  Vec v[16];
} cpu;

INLINE u64 peek(const void *at, int size) {
  switch (size) {
    case 1: return *(const u8 *)at;
    case 2: return *(const loose16 *)at;
    case 4: return *(const loose32 *)at;
    default: return *(const loose64 *)at;
  }
}

INLINE void poke(void *at, u64 value, int size) {
  switch (size) {
    case 1: *(u8 *)at = (u8)value; break;
    case 2: *(loose16 *)at = (u16)value; break;
    case 4: *(loose32 *)at = (u32)value; break;
    default: *(loose64 *)at = value;
  }
}

INLINE u64 get(int r, int size) {
  switch (size) {
    case 1: return ((u8 *)cpu.r)[r];
    case 2: return (u16)cpu.r[r];
    case 4: return (u32)cpu.r[r];
    default: return cpu.r[r];
  }
}

INLINE void put(int r, u64 value, int size) {
  switch (size) {
    case 1: ((u8 *)cpu.r)[r] = (u8)value; break;
    case 2: *(u16 *)&cpu.r[r] = (u16)value; break;
    case 4: cpu.r[r] = (u32)value; break;
    default: cpu.r[r] = value;
  }
}

INLINE u64 cut(u64 value, int size) { return size == 8 ? value : value & ((1ull << size * 8) - 1); }
INLINE i64 stretch(u64 value, int size) { return (i64)(value << (64 - size * 8)) >> (64 - size * 8); }
INLINE u64 near_address(Insn *i) { return cpu.r[i->base] + i->disp; }
INLINE u64 address(Insn *i) { return near_address(i) + (cpu.r[i->index] << i->scale); }
