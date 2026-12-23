#pragma once
#include "integer.h"
#include "float.h"

typedef struct {
  u64 m;
  u16 top;
} Wide;

enum { NOTHING, FINITE, ENDLESS, STRANGE };
typedef struct {
  int kind, sign, power;
  u64 m;
} Real;

enum { BIAS = 16383, C0 = 256, C1 = 512, C2 = 1024, C3 = 16384, ANSWER = C0 | C1 | C2 | C3 };
static struct {
  Wide at[8];
  u8 empty[8];
  int top;
  u16 control, status;
} fpu;

static const Wide odd_wide = { 0xc000000000000000ull, 0xffff }, none_wide = { 0, 0 }, one_wide = { 1ull << 63, BIAS };

static void reset_fpu(void) {
  fpu.top = 0;
  fpu.control = 0x37f;
  fpu.status = 0;
  fill(fpu.empty, 1, 8);
}

INLINE int fpu_how(void) { return fpu.control >> 10 & 3; }
INLINE int slot(int n) { return (fpu.top + n) & 7; }
static int is_gap(int n) { return fpu.empty[slot(n)]; }
static Wide st(int n) { return is_gap(n) ? odd_wide : fpu.at[slot(n)]; }

static void set_st(int n, Wide value) {
  fpu.at[slot(n)] = value;
  fpu.empty[slot(n)] = 0;
}

static void push_st(Wide value) {
  fpu.top = (fpu.top - 1) & 7;
  set_st(0, is_gap(0) ? value : odd_wide);
}

static void pop_st(void) {
  fpu.empty[slot(0)] = 1;
  fpu.top = (fpu.top + 1) & 7;
}

static void answer(u32 bits) { fpu.status = (fpu.status & ~ANSWER) | bits; }

static Real real_of(Wide w) {
  int power = w.top & 0x7fff, sign = w.top >> 15;
  if (power == 0x7fff) return (Real){ w.m << 1 ? STRANGE : ENDLESS, sign, power, w.m };
  if (!w.m) return (Real){ NOTHING, sign, 0, 0 };
  int gap = __builtin_clzll(w.m);
  return (Real){ FINITE, sign, MOST(power, 1) - gap, w.m << gap };
}

static Wide signed_wide(int sign, int power, u64 m) { return (Wide){ m, (u16)(sign << 15 | power) }; }
static Wide endless(int sign) { return signed_wide(sign, 0x7fff, 1ull << 63); }

static Wide wide_from(int sign, int power, u128 value, int digits) {
  if (!value) return signed_wide(sign, 0, 0);
  int gap = leading(value), extra = 128 - digits, how = fpu_how();
  value <<= gap;
  power += 127 - gap;
  if (power < 1) value = shift_sticky(value, 1 - power), power = 0;
  u128 whole = value >> extra, rest = value & (((u128)1 << extra) - 1);
  whole += bumps(how, sign, (int)whole & 1, rest, (u128)1 << (extra - 1));
  whole <<= 64 - digits;
  if (whole >> 64) whole >>= 1, power++;
  if (!power && whole >> 63) power = 1;
  if (power >= 0x7fff) return saturates(how, sign) ? signed_wide(sign, 0x7ffe, ~0ull << (64 - digits)) : endless(sign);
  return signed_wide(sign, power, (u64)whole);
}

static int kept_digits(void) {
  int kind = fpu.control >> 8 & 3;
  return kind == 0 ? 24 : kind == 2 ? 53 : 64;
}

static int is_loud(Wide w) { return !(w.m >> 62 & 1); }

static Wide pick_strange(Wide a, Wide b) {
  int x = real_of(a).kind == STRANGE, y = real_of(b).kind == STRANGE;
  if (!x && !y) return odd_wide;
  int first = !y || (x && (is_loud(a) != is_loud(b) ? is_loud(b) : a.m != b.m ? a.m > b.m : !(a.top >> 15)));
  Wide w = first ? a : b;
  w.m |= 1ull << 62;
  return w;
}

static Wide negated_wide(Wide w) { return (Wide){ w.m, w.top ^ 0x8000 }; }
static int is_strange(Wide w) { return real_of(w).kind == STRANGE; }

static Wide wide_add(Wide a, Wide b) {
  Real x = real_of(a), y = real_of(b);
  if (x.kind == STRANGE || y.kind == STRANGE) return pick_strange(a, b);
  if (x.kind == ENDLESS || y.kind == ENDLESS) return x.kind == y.kind && x.sign != y.sign ? odd_wide : x.kind == ENDLESS ? a : b;
  if (x.kind == NOTHING && y.kind == NOTHING) return x.sign == y.sign ? a : signed_wide(fpu_how() == DOWN, 0, 0);
  int base = x.kind == NOTHING ? y.power : y.kind == NOTHING ? x.power : MOST(x.power, y.power);
  u128 p = shift_sticky((u128)x.m << 63, base - x.power), q = shift_sticky((u128)y.m << 63, base - y.power);
  if (x.sign == y.sign) return wide_from(x.sign, base - 126, p + q, kept_digits());
  if (p == q) return signed_wide(fpu_how() == DOWN, 0, 0);
  return wide_from(p > q ? x.sign : y.sign, base - 126, p > q ? p - q : q - p, kept_digits());
}

static Wide wide_sub(Wide a, Wide b) { return is_strange(b) ? pick_strange(a, b) : wide_add(a, negated_wide(b)); }

static Wide wide_mul(Wide a, Wide b) {
  Real x = real_of(a), y = real_of(b);
  int sign = x.sign ^ y.sign;
  if (x.kind == STRANGE || y.kind == STRANGE) return pick_strange(a, b);
  if (x.kind == ENDLESS || y.kind == ENDLESS) return x.kind == NOTHING || y.kind == NOTHING ? odd_wide : endless(sign);
  if (x.kind == NOTHING || y.kind == NOTHING) return signed_wide(sign, 0, 0);
  return wide_from(sign, x.power + y.power - BIAS - 126, (u128)x.m * y.m, kept_digits());
}

static Wide wide_div(Wide a, Wide b) {
  Real x = real_of(a), y = real_of(b);
  int sign = x.sign ^ y.sign;
  if (x.kind == STRANGE || y.kind == STRANGE) return pick_strange(a, b);
  if (x.kind == y.kind && x.kind != FINITE) return odd_wide;
  if (x.kind == ENDLESS || y.kind == NOTHING) return endless(sign);
  if (x.kind == NOTHING || y.kind == ENDLESS) return signed_wide(sign, 0, 0);
  u64 first = x.m >= y.m, rest;
  u64 second = divide_wide(x.m - (first ? y.m : 0), 0, y.m, &rest), third = divide_wide(rest, 0, y.m, &rest);
  u128 value = ((u128)first << 64 | second) << 32 | third >> 32 | ((u32)third || rest);
  return wide_from(sign, x.power - y.power + BIAS - 96, value, kept_digits());
}

static Wide wide_root(Wide a) {
  Real x = real_of(a);
  if (x.kind == STRANGE) return pick_strange(a, a);
  if (x.kind == NOTHING) return a;
  if (x.sign) return odd_wide;
  if (x.kind == ENDLESS) return a;
  int odd = (x.power - BIAS) & 1;
  u128 from = (u128)x.m << (63 + odd), root = 0, rest = 0;
  for (int k = 0; k < 67; k++) {
    rest = rest << 2 | (from >> 126 & 3);
    from <<= 2;
    root <<= 1;
    u128 trial = root << 1 | 1;
    if (rest >= trial) rest -= trial, root |= 1;
  }
  return wide_from(0, ((x.power - BIAS - odd) >> 1) + BIAS - 67, root << 1 | (rest != 0), kept_digits());
}

static int wide_compare(Wide a, Wide b) {
  Real x = real_of(a), y = real_of(b);
  if (x.kind == STRANGE || y.kind == STRANGE) return 2;
  if (x.kind == NOTHING && y.kind == NOTHING) return 0;
  if (x.sign != y.sign) return (x.kind == NOTHING ? !y.sign : x.sign) ? -1 : 1;
  int big = x.kind == NOTHING ? -1 : y.kind == NOTHING ? 1 : x.power != y.power ? (x.power > y.power ? 1 : -1) : x.m == y.m ? 0 : x.m > y.m ? 1 : -1;
  if (x.kind == ENDLESS || y.kind == ENDLESS) big = (x.kind == ENDLESS) - (y.kind == ENDLESS);
  return x.sign ? -big : big;
}

static Wide wide_round(Wide a, int how) {
  Real x = real_of(a);
  if (x.kind == STRANGE) return pick_strange(a, a);
  if (x.kind != FINITE || x.power >= BIAS + 63) return a;
  int drop = LEAST(BIAS + 63 - x.power, 66);
  u64 whole = drop < 64 ? x.m >> drop : 0;
  u128 rest = (u128)x.m << (128 - drop);
  if (drop > 64) rest = 1;
  whole += bumps(how, x.sign, (int)whole & 1, rest, (u128)1 << 127);
  if (!whole) return signed_wide(x.sign, 0, 0);
  int gap = __builtin_clzll(whole);
  return signed_wide(x.sign, BIAS + 63 - gap, whole << gap);
}

static u64 wide_to_int(Wide a, int how, int size) {
  Real x = real_of(wide_round(a, how));
  u64 edge = 1ull << (size * 8 - 1), odd = (u64)0 - edge;
  if (x.kind == NOTHING) return 0;
  if (x.kind != FINITE || x.power > BIAS + 63) return odd;
  u64 value = x.m >> (BIAS + 63 - x.power);
  if (value > edge - !x.sign) return odd;
  return x.sign ? -value : value;
}

static Wide int_to_wide(i64 value) {
  if (!value) return none_wide;
  u64 size = magnitude(value);
  int gap = __builtin_clzll(size);
  return signed_wide(value < 0, BIAS + 63 - gap, size << gap);
}

static Wide raw_to_wide(u64 raw, int digits, int powers) {
  int sign = raw >> (digits + powers) & 1, power = raw >> digits & ((1 << powers) - 1);
  u64 low = raw & ((1ull << digits) - 1);
  if (power == (1 << powers) - 1) return signed_wide(sign, 0x7fff, 1ull << 63 | low << (63 - digits));
  if (!power && !low) return signed_wide(sign, 0, 0);
  Parts p = parts_of(raw, digits, powers);
  return signed_wide(sign, p.power - (1 << (powers - 1)) + 1 + BIAS, p.digits << (63 - digits));
}

static u64 wide_to_raw(Wide a, int digits, int powers) {
  Real x = real_of(a);
  u64 sign = (u64)x.sign << (digits + powers), top = (u64)((1 << powers) - 1) << digits;
  if (x.kind == NOTHING) return sign;
  if (x.kind == ENDLESS) return sign | top;
  if (x.kind == STRANGE) return sign | top | 1ull << (digits - 1) | (x.m << 1) >> (64 - digits);
  return packed(x.sign, x.power - BIAS + (1 << (powers - 1)) - 1 - 63, x.m, digits, powers, fpu_how());
}

static Wide wide_operate(int kind, Wide a, Wide b) {
  switch (kind) {
    case 0: return wide_add(a, b);
    case 1: return wide_mul(a, b);
    case 4: return wide_sub(a, b);
    case 5: return wide_sub(b, a);
    case 6: return wide_div(a, b);
    default: return wide_div(b, a);
  }
}

static void answer_compare(Wide b) {
  int order = wide_compare(st(0), b);
  answer(order == 2 ? C3 | C2 | C0 : order == 0 ? C3 : order < 0 ? C0 : 0);
}

static void flags_compare(Wide b) {
  int order = wide_compare(st(0), b);
  keep_given(order == 2 ? ZF | PF | CF : order == 0 ? ZF : order < 0 ? CF : 0);
}

static Wide load_wide(Insn *i, int form) {
  u64 at = address(i);
  switch (form) {
    case 0: return raw_to_wide(load_slowly(i, at, 4), 23, 8);
    case 1: return int_to_wide((i32)load_slowly(i, at, 4));
    case 2: return raw_to_wide(load_slowly(i, at, 8), 52, 11);
    case 3: return int_to_wide((i16)load_slowly(i, at, 2));
    case 4: return int_to_wide((i64)load_slowly(i, at, 8));
    default: {
      Wide w = { 0 };
      load_bytes(i, at, &w, 10);
      return w;
    }
  }
}

HANDLER(fpu_with_memory) {
  Wide b = load_wide(i, i->size);
  if (i->kind == 2 || i->kind == 3) {
    answer_compare(b);
    if (i->kind == 3) pop_st();
  } else set_st(0, is_gap(0) ? odd_wide : wide_operate(i->kind, st(0), b));
  NEXT;
}

HANDLER(fpu_with_stack) {
  Wide b = st(i->src);
  if (i->kind == 2 || i->kind == 3) answer_compare(b);
  else set_st(0, is_gap(0) || is_gap(i->src) ? odd_wide : wide_operate(i->kind, st(0), b));
  if (i->kind == 3) pop_st();
  NEXT;
}

HANDLER(fpu_to_stack) {
  int kind = i->kind ^ (i->kind >= 4);
  set_st(i->src, is_gap(0) || is_gap(i->src) ? odd_wide : wide_operate(kind, st(i->src), st(0)));
  if (i->other) pop_st();
  NEXT;
}

HANDLER(fpu_load) {
  Wide w = load_wide(i, i->size);
  push_st(i->size != 5 && is_strange(w) ? pick_strange(w, w) : w);
  NEXT;
}
HANDLER(fpu_copy) { push_st(st(i->src)); NEXT; }

HANDLER(fpu_store) {
  u64 at = address(i);
  Wide w = st(0);
  if (i->size == 0) store_slowly(i, at, wide_to_raw(w, 23, 8), 4);
  if (i->size == 2) store_slowly(i, at, wide_to_raw(w, 52, 11), 8);
  if (i->size == 5) store_slowly(i, at, w.m, 8), store_slowly(i, at + 8, w.top, 2);
  if (i->other) pop_st();
  NEXT;
}

HANDLER(fpu_store_int) {
  store_slowly(i, address(i), wide_to_int(st(0), i->kind ? ZERO : fpu_how(), i->size), i->size);
  if (i->other) pop_st();
  NEXT;
}

HANDLER(fpu_move) { set_st(i->src, st(0)); if (i->other) pop_st(); NEXT; }

HANDLER(fpu_exchange) {
  Wide a = st(0);
  set_st(0, st(i->src));
  set_st(i->src, a);
  NEXT;
}

HANDLER(fpu_compare) {
  if (i->kind) flags_compare(st(i->src));
  else answer_compare(st(i->src));
  for (int k = 0; k < i->other; k++) pop_st();
  NEXT;
}

HANDLER(fpu_pick) {
  int gap = is_gap(0) || is_gap(i->src);
  set_st(0, gap ? odd_wide : satisfied(i->kind) ? st(i->src) : st(0));
  NEXT;
}
HANDLER(fpu_free) { fpu.empty[slot(i->src)] = 1; if (i->other) pop_st(); NEXT; }

static const Wide constants[7] = {
  { 0x8000000000000000ull, 0x3fff }, { 0xd49a784bcd1b8afeull, 0x4000 }, { 0xb8aa3b295c17f0bcull, 0x3fff }, { 0xc90fdaa22168c235ull, 0x4000 },
  { 0x9a209a84fbcff799ull, 0x3ffd }, { 0xb17217f7d1cf79acull, 0x3ffe }, { 0, 0 },
};
HANDLER(fpu_constant) {
  Wide w = constants[i->kind];
  int how = fpu_how(), kind = i->kind;
  w.m += kind == 1 ? how == UP : kind > 1 && kind < 6 ? -(how == DOWN || how == ZERO) : 0;
  push_st(w);
  NEXT;
}

static void examine(void) {
  Real x = real_of(fpu.at[slot(0)]);
  u32 kind = x.kind == STRANGE ? C0 : x.kind == ENDLESS ? C2 | C0 : x.kind == NOTHING ? C3 : fpu.at[slot(0)].top & 0x7fff ? C2 : C3 | C2;
  answer((fpu.empty[slot(0)] ? C3 | C0 : kind) | (fpu.at[slot(0)].top >> 15 ? C1 : 0));
}

static Wide rest_step(Wide a, Wide b, int nearest) {
  Real x = real_of(a), y = real_of(b);
  fpu.status &= ~(C1 | C2);
  if (x.kind == STRANGE || y.kind == STRANGE) return pick_strange(a, b);
  if (x.kind == ENDLESS || y.kind == NOTHING) return odd_wide;
  answer(0);
  if (x.kind == NOTHING || y.kind == ENDLESS || x.power < y.power - 1) return a;
  int steps = x.power - y.power, partial = steps > 63;
  if (partial) steps = 32 + steps % 32;
  u128 left = x.m;
  u64 count = 0;
  int unit = x.power - steps;
  for (int k = 0; k <= steps; k++) {
    count <<= 1;
    if (left >= y.m) left -= y.m, count |= 1;
    if (k < steps) left <<= 1;
  }
  if (partial) {
    answer(C2);
    return wide_from(x.sign, unit - 63, left, 64);
  }
  int sign = x.sign, low = steps < 0;
  if (low) left = x.m, unit = x.power, count = 0;
  u128 twice = low ? left : left << 1, full = low ? (u128)y.m : y.m;
  if (nearest && (twice > full || (twice == full && count & 1))) {
    left = low ? ((u128)y.m << 1) - left : y.m - left;
    sign ^= 1;
    count++;
  }
  answer((count & 4 ? C0 : 0) | (count & 2 ? C3 : 0) | (count & 1 ? C1 : 0));
  return left ? wide_from(sign, unit - 63, left, 64) : signed_wide(x.sign, 0, 0);
}

static void split_power(void) {
  Wide a = is_gap(7) ? st(0) : odd_wide;
  Real x = real_of(a);
  if (x.kind == STRANGE) return set_st(0, pick_strange(a, a)), push_st(st(0));
  Wide power = x.kind == ENDLESS ? endless(0) : x.kind == NOTHING ? endless(1) : int_to_wide(x.power - BIAS);
  Wide digits = x.kind == FINITE ? signed_wide(x.sign, BIAS, x.m) : a;
  set_st(0, power);
  push_st(digits);
}

static Wide scaled_wide(Wide a, Wide b) {
  Real x = real_of(a), y = real_of(b);
  if (x.kind == STRANGE || y.kind == STRANGE) return pick_strange(a, b);
  if (y.kind == ENDLESS) return y.sign ? (x.kind == ENDLESS ? odd_wide : signed_wide(x.sign, 0, 0)) : x.kind == NOTHING ? odd_wide : endless(x.sign);
  if (x.kind != FINITE) return a;
  int by = y.power > BIAS + 16 ? (y.sign ? -70000 : 70000) : (int)wide_to_int(b, ZERO, 8);
  return wide_from(x.sign, x.power + by - 63, x.m, 64);
}

HANDLER(fpu_alone) {
  int short_of_two = is_gap(0) || is_gap(1);
  Wide a = st(0);
  switch (i->kind) {
    case 0: set_st(0, is_gap(0) ? a : negated_wide(a)); break;
    case 1: set_st(0, is_gap(0) ? a : (Wide){ a.m, a.top & 0x7fff }); break;
    case 4: answer_compare(none_wide); break;
    case 5: examine(); break;
    case 20: split_power(); break;
    case 22: fpu.top = (fpu.top - 1) & 7; break;
    case 23: fpu.top = (fpu.top + 1) & 7; break;
    case 21: case 24: set_st(0, short_of_two ? rest_step(odd_wide, odd_wide, 0) : rest_step(a, st(1), i->kind == 21)); break;
    case 26: set_st(0, wide_root(a)); break;
    case 28: set_st(0, wide_round(a, fpu_how())); break;
    case 29: set_st(0, short_of_two ? odd_wide : scaled_wide(a, st(1))); break;
    default: illegal(i);
  }
  NEXT;
}

static u16 fpu_status(void) { return (fpu.status & ~0x3800) | fpu.top << 11; }

static void set_fpu_status(u16 status) {
  fpu.status = status & ~0x3800;
  fpu.top = status >> 11 & 7;
}

HANDLER(fpu_store_control) { store_slowly(i, address(i), fpu.control, 2); NEXT; }
HANDLER(fpu_load_control) { fpu.control = (load_slowly(i, address(i), 2) & 0x1f3f) | 0x40; NEXT; }
HANDLER(fpu_store_status) { if (i->mode & MEMORY) store_slowly(i, address(i), fpu_status(), 2); else put(RAX, fpu_status(), 2); NEXT; }
HANDLER(fpu_clear) { fpu.status &= ANSWER; NEXT; }
HANDLER(fpu_reset) { reset_fpu(); NEXT; }

HANDLER(fpu_store_all) {
  u32 image[7] = { fpu.control | 0xffff0000u, fpu_status() | 0xffff0000u, 0xffff0000u, 0, 0, 0, 0xffff0000u };
  for (int k = 0; k < 8; k++) if (fpu.empty[k]) image[2] |= 3u << k * 2;
  store_bytes(i, address(i), image, 28);
  fpu.control |= 63;
  NEXT;
}

HANDLER(fpu_load_all) {
  u32 image[7];
  load_bytes(i, address(i), image, 28);
  fpu.control = (image[0] & 0x1f3f) | 0x40;
  set_fpu_status(image[1]);
  for (int k = 0; k < 8; k++) fpu.empty[k] = (image[2] >> k * 2 & 3) == 3;
  NEXT;
}

HANDLER(load_mxcsr) {
  u32 value = load_slowly(i, address(i), 4);
  if (value >> 16) forbidden(i);
  cpu.mxcsr = value;
  NEXT;
}
HANDLER(store_mxcsr) { store_slowly(i, address(i), cpu.mxcsr, 4); NEXT; }
