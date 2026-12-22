#pragma once
#include "integer.h"
#include "lanes.h"

enum { ALIGNED = 8 };
typedef void (*Whole)(Insn *i, Vec *to, const Vec *a, const Vec *b);

INLINE void load_block(Insn *i, u64 at, void *to, u32 size) {
  Line *l = line(reading, at);
  if (LIKELY(holds(l, at, size))) copy(to, host(l, at), size);
  else load_bytes(i, at, to, size);
}

INLINE void store_block(Insn *i, u64 at, const void *from, u32 size) {
  Line *l = line(writing, at);
  if (LIKELY(holds(l, at, size))) copy(host(l, at), from, size);
  else store_bytes(i, at, from, size);
}

static u64 aligned(Insn *i, u32 size) {
  u64 at = address(i);
  if (i->mode & ALIGNED && at & (size - 1)) forbidden(i);
  return at;
}

static const Vec *operand(Insn *i, Vec *room) {
  if (!(i->mode & MEMORY)) return &cpu.v[i->src];
  *room = (Vec){ 0 };
  load_bytes(i, aligned(i, i->width), room, i->width);
  return room;
}

INLINE void settle(Insn *i, const Vec *value) {
  Vec *to = &cpu.v[i->dst];
  to->h[0] = value->h[0];
  if (i->size == 32) to->h[1] = value->h[1];
  else if (!(i->mode & LEGACY)) to->h[1] = (Half){ 0 };
}

INLINE void settle_low(Insn *i, Half value) { settle(i, &(Vec){ .h = { value } }); }

HANDLER(lanes) {
  Vec room, result;
  const Vec *a = &cpu.v[i->other], *b = operand(i, &room);
  Lanes run = i->with;
  run(&result.h[0], &a->h[0], &b->h[0], i->imm);
  if (i->size == 32) run(&result.h[1], &a->h[1], &b->h[1], i->imm >> i->step);
  settle(i, &result);
  NEXT;
}

HANDLER(lanes_count) {
  Vec room, result;
  const Vec *a = &cpu.v[i->other], *b = operand(i, &room);
  Lanes run = i->with;
  run(&result.h[0], &a->h[0], &b->h[0], 0);
  if (i->size == 32) run(&result.h[1], &a->h[1], &b->h[0], 0);
  settle(i, &result);
  NEXT;
}

HANDLER(lanes_shift) {
  Vec result;
  const Vec *a = &cpu.v[i->src];
  Half count = { .q = { i->imm } };
  Lanes run = i->with;
  run(&result.h[0], &a->h[0], &count, 0);
  if (i->size == 32) run(&result.h[1], &a->h[1], &count, 0);
  settle(i, &result);
  NEXT;
}

HANDLER(whole) {
  Vec room, result = { 0 };
  const Vec *a = &cpu.v[i->other], *b = operand(i, &room);
  ((Whole)i->with)(i, &result, a, b);
  settle(i, &result);
  NEXT;
}

HANDLER(load16) { Vec value = { 0 }; load_block(i, aligned(i, 16), &value, 16); settle(i, &value); NEXT; }
HANDLER(load32) { Vec value; load_block(i, aligned(i, 32), &value, 32); cpu.v[i->dst] = value; NEXT; }
HANDLER(store16) { store_block(i, aligned(i, 16), &cpu.v[i->dst], 16); NEXT; }
HANDLER(store32) { store_block(i, aligned(i, 32), &cpu.v[i->dst], 32); NEXT; }
HANDLER(store8_low) { store(i, address(i), cpu.v[i->dst].q[0], 8); NEXT; }
HANDLER(store8_high) { store(i, address(i), cpu.v[i->dst].q[1], 8); NEXT; }
HANDLER(store4_low) { store(i, address(i), cpu.v[i->dst].d[0], 4); NEXT; }
HANDLER(load8_low) { settle_low(i, (Half){ .q = { load(i, address(i), 8) } }); NEXT; }
HANDLER(load4_low) { settle_low(i, (Half){ .q = { load(i, address(i), 4) } }); NEXT; }

HANDLER(move_vector) {
  Vec value = cpu.v[i->src];
  settle(i, &value);
  NEXT;
}

HANDLER(merge_single) { Half r = cpu.v[i->other].h[0]; r.d[0] = cpu.v[i->src].d[0]; settle_low(i, r); NEXT; }
HANDLER(merge_double) { Half r = cpu.v[i->other].h[0]; r.q[0] = cpu.v[i->src].q[0]; settle_low(i, r); NEXT; }
HANDLER(from_general) { settle_low(i, (Half){ .q = { read_place(i) } }); NEXT; }

HANDLER(to_general) {
  u64 value = cpu.v[i->dst].q[0];
  write_place(i, cut(value, i->size));
  NEXT;
}

HANDLER(signs_b) {
  u32 mask = 0;
  for (int k = 0; k < i->size; k++) mask |= (u32)(cpu.v[i->src].b[k] >> 7) << k;
  cpu.r[i->dst] = mask;
  NEXT;
}

HANDLER(signs_d) {
  u32 mask = 0;
  for (int k = 0; k < i->size / 4; k++) mask |= cpu.v[i->src].d[k] >> 31 << k;
  cpu.r[i->dst] = mask;
  NEXT;
}

HANDLER(signs_q) {
  u32 mask = 0;
  for (int k = 0; k < i->size / 8; k++) mask |= (u32)(cpu.v[i->src].q[k] >> 63) << k;
  cpu.r[i->dst] = mask;
  NEXT;
}

HANDLER(compare_scalar) {
  Vec room;
  const Vec *b = operand(i, &room), *a = &cpu.v[i->dst];
  double x = i->width == 8 ? a->g[0] : a->f[0], y = i->width == 8 ? b->g[0] : b->f[0];
  keep_given(x > y ? 0 : x < y ? CF : x == y ? ZF : ZF | PF | CF);
  NEXT;
}

HANDLER(test_vector) {
  Vec room;
  const Vec *b = operand(i, &room), *a = &cpu.v[i->dst];
  u64 mask = i->kind == 4 ? 0x8000000080000000ull : i->kind == 8 ? 1ull << 63 : ~0ull, both = 0, rest = 0;
  for (int k = 0; k < i->size / 8; k++) both |= a->q[k] & b->q[k] & mask, rest |= ~a->q[k] & b->q[k] & mask;
  keep_given((both ? 0 : ZF) | (rest ? 0 : CF));
  NEXT;
}

static u64 int_to_single(i64 value) { return raw_f((float)value); }
static u64 int_to_double(i64 value) { return raw_d((double)value); }

HANDLER(convert_int) {
  i64 value = stretch(read_place(i), i->size);
  Half r = cpu.v[i->other].h[0];
  if (i->width == 4) r.d[0] = (u32)int_to_single(value);
  else r.q[0] = int_to_double(value);
  settle_low(i, r);
  NEXT;
}

HANDLER(convert_float) {
  Vec room;
  const Vec *b = operand(i, &room);
  double value = i->width == 8 ? b->g[0] : b->f[0];
  put(i->dst, to_int(value, i->kind ? ZERO : rounding(), i->size), i->size);
  NEXT;
}

HANDLER(insert_lane) {
  Half r = cpu.v[i->other].h[0];
  u64 value = i->mode & MEMORY ? load_slowly(i, address(i), i->width) : cpu.r[i->src];
  poke(&r.b[(i->imm & (16 / i->width - 1)) * i->width], value, i->width);
  settle_low(i, r);
  NEXT;
}

HANDLER(extract_lane) {
  u64 value = peek(&cpu.v[i->dst].b[(i->imm & (16 / i->width - 1)) * i->width], i->width);
  if (i->mode & MEMORY) store_slowly(i, address(i), value, i->width);
  else cpu.r[i->src] = value;
  NEXT;
}

HANDLER(extract_word) { cpu.r[i->dst] = cpu.v[i->src].w[i->imm & 7]; NEXT; }

HANDLER(blend_by_mask) {
  Vec room, result;
  const Vec *b = operand(i, &room), *a = &cpu.v[i->other], *mask = &cpu.v[i->step];
  for (int k = 0; k < i->size; k += i->kind) copy(&result.b[k], mask->b[k + i->kind - 1] >> 7 ? &b->b[k] : &a->b[k], i->kind);
  settle(i, &result);
  NEXT;
}

HANDLER(masked_load) {
  Vec result = { 0 };
  u64 at = address(i);
  for (int k = 0; k < i->size; k += i->kind)
    if (cpu.v[i->other].b[k + i->kind - 1] >> 7) load_bytes(i, at + k, &result.b[k], i->kind);
  settle(i, &result);
  NEXT;
}

HANDLER(masked_store) {
  u64 at = address(i);
  const Vec *mask = &cpu.v[i->other];
  for (int k = 0; k < i->size; k += i->kind) if (mask->b[k + i->kind - 1] >> 7) check(i, at + k, i->kind, WRITE);
  for (int k = 0; k < i->size; k += i->kind) if (mask->b[k + i->kind - 1] >> 7) store_bytes(i, at + k, &cpu.v[i->dst].b[k], i->kind);
  NEXT;
}

HANDLER(masked_bytes) {
  u64 at = cpu.r[RDI];
  check(i, at, 16, WRITE);
  for (int k = 0; k < 16; k++) if (cpu.v[i->src].b[k] >> 7) store_bytes(i, at + k, &cpu.v[i->dst].b[k], 1);
  NEXT;
}

HANDLER(gather) {
  int lane = i->kind, step = i->width, count = i->size / MOST(lane, step), held = count * lane;
  Vec *to = &cpu.v[i->dst], *mask = &cpu.v[i->other];
  const Vec places = cpu.v[i->index];
  u64 base = cpu.r[i->base] + i->disp;
  for (int k = 0; k < 32; k += lane) fill(&mask->b[k], k < i->size ? -(mask->b[k + lane - 1] >> 7) : 0, lane);
  for (int k = 0; k < count; k++) {
    u8 *wanted = &mask->b[k * lane];
    if (!*wanted) continue;
    load_bytes(i, base + (stretch(peek(&places.b[k * step], step), step) << i->scale), &to->b[k * lane], lane);
    fill(wanted, 0, lane);
    fill(&to->b[i->size], 0, 32 - i->size);
  }
  fill(mask, 0, 32);
  fill(&to->b[held], 0, 32 - held);
  NEXT;
}

HANDLER(zero_upper) { for (int k = 0; k < 16; k++) cpu.v[k].h[1] = (Half){ 0 }; NEXT; }
HANDLER(zero_all) { fill(cpu.v, 0, sizeof cpu.v); NEXT; }

HANDLER(text_index) {
  Vec room;
  const Half *b = &operand(i, &room)->h[0], *a = &cpu.v[i->dst].h[0];
  int explicit = i->kind & 2, wide = i->size == 8, imm = (int)i->imm | (explicit ? 256 : 0), most = imm & 1 ? 8 : 16;
  int na = text_length(a, wide ? (i64)cpu.r[RAX] : (i32)cpu.r[RAX], imm), nb = text_length(b, wide ? (i64)cpu.r[RDX] : (i32)cpu.r[RDX], imm);
  u32 mask = text_mask(a, b, na, nb, imm);
  if (i->kind & 1) cpu.r[RCX] = !mask ? most : imm & 64 ? 31 - __builtin_clz(mask) : __builtin_ctz(mask);
  else {
    Half r = { .q = { mask } };
    if (imm & 64) for (int k = 0; k < 16; k++) r.b[k] = imm & 1 ? -(mask >> k / 2 & 1) : -(mask >> k & 1);
    cpu.v[0].h[0] = r;
    if (!(i->mode & LEGACY)) cpu.v[0].h[1] = (Half){ 0 };
  }
  keep_given((mask ? CF : 0) | (nb < most ? ZF : 0) | (na < most ? SF : 0) | (mask & 1 ? OF : 0));
  NEXT;
}

static u64 negated(u64 value, int lane, int flip) { return flip ? value ^ (lane == 8 ? 1ull << 63 : 1u << 31) : value; }

static u64 fuse_lane(Insn *i, u64 d, u64 v, u64 m, int flips) {
  int lane = i->kind, order = i->step;
  u64 x = order ? v : d, y = order == 1 ? d : m, z = order == 0 ? v : order == 1 ? m : d;
  if (lane == 8 ? is_nan_d(x) || is_nan_d(y) || is_nan_d(z) : is_nan_f(x) || is_nan_f(y) || is_nan_f(z)) flips = 0;
  x = negated(x, lane, flips & 1), z = negated(z, lane, flips >> 1);
  return lane == 8 ? fuse_d(x, y, z) : fuse_f(x, y, z);
}

HANDLER(fuse) {
  Vec room, result = cpu.v[i->dst];
  const Vec *m = operand(i, &room), *v = &cpu.v[i->other], *d = &cpu.v[i->dst];
  int lane = i->kind, count = i->width <= 8 ? 1 : i->size / lane;
  for (int k = 0; k < count; k++) {
    int at = k * lane, flips = i->imm < 4 ? i->imm : (k & 1) == (i->imm & 1) ? 2 : 0;
    poke(&result.b[at], fuse_lane(i, peek(&d->b[at], lane), peek(&v->b[at], lane), peek(&m->b[at], lane), flips), lane);
  }
  settle(i, &result);
  NEXT;
}

#define WHOLE(name) static void name(Insn *i, Vec *to, const Vec *a, const Vec *b)

WHOLE(widen_lanes) {
  int from = i->kind & 15, wide = i->step, count = i->size / wide;
  for (int k = 0; k < count; k++) {
    u64 value = peek(&b->b[k * from], from);
    poke(&to->b[k * wide], i->kind & 128 ? (u64)stretch(value, from) : value, wide);
  }
}

WHOLE(spread) { for (int k = 0; k < i->size; k += i->width) copy(&to->b[k], b, i->width); }
WHOLE(widen_floats) { for (int k = 0; k < i->size / 8; k++) to->q[k] = grow_float(b->d[k]); }
WHOLE(widen_ints) { for (int k = 0; k < i->size / 8; k++) to->q[k] = int_to_double((i32)b->d[k]); }
WHOLE(narrow_floats) { for (int k = 0; k < i->size / 8; k++) to->d[k] = shrink_double(b->q[k]); }
WHOLE(narrow_ints) { for (int k = 0; k < i->size / 8; k++) to->d[k] = (u32)to_int(b->g[k], i->kind ? ZERO : rounding(), 4); }
WHOLE(permute_quads) { for (int k = 0; k < 4; k++) to->q[k] = b->q[i->imm >> k * 2 & 3]; }
WHOLE(permute_words) { for (int k = 0; k < 8; k++) to->d[k] = b->d[a->d[k] & 7]; }
WHOLE(insert_half) { *to = *a; to->h[i->imm & 1] = b->h[0]; }

WHOLE(permute_halves) {
  const Half *choice[4] = { &a->h[0], &a->h[1], &b->h[0], &b->h[1] };
  for (int k = 0; k < 2; k++) if (!(i->imm >> k * 4 & 8)) to->h[k] = *choice[i->imm >> k * 4 & 3];
}

WHOLE(halves_to_floats) { for (int k = 0; k < i->size / 4; k++) to->d[k] = half_to_float(b->w[k]); }

HANDLER(extract_half) {
  Half value = cpu.v[i->dst].h[i->imm & 1];
  if (i->mode & MEMORY) store_bytes(i, address(i), &value, 16);
  else cpu.v[i->src] = (Vec){ .h = { value } };
  NEXT;
}

HANDLER(floats_to_halves) {
  Half value = { 0 };
  for (int k = 0; k < i->size / 4; k++) value.w[k] = float_to_half(cpu.v[i->dst].d[k], chosen(i->imm));
  if (i->mode & MEMORY) store_bytes(i, address(i), &value, i->size / 2);
  else cpu.v[i->src] = (Vec){ .h = { value } };
  NEXT;
}
