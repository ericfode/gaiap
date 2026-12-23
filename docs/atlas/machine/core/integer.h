#pragma once
#include "flags.h"
#include "memory.h"

#define HANDLER(name) static Insn *name(Insn *i)
#define NEXT return i + 1
#define PLACED(name, ...) \
  INLINE void name##_at(Insn *i, u64 at) { __VA_ARGS__ } \
  HANDLER(name) { name##_at(i, address(i)); NEXT; }

typedef u64 (*Binary)(u64 a, u64 b, int size);
typedef u64 (*Unary)(u64 a, int size);

INLINE u64 add(u64 a, u64 b, int size) {
  keep(SUM, a, b, size);
  return a + b;
}

INLINE u64 sub(u64 a, u64 b, int size) {
  keep(DIFFERENCE, a, b, size);
  return a - b;
}

INLINE u64 logic(u64 value, int size) {
  keep(SUM, value, 0, size);
  return value;
}

INLINE u64 and(u64 a, u64 b, int size) { return logic(a & b, size); }
INLINE u64 or(u64 a, u64 b, int size) { return logic(a | b, size); }
INLINE u64 xor(u64 a, u64 b, int size) { return logic(a ^ b, size); }

INLINE u64 adc(u64 a, u64 b, int size) {
  u64 in = carry(), r = a + b + in;
  u64 top = a << above(size), other = b << above(size), sum = r << above(size);
  u32 out = in ? sum <= top : sum < top;
  u32 wrong = ((top ^ sum) & (other ^ sum)) >> 63;
  keep_result(r, out | wrong << 1 | ((a ^ b ^ r) >> 4 & 1) << 2, size);
  return r;
}

INLINE u64 sbb(u64 a, u64 b, int size) {
  u64 in = carry(), r = a - b - in;
  u64 top = a << above(size), other = b << above(size), rest = r << above(size);
  u32 out = in ? top <= other : top < other;
  u32 wrong = ((top ^ other) & (top ^ rest)) >> 63;
  keep_result(r, out | wrong << 1 | ((a ^ b ^ r) >> 4 & 1) << 2, size);
  return r;
}

INLINE u64 inc(u64 a, int size) {
  u64 r = a + 1;
  keep_result(r, carry() | (r << above(size) == 1ull << 63) << 1 | !(r & 15) << 2, size);
  return r;
}

INLINE u64 dec(u64 a, int size) {
  keep_result(a - 1, carry() | (a << above(size) == 1ull << 63) << 1 | !(a & 15) << 2, size);
  return a - 1;
}

INLINE u64 neg(u64 a, int size) { return sub(0, a, size); }
INLINE u64 not(u64 a, int size) { return (void)size, ~a; }
INLINE u64 same(u64 a, u64 b, int size) { return (void)a, (void)size, b; }

INLINE u8 *writable(u64 at, int size) {
  Line *l = line(writing, at);
  return LIKELY(holds(l, at, size)) ? host(l, at) : 0;
}

INLINE void modify(Insn *i, u64 at, Binary op, u64 b, int size) {
  u8 *place = writable(at, size);
  if (!place) check(i, at, size, WRITE);
  if (!place) place = writable(at, size);
  if (LIKELY(place)) poke(place, op(peek(place, size), b, size), size);
  else store_slowly(i, at, op(load_slowly(i, at, size), b, size), size);
}

INLINE void modify_one(Insn *i, u64 at, Unary op, int size) {
  check(i, at, size, WRITE);
  store(i, at, op(load(i, at, size), size), size);
}

#define SIZES(form, name) form(name, 1) form(name, 2) form(name, 4) form(name, 8)

#define CHANGING(name, n) \
  HANDLER(name##n##_rr) { put(i->dst, name(get(i->dst, n), get(i->src, n), n), n); NEXT; } \
  HANDLER(name##n##_ri) { put(i->dst, name(get(i->dst, n), i->imm, n), n); NEXT; } \
  PLACED(name##n##_rm, u64 b = load(i, at, n); put(i->dst, name(get(i->dst, n), b, n), n);) \
  PLACED(name##n##_mr, modify(i, at, name, get(i->src, n), n);) \
  PLACED(name##n##_mi, modify(i, at, name, i->imm, n);)

#define TESTING(name, op, n) \
  HANDLER(name##n##_rr) { op(get(i->dst, n), get(i->src, n), n); NEXT; } \
  HANDLER(name##n##_ri) { op(get(i->dst, n), i->imm, n); NEXT; } \
  PLACED(name##n##_rm, u64 b = load(i, at, n); op(get(i->dst, n), b, n);) \
  PLACED(name##n##_mr, u64 a = load(i, at, n); op(a, get(i->src, n), n);) \
  PLACED(name##n##_mi, u64 a = load(i, at, n); op(a, i->imm, n);)

#define COMPARING(name, n) TESTING(name, sub, n)
#define MASKING(name, n) TESTING(name, and, n)
#define ALONE(name, n) \
  HANDLER(name##n##_r) { put(i->dst, name(get(i->dst, n), n), n); NEXT; } \
  PLACED(name##n##_m, modify_one(i, at, name, n);)

SIZES(CHANGING, add)
SIZES(CHANGING, or)
SIZES(CHANGING, adc)
SIZES(CHANGING, sbb)
SIZES(CHANGING, and)
SIZES(CHANGING, sub)
SIZES(CHANGING, xor)
SIZES(COMPARING, cmp)
SIZES(MASKING, test)
SIZES(ALONE, inc)
SIZES(ALONE, dec)
SIZES(ALONE, neg)
SIZES(ALONE, not)

#define ROW(name, form) { name##1##_##form, name##2##_##form, name##4##_##form, name##8##_##form }
#define FORMS(name) { ROW(name, rr), ROW(name, rm), ROW(name, mr), ROW(name, ri), ROW(name, mi) }
#define PAIR(name) { ROW(name, r), ROW(name, m) }
enum { RR, RM, MR, RI, MI };

static const Run binary[9][5][4] = { FORMS(add), FORMS(or), FORMS(adc), FORMS(sbb), FORMS(and), FORMS(sub), FORMS(xor), FORMS(cmp), FORMS(test) };
static const Run unary[4][2][4] = { PAIR(not), PAIR(neg), PAIR(inc), PAIR(dec) };

#define MOVING(name, n) \
  HANDLER(name##n##_rr) { put(i->dst, get(i->src, n), n); NEXT; } \
  HANDLER(name##n##_ri) { put(i->dst, i->imm, n); NEXT; } \
  PLACED(name##n##_rm, put(i->dst, load(i, at, n), n);) \
  PLACED(name##n##_mr, store(i, at, get(i->src, n), n);) \
  PLACED(name##n##_mi, store(i, at, i->imm, n);)
SIZES(MOVING, mov)
static const Run moves[5][4] = FORMS(mov);

#define WIDENING(from, to) \
  HANDLER(movzx##from##to##_rr) { put(i->dst, get(i->src, from), to); NEXT; } \
  PLACED(movzx##from##to##_rm, put(i->dst, load(i, at, from), to);) \
  HANDLER(movsx##from##to##_rr) { put(i->dst, stretch(get(i->src, from), from), to); NEXT; } \
  PLACED(movsx##from##to##_rm, put(i->dst, stretch(load(i, at, from), from), to);)
WIDENING(1, 2)
WIDENING(1, 4)
WIDENING(1, 8)
WIDENING(2, 2)
WIDENING(2, 4)
WIDENING(2, 8)
WIDENING(4, 2)
WIDENING(4, 4)
WIDENING(4, 8)
#define WIDTHS(kind, form) { { kind##12_##form, kind##14_##form, kind##18_##form }, { kind##22_##form, kind##24_##form, kind##28_##form }, { kind##42_##form, kind##44_##form, kind##48_##form } }
static const Run widen[2][2][3][3] = { { WIDTHS(movzx, rr), WIDTHS(movzx, rm) }, { WIDTHS(movsx, rr), WIDTHS(movsx, rm) } };

PLACED(lea2, put(i->dst, at, 2);)
PLACED(lea4, put(i->dst, at, 4);)
PLACED(lea8, cpu.r[i->dst] = at;)
HANDLER(settle_address) { cpu.r[TEMP] = i->size == 4 ? (u32)address(i) + cpu.r[i->src] : address(i) + cpu.r[i->src]; NEXT; }

INLINE void push(Insn *i, u64 value, int size) {
  store(i, cpu.r[RSP] - size, value, size);
  cpu.r[RSP] -= size;
}

INLINE u64 pop(Insn *i, int size) {
  u64 value = load(i, cpu.r[RSP], size);
  cpu.r[RSP] += size;
  return value;
}

HANDLER(push_r) { push(i, cpu.r[i->src], 8); NEXT; }
HANDLER(pop_r) { u64 value = pop(i, 8); cpu.r[i->dst] = value; NEXT; }
HANDLER(push_i) { push(i, i->imm, 8); NEXT; }
HANDLER(push_m) { push(i, load(i, address(i), 8), 8); NEXT; }
HANDLER(push2_r) { push(i, get(i->src, 2), 2); NEXT; }
HANDLER(pop2_r) { u64 value = pop(i, 2); put(i->dst, value, 2); NEXT; }
HANDLER(push2_i) { push(i, i->imm, 2); NEXT; }
HANDLER(push2_m) { push(i, load(i, address(i), 2), 2); NEXT; }

HANDLER(pop_m) {
  u64 value = load(i, cpu.r[RSP], i->size), before = cpu.r[RSP];
  cpu.r[RSP] += i->size;
  u64 at = address(i);
  cpu.r[RSP] = before;
  store(i, at, value, i->size);
  cpu.r[RSP] += i->size;
  NEXT;
}

static u64 read_place(Insn *i) {
  if (!(i->mode & MEMORY)) return get(i->src, i->size);
  return load_slowly(i, address(i), i->size);
}

static void write_place(Insn *i, u64 value) {
  if (i->mode & MEMORY) store_slowly(i, address(i), value, i->size);
  else put(i->src, value, i->size);
}

static u64 read_for_change(Insn *i) {
  if (i->mode & MEMORY) check(i, address(i), i->size, WRITE);
  return read_place(i);
}

static u64 shl(u64 a, u32 n, int size) {
  u32 bits = size * 8;
  u64 r = n < bits ? a << n : 0;
  u32 out = n <= bits ? a >> (bits - n) & 1 : 0;
  keep_result(r, out | ((u32)(r >> (bits - 1) & 1) ^ out) << 1, size);
  return r;
}

static u64 shr(u64 a, u32 n, int size) {
  u32 out = a >> (n - 1) & 1;
  keep_result(a >> n, out | (a >> (size * 8 - 1) & 1) << 1, size);
  return a >> n;
}

static u64 sar(u64 a, u32 n, int size) {
  i64 wide = stretch(a, size);
  keep_result(wide >> n, wide >> (n - 1) & 1, size);
  return wide >> n;
}

static u64 rol(u64 a, u32 n, int size) {
  u32 bits = size * 8, by = n & (bits - 1);
  u64 r = by ? cut(a << by | a >> (bits - by), size) : a;
  change(CF | OF, (r & 1) | ((r >> (bits - 1) ^ r) & 1) * OF);
  return r;
}

static u64 ror(u64 a, u32 n, int size) {
  u32 bits = size * 8, by = n & (bits - 1);
  u64 r = by ? cut(a >> by | a << (bits - by), size) : a;
  change(CF | OF, (r >> (bits - 1) & 1) | ((r >> (bits - 1) ^ r >> (bits - 2)) & 1) * OF);
  return r;
}

static u64 rcl(u64 a, u32 n, int size) {
  u32 bits = size * 8, in = carry();
  for (u32 k = n % (bits + 1); k; k--) {
    u32 out = a >> (bits - 1) & 1;
    a = cut(a << 1 | in, size);
    in = out;
  }
  change(CF | OF, in | ((a >> (bits - 1) & 1) ^ in) * OF);
  return a;
}

static u64 rcr(u64 a, u32 n, int size) {
  u32 bits = size * 8, in = carry();
  for (u32 k = n % (bits + 1); k; k--) {
    u32 out = a & 1;
    a = a >> 1 | (u64)in << (bits - 1);
    in = out;
  }
  change(CF | OF, in | ((a >> (bits - 1) ^ a >> (bits - 2)) & 1) * OF);
  return a;
}

static u64 (*const shifts[8])(u64 a, u32 n, int size) = { rol, ror, rcl, rcr, shl, shr, shl, sar };

HANDLER(shift_any) {
  u32 n = (i->mode & LOOSE ? cpu.r[RCX] : i->imm) & (i->size == 8 ? 63 : 31);
  u64 a = read_for_change(i);
  write_place(i, n ? shifts[i->kind](a, n, i->size) : a);
  NEXT;
}

INLINE u64 quick_shl(u64 a, u32 n, int size) { keep_result(a << n, (a << (n - 1) >> (size * 8 - 1) & 1) * 3 ^ (a << n >> (size * 8 - 1) & 1) << 1, size); return a << n; }
INLINE u64 quick_shr(u64 a, u32 n, int size) { keep_result(a >> n, (a >> (n - 1) & 1) | (a >> (size * 8 - 1) & 1) << 1, size); return a >> n; }
INLINE u64 quick_sar(u64 a, u32 n, int size) { i64 wide = stretch(a, size); keep_result(wide >> n, wide >> (n - 1) & 1, size); return wide >> n; }
#define SHIFTING(name, n) HANDLER(name##n) { put(i->src, quick_##name(get(i->src, n), i->imm, n), n); NEXT; }
SHIFTING(shl, 4)
SHIFTING(shl, 8)
SHIFTING(shr, 4)
SHIFTING(shr, 8)
SHIFTING(sar, 4)
SHIFTING(sar, 8)

static u64 shift_double(u64 a, u64 b, u32 n, int size, int left) {
  u32 bits = size * 8;
  if (n > bits) {
    n -= bits;
    u64 other = a;
    a = b, b = other;
  }
  u64 r = left ? a << n | (n < bits ? b >> (bits - n) : b) : cut(a, size) >> n | (n < 64 ? b << (bits - n) : 0);
  u32 out = (left ? a >> (bits - n) : a >> (n - 1)) & 1;
  keep_result(r, out | (u32)((a ^ r) >> (bits - 1) & 1) << 1, size);
  return r;
}

HANDLER(shift_pair) {
  u32 n = (i->mode & LOOSE ? cpu.r[RCX] : i->imm) & (i->size == 8 ? 63 : 31);
  u64 a = read_for_change(i);
  write_place(i, n ? shift_double(a, get(i->dst, i->size), n, i->size, i->kind) : a);
  NEXT;
}

static void multiply_wide(u64 a, u64 b, u64 *high, u64 *low) {
  u64 al = (u32)a, ah = a >> 32, bl = (u32)b, bh = b >> 32;
  u64 ll = al * bl, lh = al * bh, hl = ah * bl, hh = ah * bh;
  u64 middle = (ll >> 32) + (u32)lh + (u32)hl;
  *low = middle << 32 | (u32)ll;
  *high = hh + (lh >> 32) + (hl >> 32) + (middle >> 32);
}

static u64 multiply_signed(i64 a, i64 b, u64 *low) {
  u64 high;
  multiply_wide(a, b, &high, low);
  return high - (a < 0 ? b : 0) - (b < 0 ? a : 0);
}

static u32 product_flags(int fits) { return fits ? 0 : CARRY | OVERFLOW; }

INLINE u64 imul(u64 a, u64 b, int size) {
  if (size < 8) {
    i64 r = stretch(a, size) * stretch(b, size);
    keep_result(r, product_flags(stretch(r, size) == r), size);
    return r;
  }
  u64 low, high = multiply_signed(a, b, &low);
  keep_result(low, product_flags(high == (u64)((i64)low >> 63)), size);
  return low;
}

#define TIMES(n) \
  HANDLER(imul##n##_rr) { put(i->dst, imul(get(i->dst, n), get(i->src, n), n), n); NEXT; } \
  HANDLER(imul##n##_rm) { u64 b = load(i, address(i), n); put(i->dst, imul(get(i->dst, n), b, n), n); NEXT; } \
  HANDLER(imul##n##_rri) { put(i->dst, imul(get(i->src, n), i->imm, n), n); NEXT; } \
  HANDLER(imul##n##_rmi) { u64 a = load(i, address(i), n); put(i->dst, imul(a, i->imm, n), n); NEXT; }
TIMES(2)
TIMES(4)
TIMES(8)
static const Run products[4][3] = {
  { imul2_rr, imul4_rr, imul8_rr }, { imul2_rm, imul4_rm, imul8_rm },
  { imul2_rri, imul4_rri, imul8_rri }, { imul2_rmi, imul4_rmi, imul8_rmi },
};

static void put_wide(u64 high, u64 low, int size) {
  if (size == 1) {
    put(RAX, (low & 255) | (high & 255) << 8, 2);
    return;
  }
  put(RAX, low, size);
  put(RDX, high, size);
}

HANDLER(mul_wide) {
  u64 b = read_place(i), a = get(RAX, i->size), high, low;
  multiply_wide(a, b, &high, &low);
  if (i->size < 8) high = low >> i->size * 8;
  put_wide(high, low, i->size);
  keep_result(low, product_flags(!cut(high, i->size)), i->size);
  NEXT;
}

HANDLER(imul_wide) {
  int size = i->size;
  i64 b = stretch(read_place(i), size), a = stretch(cpu.r[RAX], size);
  u64 low, high = multiply_signed(a, b, &low);
  if (size < 8) high = low >> size * 8;
  put_wide(high, low, size);
  int fits = size < 8 ? stretch(low, size) == (i64)low : high == (u64)((i64)low >> 63);
  keep_result(low, product_flags(fits), size);
  NEXT;
}

static u64 divide_step(u64 high, u64 next, u64 by, u64 *rest) {
  u64 top = by >> 32, low = (u32)by, guess = high / top, left = high % top;
  while (guess >> 32 || guess * low > (left << 32 | next)) {
    guess--;
    left += top;
    if (left >> 32) break;
  }
  *rest = (high << 32 | next) - guess * by;
  return guess;
}

static u64 divide_wide(u64 high, u64 low, u64 by, u64 *rest) {
  if (!high) {
    *rest = low % by;
    return low / by;
  }
  int n = __builtin_clzll(by);
  by <<= n;
  if (n) high = high << n | low >> (64 - n);
  low <<= n;
  u64 left, a = divide_step(high, low >> 32, by, &left), b = divide_step(left, (u32)low, by, &left);
  *rest = left >> n;
  return a << 32 | b;
}

_Noreturn COLD void bad_division(Insn *i) { trap(i, SIGFPE, 1, i->next - i->length); }

HANDLER(div_wide) {
  int size = i->size;
  u64 by = read_place(i), high = get(RDX, size), low = get(RAX, size), rest;
  if (size == 1) high = get(1, 1), low = get(0, 1);
  if (size < 8) low |= high << size * 8, high = 0;
  if (high >= by) bad_division(i);
  u64 result = divide_wide(high, low, by, &rest);
  if (size < 8 && result >> size * 8) bad_division(i);
  put_wide(rest, result, size);
  NEXT;
}

static u64 magnitude(i64 value) { return value < 0 ? -(u64)value : value; }

HANDLER(idiv_wide) {
  int size = i->size;
  i64 by = stretch(read_place(i), size);
  u64 low = cpu.r[RAX], high = cpu.r[RDX], rest;
  if (size == 1) low = stretch(low, 2);
  if (size == 2) low = (i32)(cut(low, 2) | high << 16);
  if (size == 4) low = (u32)low | high << 32;
  if (size < 8) high = (i64)low >> 63;
  int below = (i64)high < 0, opposite = below != (by < 0);
  if (below) high = ~high + !low, low = -low;
  if (high >= magnitude(by)) bad_division(i);
  u64 result = divide_wide(high, low, magnitude(by), &rest);
  if (result > (1ull << (size * 8 - 1)) - !opposite) bad_division(i);
  put_wide(below ? -rest : rest, opposite ? -result : result, size);
  NEXT;
}

HANDLER(cbw) { put(RAX, stretch(cpu.r[RAX], i->size / 2), i->size); NEXT; }
HANDLER(cqo) { put(RDX, stretch(cpu.r[RAX], i->size) >> 63, i->size); NEXT; }

HANDLER(xchg_rm) {
  u64 theirs = read_for_change(i), ours = get(i->dst, i->size);
  write_place(i, ours);
  put(i->dst, theirs, i->size);
  NEXT;
}

HANDLER(xadd) {
  u64 theirs = read_for_change(i), ours = get(i->dst, i->size);
  u64 sum = add(theirs, ours, 8);
  keep(SUM, theirs, ours, i->size);
  if (i->mode & MEMORY) write_place(i, sum);
  put(i->dst, theirs, i->size);
  if (!(i->mode & MEMORY)) write_place(i, sum);
  NEXT;
}

HANDLER(cmpxchg) {
  int size = i->size;
  u64 theirs = read_for_change(i), ours = get(RAX, size);
  keep(DIFFERENCE, ours, theirs, size);
  if (theirs == ours) write_place(i, get(i->dst, size));
  else put(RAX, theirs, size);
  NEXT;
}

HANDLER(cmpxchg_pair) {
  int size = i->size;
  u64 at = address(i);
  if (size == 8 && at & 15) forbidden(i);
  check(i, at, size * 2, WRITE);
  u64 low = load(i, at, 8), high = size == 8 ? load(i, at + 8, 8) : low >> 32;
  low = cut(low, size);
  int equal = low == get(RAX, size) && high == get(RDX, size);
  if (equal) {
    store_slowly(i, at, cpu.r[RBX], size);
    store_slowly(i, at + size, cpu.r[RCX], size);
  } else {
    put(RAX, low, size);
    put(RDX, high, size);
  }
  change(ZF, equal * ZF);
  NEXT;
}

HANDLER(bswap) {
  put(i->dst, i->size == 8 ? __builtin_bswap64(cpu.r[i->dst]) : i->size == 4 ? __builtin_bswap32(cpu.r[i->dst]) : 0, i->size);
  NEXT;
}

static u64 reversed(u64 value, int size) { return __builtin_bswap64(value) >> above(size); }
HANDLER(movbe_load) { put(i->dst, reversed(load_slowly(i, address(i), i->size), i->size), i->size); NEXT; }
HANDLER(movbe_store) { store_slowly(i, address(i), reversed(get(i->dst, i->size), i->size), i->size); NEXT; }

enum { TEST, SET, RESET, FLIP };
static u64 with_bit(u64 value, u64 bit, int kind) {
  switch (kind) {
    case SET: return value | bit;
    case RESET: return value & ~bit;
    case FLIP: return value ^ bit;
    default: return value;
  }
}

INLINE void touch_bit(Insn *i, u64 at, u64 n) {
  int size = i->size, memory = i->mode & MEMORY;
  if (memory && i->kind != TEST) check(i, at, size, WRITE);
  u64 value = memory ? load_slowly(i, at, size) : get(i->src, size), bit = 1ull << (n & (size * 8 - 1));
  u64 next = with_bit(value, bit, i->kind);
  if (i->kind != TEST) memory ? store_slowly(i, at, next, size) : put(i->src, next, size);
  change(CF, (value & bit) != 0);
}

HANDLER(bit_i) { touch_bit(i, i->mode & MEMORY ? address(i) : 0, i->imm); NEXT; }

HANDLER(bit_r) {
  i64 n = stretch(cpu.r[i->dst], i->size);
  u64 at = i->mode & MEMORY ? address(i) + (n >> (i->size == 8 ? 6 : i->size == 4 ? 5 : 4)) * i->size : 0;
  touch_bit(i, at, n);
  NEXT;
}

HANDLER(bsf) {
  u64 value = read_place(i);
  if (value) put(i->dst, __builtin_ctzll(value), i->size);
  keep_given(value ? 0 : ZF);
  NEXT;
}

HANDLER(bsr) {
  u64 value = read_place(i);
  if (value) put(i->dst, 63 - __builtin_clzll(value), i->size);
  keep_given(value ? 0 : ZF);
  NEXT;
}

HANDLER(tzcnt) {
  u64 value = read_place(i), r = value ? (u64)__builtin_ctzll(value) : i->size * 8u;
  put(i->dst, r, i->size);
  keep_given((value ? 0 : CF) | (r ? 0 : ZF));
  NEXT;
}

HANDLER(lzcnt) {
  u64 value = read_place(i), r = value ? __builtin_clzll(value) - above(i->size) : i->size * 8u;
  put(i->dst, r, i->size);
  keep_given((value ? 0 : CF) | (r ? 0 : ZF));
  NEXT;
}

HANDLER(popcnt) {
  u64 value = read_place(i);
  put(i->dst, __builtin_popcountll(value), i->size);
  keep_given(value ? 0 : ZF);
  NEXT;
}

#define EACH_CONDITION(form) form(0) form(1) form(2) form(3) form(4) form(5) form(6) form(7) form(8) form(9) form(10) form(11) form(12) form(13) form(14) form(15)
#define ALL_CONDITIONS(name) { name##0, name##1, name##2, name##3, name##4, name##5, name##6, name##7, name##8, name##9, name##10, name##11, name##12, name##13, name##14, name##15 }

static Insn *enter(u64 rip);
COLD Insn *bind(Insn *i) {
  u64 before = changes;
  Insn *to = enter(i->imm);
  if (before == changes) i->link = to;
  return to;
}

INLINE Insn *follow(Insn *i) { return LIKELY(i->link) ? i->link : bind(i); }

#define JUMPING(n) HANDLER(jump##n) { return holds_true(n) ? follow(i) : i + 1; }
#define SETTING(n) HANDLER(set##n) { put(i->src, holds_true(n), 1); NEXT; }
#define PICKING(n) HANDLER(pick##n) { if (holds_true(n)) cpu.r[i->dst] = cpu.r[i->src]; NEXT; }
EACH_CONDITION(JUMPING)
EACH_CONDITION(SETTING)
EACH_CONDITION(PICKING)
static const Run jumps[16] = ALL_CONDITIONS(jump), sets[16] = ALL_CONDITIONS(set), picks[16] = ALL_CONDITIONS(pick);

HANDLER(set_m) { store_slowly(i, address(i), satisfied(i->kind), 1); NEXT; }

HANDLER(pick_any) {
  u64 value = read_place(i);
  put(i->dst, satisfied(i->kind) ? value : get(i->dst, i->size), i->size);
  NEXT;
}

HANDLER(clear) {
  cpu.r[i->dst] = 0;
  keep(SUM, 0, 0, 8);
  NEXT;
}

typedef struct {
  u64 rip;
  Insn *to;
} Place;
enum { RECENT = 1 << 12 };
static Place recent[RECENT];

INLINE Place *recall(u64 rip) { return &recent[(rip ^ rip >> 12) & (RECENT - 1)]; }

INLINE Insn *go(u64 rip) {
  Place *p = recall(rip);
  return LIKELY(p->rip == rip && p->to) ? p->to : enter(rip);
}

HANDLER(jump_to) { return follow(i); }
HANDLER(jump_r) { return go(cpu.r[i->src]); }
HANDLER(jump_m) { return go(load(i, address(i), 8)); }
HANDLER(call_to) { push(i, i->next, 8); return follow(i); }
HANDLER(call_r) { u64 to = cpu.r[i->src]; push(i, i->next, 8); return go(to); }
HANDLER(call_m) { u64 to = load(i, address(i), 8); push(i, i->next, 8); return go(to); }
HANDLER(ret) { return go(pop(i, 8)); }
HANDLER(ret_i) { u64 to = pop(i, 8); cpu.r[RSP] += i->imm; return go(to); }

HANDLER(leave_frame) {
  u64 base = cpu.r[RBP], saved = load(i, base, 8);
  cpu.r[RSP] = base + 8;
  cpu.r[RBP] = saved;
  NEXT;
}

HANDLER(enter_frame) {
  u64 base = cpu.r[RSP] - 8;
  if (i->kind) illegal(i);
  check(i, base, 8, WRITE);
  check(i, base - i->imm, 1, WRITE);
  store(i, base, cpu.r[RBP], 8);
  cpu.r[RBP] = base;
  cpu.r[RSP] = base - i->imm;
  NEXT;
}

HANDLER(loop_while) {
  u64 count = i->size == 4 ? (u32)(cpu.r[RCX] - 1) : cpu.r[RCX] - 1;
  cpu.r[RCX] = count;
  int go_on = count && (i->kind == 2 || zero() == i->kind);
  return go_on ? follow(i) : i + 1;
}

HANDLER(jump_empty) { return get(RCX, i->size) ? i + 1 : follow(i); }

HANDLER(push_flags) { push(i, all_flags(), i->size); NEXT; }
HANDLER(pop_flags) { u64 bits = pop(i, i->size); set_all_flags(bits); NEXT; }
HANDLER(lahf) { ((u8 *)cpu.r)[1] = (status() & 0xd5) | 2; NEXT; }
HANDLER(sahf) { change(0xd5, ((u8 *)cpu.r)[1] & 0xd5); NEXT; }
HANDLER(clc) { change(CF, 0); NEXT; }
HANDLER(stc) { change(CF, CF); NEXT; }
HANDLER(cmc) { change(CF, !carry()); NEXT; }
HANDLER(cld) { cpu.step = 1; NEXT; }
HANDLER(std_) { cpu.step = -1; NEXT; }
HANDLER(nop) { NEXT; }
HANDLER(undefined) { illegal(i); }
HANDLER(privileged) { forbidden(i); }

HANDLER(breakpoint) {
  outcome.signal = SIGTRAP;
  outcome.code = 128;
  outcome.address = 0;
  cpu.rip = i->next;
  leave(FAULTED);
}

HANDLER(nowhere) {
  cpu.rip = i->imm;
  outcome.signal = SIGSEGV;
  outcome.code = 1;
  outcome.address = i->disp;
  leave(FAULTED);
}

HANDLER(andn) { u64 b = read_place(i); put(i->dst, logic(~get(i->other, i->size) & b, i->size), i->size); NEXT; }

HANDLER(bextr) {
  u64 value = read_place(i), start = cpu.r[i->other] & 255, count = cpu.r[i->other] >> 8 & 255;
  u64 r = start < 64 ? value >> start : 0;
  if (count < 64) r &= (1ull << count) - 1;
  put(i->dst, logic(r, i->size), i->size);
  NEXT;
}

HANDLER(bls) {
  u64 a = read_place(i), r = i->kind == 1 ? a & (a - 1) : i->kind == 2 ? a ^ (a - 1) : a & -a;
  put(i->other, r, i->size);
  keep_result(r, (i->kind == 3) == (a != 0), i->size);
  NEXT;
}

HANDLER(bzhi) {
  u64 a = read_place(i), n = cpu.r[i->other] & 255, bits = i->size * 8;
  u64 r = n < bits ? a & ((1ull << n) - 1) : a;
  put(i->dst, r, i->size);
  keep_result(r, n >= bits, i->size);
  NEXT;
}

HANDLER(pdep) {
  u64 mask = read_place(i), from = cpu.r[i->other], r = 0;
  for (; mask; mask &= mask - 1, from >>= 1) if (from & 1) r |= mask & -mask;
  put(i->dst, r, i->size);
  NEXT;
}

HANDLER(pext) {
  u64 mask = read_place(i), from = cpu.r[i->other], r = 0;
  for (u64 bit = 1; mask; mask &= mask - 1, bit <<= 1) if (from & mask & -mask) r |= bit;
  put(i->dst, r, i->size);
  NEXT;
}

HANDLER(mulx) {
  u64 b = read_place(i), high, low;
  multiply_wide(get(RDX, i->size), b, &high, &low);
  if (i->size == 4) high = low >> 32;
  put(i->other, low, i->size);
  put(i->dst, high, i->size);
  NEXT;
}

HANDLER(shift_plain) {
  int size = i->size;
  u64 a = read_place(i);
  u32 n = (i->mode & LOOSE ? cpu.r[i->other] : i->imm) & (size * 8 - 1);
  switch (i->kind) {
    case 0: a = n ? a >> n | a << (size * 8 - n) : a; break;
    case 1: a <<= n; break;
    case 2: a = stretch(a, size) >> n; break;
    default: a >>= n;
  }
  put(i->dst, a, size);
  NEXT;
}

HANDLER(add_carry) {
  u64 b = read_place(i), a = get(i->dst, i->size), flag = i->kind ? OF : CF;
  u64 in = i->kind ? overflow() : carry(), sum = cut(a + b + in, i->size);
  int out = in ? sum <= a : sum < a;
  put(i->dst, sum, i->size);
  change(flag, out * flag);
  NEXT;
}

HANDLER(crc32) {
  u64 value = read_place(i);
  u32 sum = (u32)cpu.r[i->dst];
  for (int k = 0; k < i->size; k++) {
    sum ^= value >> k * 8 & 255;
    for (int n = 0; n < 8; n++) sum = sum >> 1 ^ (sum & 1 ? 0x82f63b78u : 0);
  }
  cpu.r[i->dst] = sum;
  NEXT;
}
