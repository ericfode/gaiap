#pragma once
#include "integer.h"

enum { ONCE, WHILE, UNTIL };

INLINE u64 reach(Insn *i, int r) { return i->mode & LOOSE ? (u32)cpu.r[r] : cpu.r[r]; }

INLINE void advance(Insn *i, int r, i64 by) {
  u64 to = cpu.r[r] + by;
  cpu.r[r] = i->mode & LOOSE ? (u32)to : to;
}

INLINE u64 source(Insn *i) { return reach(i, RSI) + cpu.r[i->src]; }
INLINE u64 turns(Insn *i, int first, int second) {
  if (!i->kind) return 1;
  cpu.r[first] = reach(i, first);
  cpu.r[second] = reach(i, second);
  return cpu.r[RCX] = reach(i, RCX);
}
INLINE void spend(Insn *i, u64 count) { if (i->kind) advance(i, RCX, -(i64)count); }
INLINE u32 fitting(Insn *i, u64 at, u64 bytes) { return within(at, bytes) / i->size * i->size; }

static u32 move_many(Insn *i, u64 left) {
  u64 from = source(i), to = reach(i, RDI);
  u32 bytes = fitting(i, to, fitting(i, from, LEAST(left, PAGE) * i->size));
  if (!bytes || cpu.step < 0 || to - from < bytes) return 0;
  const u8 *in = resolve(i, from, READ);
  shift_bytes(resolve(i, to, WRITE), in, bytes);
  advance(i, RSI, bytes);
  advance(i, RDI, bytes);
  spend(i, bytes / i->size);
  return bytes / i->size;
}

static u32 move_one(Insn *i) {
  store_slowly(i, reach(i, RDI), load_slowly(i, source(i), i->size), i->size);
  advance(i, RSI, cpu.step * i->size);
  advance(i, RDI, cpu.step * i->size);
  spend(i, 1);
  return 1;
}

HANDLER(move_string) {
  for (u64 left = turns(i, RSI, RDI); left;) {
    u32 done = move_many(i, left);
    left -= done ? done : move_one(i);
  }
  NEXT;
}

static u32 fill_many(Insn *i, u64 left) {
  u64 to = reach(i, RDI);
  u32 bytes = fitting(i, to, LEAST(left, PAGE) * i->size);
  if (!bytes || cpu.step < 0) return 0;
  u8 *out = resolve(i, to, WRITE);
  if (i->size == 1) fill(out, (u8)cpu.r[RAX], bytes);
  else for (u32 k = 0; k < bytes; k += i->size) poke(out + k, cpu.r[RAX], i->size);
  advance(i, RDI, bytes);
  spend(i, bytes / i->size);
  return bytes / i->size;
}

static u32 fill_one(Insn *i) {
  store_slowly(i, reach(i, RDI), cpu.r[RAX], i->size);
  advance(i, RDI, cpu.step * i->size);
  spend(i, 1);
  return 1;
}

HANDLER(fill_string) {
  for (u64 left = turns(i, RDI, RDI); left;) {
    u32 done = fill_many(i, left);
    left -= done ? done : fill_one(i);
  }
  NEXT;
}

HANDLER(load_string) {
  for (u64 left = turns(i, RCX, RCX); left; left--) {
    put(RAX, load(i, source(i), i->size), i->size);
    advance(i, RSI, cpu.step * i->size);
    spend(i, 1);
  }
  NEXT;
}

INLINE int goes_on(Insn *i) { return i->kind && zero() == (i->kind == WHILE); }

HANDLER(compare_string) {
  for (u64 left = turns(i, RCX, RCX); left; left--) {
    u64 a = load(i, source(i), i->size), b = load(i, reach(i, RDI), i->size);
    advance(i, RSI, cpu.step * i->size);
    advance(i, RDI, cpu.step * i->size);
    spend(i, 1);
    keep(DIFFERENCE, a, b, i->size);
    if (!goes_on(i)) break;
  }
  NEXT;
}

HANDLER(search_string) {
  u64 a = cpu.r[RAX];
  for (u64 left = turns(i, RCX, RCX); left; left--) {
    u64 b = load(i, reach(i, RDI), i->size);
    advance(i, RDI, cpu.step * i->size);
    spend(i, 1);
    keep(DIFFERENCE, a, b, i->size);
    if (!goes_on(i)) break;
  }
  NEXT;
}

HANDLER(translate_byte) {
  u64 at = cpu.r[RBX] + (cpu.r[RAX] & 255);
  if (i->mode & LOOSE) at = (u32)at;
  put(RAX, load(i, at + cpu.r[i->src], 1), 1);
  NEXT;
}
