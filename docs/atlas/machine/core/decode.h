#pragma once
#include "special.h"
#include "strings.h"
#include "table.h"
#include "fast.h"

enum { ARENA = 1 << 18, PLACES = 1 << 17, LONGEST = 128, SHEETS = 1 << 12, SPAN = 15 };
enum { FINE, UNKNOWN, ABSENT, ENDLESS_CODE };

static Insn arena[ARENA];
static Place places[PLACES];
static u64 sheets[SHEETS];
static u32 homes[PLACES / 2 + 1], used, filled, marked;
static int passing;

typedef struct {
  const u8 *bytes;
  u8 room[16];
  u32 at, have;
  int problem, last, size;
  u8 rexed, r, x, b, wide, half, narrow, lock, repeat, vex, tall;
  u8 prefix, map, other, segment;
  u8 mod, reg, rm, part;
  u8 base, index, scale, relative;
  i64 disp;
  Insn *site, *branch;
} Scan;
static Scan scan;

HANDLER(system_call);

static void refuse(void) { scan.problem = UNKNOWN; }

static Insn *plant(Run run) {
  static const Insn blank = { .base = NONE, .index = NONE, .src = 0 };
  Insn *i = &arena[used++];
  *i = blank;
  i->run = run;
  return i;
}

static void plant_last(Run run) {
  plant(run);
  scan.last = 1;
}

static u8 take_byte(void) {
  if (scan.at < scan.have && scan.at < SPAN) return scan.bytes[scan.at++];
  if (!scan.problem) scan.problem = scan.at >= SPAN ? ENDLESS_CODE : ABSENT;
  return 0;
}

static u64 take_plain(int size) {
  u64 value = 0;
  for (int k = 0; k < size; k++) value |= (u64)take_byte() << k * 8;
  return value;
}

static i64 take_signed(int size) { return stretch(take_plain(size), size); }
static i64 take_immediate(int size) { return take_signed(LEAST(size, 4)); }

static void take_pair(void) {
  u8 pair = take_byte();
  scan.scale = pair >> 6;
  scan.index = (pair >> 3 & 7) | scan.x;
  scan.base = (pair & 7) | scan.b;
  if ((pair & 7) == 5 && scan.mod == 0) scan.base = NONE, scan.disp = take_signed(4);
}

static void attach(Insn *i) {
  i->base = scan.base;
  i->index = scan.index;
  i->scale = scan.scale;
  i->disp = scan.disp;
  if (scan.relative) scan.site = i;
}

static void settle_place(void) {
  if (scan.segment != NONE && !scan.narrow && scan.base == NONE) scan.base = scan.segment;
  else if (scan.segment != NONE && !scan.narrow && scan.index == NONE) scan.index = scan.segment, scan.scale = 0;
  else if (scan.segment != NONE || scan.narrow) {
    Insn *i = plant(settle_address);
    i->size = scan.narrow ? 4 : 8;
    i->src = scan.segment;
    attach(i);
    scan.base = TEMP;
    scan.index = NONE;
    scan.scale = scan.relative = 0;
    scan.disp = 0;
  }
}

static void take_place(int lanes_index) {
  scan.base = scan.rm | scan.b;
  scan.index = NONE;
  if (scan.rm == 4) take_pair();
  if (scan.rm == 5 && scan.mod == 0) scan.base = NONE, scan.disp = take_signed(4), scan.relative = 1;
  if (scan.mod == 1) scan.disp = take_signed(1);
  if (scan.mod == 2) scan.disp = take_signed(4);
  if (lanes_index) return;
  if (scan.index == 4) scan.index = NONE;
  settle_place();
}

static void take_form(int lanes_index) {
  u8 form = take_byte();
  scan.mod = form >> 6;
  scan.part = form >> 3 & 7;
  scan.reg = scan.part | scan.r;
  scan.rm = form & 7;
  if (scan.mod != 3) take_place(lanes_index);
  else scan.rm |= scan.b;
}

static void take_modrm(void) { take_form(0); }

static int row_of(int size) { return __builtin_ctz(size); }
static u8 piece(int r, int size) { return size > 1 ? r : scan.rexed || r < 4 ? r * 8 : (r - 4) * 8 + 1; }

typedef const Run (*Forms)[4];

static void plant_into_place(Forms forms, int size) {
  Insn *i = plant(forms[scan.mod == 3 ? RR : MR][row_of(size)]);
  if (scan.mod == 3) i->dst = piece(scan.rm, size);
  else attach(i);
  i->src = piece(scan.reg, size);
}

static void plant_from_place(Forms forms, int size) {
  Insn *i = plant(forms[scan.mod == 3 ? RR : RM][row_of(size)]);
  if (scan.mod == 3) i->src = piece(scan.rm, size);
  else attach(i);
  i->dst = piece(scan.reg, size);
}

static void plant_constant(Forms forms, int size, i64 value) {
  Insn *i = plant(forms[scan.mod == 3 ? RI : MI][row_of(size)]);
  if (scan.mod == 3) i->dst = piece(scan.rm, size);
  else attach(i);
  i->imm = value;
}

static Insn *plant_place(Run run, int size) {
  Insn *i = plant(run);
  i->size = size;
  if (scan.mod == 3) i->src = piece(scan.rm, size);
  else i->mode = MEMORY, attach(i);
  i->dst = piece(scan.reg, size);
  return i;
}

static void plant_fixed(Forms forms, int size) {
  scan.mod = 3;
  scan.rm = RAX;
  plant_constant(forms, size, take_immediate(size));
}

static void plant_jump(Run run, int size) {
  Insn *i = plant(run);
  i->imm = take_signed(size);
  scan.branch = i;
}

static int is_clearing(int op, int size) { return (op == 5 || op == 6) && size >= 4 && scan.mod == 3 && scan.reg == scan.rm; }

static void decode_arithmetic(u8 b) {
  int op = b >> 3 & 7, size = b & 1 ? scan.size : 1, form = b >> 1 & 3;
  if (form == 3) return refuse();
  if (form == 2) return plant_fixed(binary[op], size);
  take_modrm();
  if (is_clearing(op, size)) plant(clear)->dst = scan.reg;
  else if (form) plant_from_place(binary[op], size);
  else plant_into_place(binary[op], size);
}

static void decode_stack(u8 b) {
  int r = (b & 7) | scan.b;
  int small = scan.size == 2;
  Insn *i = plant(b < 0x58 ? (small ? push2_r : push_r) : small ? pop2_r : pop_r);
  i->src = i->dst = r;
}

static void decode_constant(u8 b) {
  int size = b & 8 ? scan.size : 1;
  Insn *i = plant(moves[RI][row_of(size)]);
  i->dst = piece((b & 7) | scan.b, size);
  i->imm = take_signed(size);
}

static void decode_swap(u8 b) {
  int r = (b & 7) | scan.b;
  if (r == RAX || (b == 0x90 && scan.repeat == 0xf3)) return (void)plant(nop);
  scan.mod = 3;
  scan.reg = RAX;
  scan.rm = r;
  plant_place(xchg_rm, scan.size);
}

static void plant_string(Run run, u8 b) {
  Insn *i = plant(run);
  i->size = b & 1 ? scan.size : 1;
  i->kind = scan.repeat == 0xf3 ? WHILE : scan.repeat == 0xf2 ? UNTIL : ONCE;
  i->src = scan.segment;
  if (scan.narrow) i->mode = LOOSE;
}

static void plant_shift(int size, int by_register, u64 count) {
  static const Run quick[4][2] = { { shl4, shl8 }, { shr4, shr8 }, { shl4, shl8 }, { sar4, sar8 } };
  count &= size == 8 ? 63 : 31;
  int fast = scan.mod == 3 && size >= 4 && scan.part >= 4 && !by_register && count;
  Insn *i = plant_place(fast ? quick[scan.part - 4][size == 8] : shift_any, size);
  i->kind = scan.part;
  i->imm = count;
  if (by_register) i->mode |= LOOSE;
}

static void decode_shift(u8 b) {
  int size = b & 1 ? scan.size : 1, constant = b < 0xd0;
  take_modrm();
  plant_shift(size, !constant && b & 2, constant ? take_byte() : 1);
}

static void decode_group_one(u8 b) {
  int size = b == 0x80 ? 1 : scan.size;
  take_modrm();
  plant_constant(binary[scan.part], size, b == 0x81 ? take_immediate(size) : take_signed(1));
}

static void plant_alone(int op, int size) {
  Insn *i = plant(unary[op][scan.mod != 3][row_of(size)]);
  if (scan.mod == 3) i->dst = piece(scan.rm, size);
  else attach(i);
}

static void decode_group_three(u8 b) {
  static const Run wide[4] = { mul_wide, imul_wide, div_wide, idiv_wide };
  int size = b & 1 ? scan.size : 1;
  take_modrm();
  if (scan.part < 2) plant_constant(binary[8], size, take_immediate(size));
  else if (scan.part < 4) plant_alone(scan.part - 2, size);
  else plant_place(wide[scan.part - 4], size);
}

static void plant_transfer(Run by_register, Run by_memory) {
  Insn *i = plant(scan.mod == 3 ? by_register : by_memory);
  if (scan.mod == 3) i->src = scan.rm;
  else attach(i);
}

static void decode_group_five(u8 b) {
  int size = b & 1 ? scan.size : 1;
  take_modrm();
  if (scan.part < 2) return plant_alone(scan.part + 2, size);
  if (b == 0xfe) return refuse();
  if (scan.part == 6) return scan.size == 2 ? plant_transfer(push2_r, push2_m) : plant_transfer(push_r, push_m);
  if (scan.part != 2 && scan.part != 4) return refuse();
  if (scan.part == 2) plant_transfer(call_r, call_m);
  else plant_transfer(jump_r, jump_m);
  scan.last = 1;
}

static void decode_absolute(u8 b) {
  int size = b & 1 ? scan.size : 1;
  scan.mod = 0;
  scan.reg = RAX;
  scan.base = scan.index = NONE;
  scan.disp = scan.narrow ? (i64)(u32)take_plain(4) : (i64)take_plain(8);
  scan.narrow = 0;
  settle_place();
  if (b & 2) plant_into_place(moves, size);
  else plant_from_place(moves, size);
}

static void decode_pop_place(void) {
  take_modrm();
  if (scan.part) return refuse();
  if (scan.mod != 3) plant_place(pop_m, scan.size == 2 ? 2 : 8);
  else plant(scan.size == 2 ? pop2_r : pop_r)->dst = scan.rm;
}

static void decode_product(u8 b) {
  int size = scan.size;
  take_modrm();
  Insn *i = plant(products[scan.mod == 3 ? 2 : 3][row_of(size) - 1]);
  if (scan.mod == 3) i->src = scan.rm;
  else attach(i);
  i->dst = scan.reg;
  i->imm = b & 2 ? take_signed(1) : take_immediate(size);
}

static void decode_lea(void) {
  static const Run forms[3] = { lea2, lea4, lea8 };
  scan.segment = NONE;
  take_modrm();
  if (scan.mod == 3) return refuse();
  Insn *i = plant(forms[row_of(scan.size) - 1]);
  i->dst = scan.reg;
  attach(i);
}

static void decode_push_constant(u8 b) {
  Insn *i = plant(scan.size == 2 ? push2_i : push_i);
  i->imm = b & 2 ? take_signed(1) : take_immediate(scan.size);
}

static void decode_return(u8 b) {
  if (b & 1) return plant_last(ret);
  Insn *i = plant(ret_i);
  i->imm = take_plain(2);
  scan.last = 1;
}

static void decode_enter(void) {
  Insn *i = plant(enter_frame);
  i->imm = take_plain(2);
  i->kind = take_byte();
}

static void decode_loop(u8 b) {
  plant_jump(b == 0xe3 ? jump_empty : loop_while, 1);
  scan.branch->kind = b & 3;
  scan.branch->size = scan.narrow ? 4 : 8;
}

static void decode_widen(int from, int signs) {
  int size = scan.size;
  take_modrm();
  Insn *i = plant(widen[signs][scan.mod != 3][row_of(from)][row_of(size) - 1]);
  if (scan.mod == 3) i->src = piece(scan.rm, from);
  else attach(i);
  i->dst = scan.reg;
}

static void plant_stack_float(Run run, int kind, int pops) {
  Insn *i = plant(run);
  i->src = scan.rm & 7;
  i->kind = kind;
  i->other = pops;
}

static void decode_float_alone(void) {
  int kind = (scan.part - 4) * 8 + (scan.rm & 7);
  if (kind >= 8 && kind < 15) return plant_stack_float(fpu_constant, kind - 8, 0);
  plant_stack_float(fpu_alone, kind, 0);
}

static void decode_float_stack(int group) {
  int part = scan.part, r = scan.rm & 7;
  int pop = group == 6;
  if (group == 0) return plant_stack_float(fpu_with_stack, part, 0);
  if (group == 1 && part == 0) return plant_stack_float(fpu_copy, 0, 0);
  if (group == 1 && part == 1) return plant_stack_float(fpu_exchange, 0, 0);
  if (group == 1 && part == 2 && r == 0) return (void)plant(nop);
  if (group == 1 && part >= 4) return decode_float_alone();
  if ((group == 2 || group == 3) && part < 4) return plant_stack_float(fpu_pick, (part == 3 ? 10 : 2 + part * 2) + (group & 1), 0);
  if (group == 2 && part == 5 && r == 1) return plant_stack_float(fpu_compare, 0, 2);
  if (group == 3 && part == 4 && r == 2) return (void)plant(fpu_clear);
  if (group == 3 && part == 4 && r == 3) return (void)plant(fpu_reset);
  if ((group == 3 || group == 7) && (part == 5 || part == 6)) return plant_stack_float(fpu_compare, 1, group == 7);
  if ((group == 4 || group == 6) && (part < 2 || part > 3)) return plant_stack_float(fpu_to_stack, part, pop);
  if (group == 6 && part == 3 && r == 1) return plant_stack_float(fpu_compare, 0, 2);
  if ((group == 5 || group == 7) && part == 0) return plant_stack_float(fpu_free, 0, group == 7);
  if (group == 5 && (part == 2 || part == 3)) return plant_stack_float(fpu_move, 0, part == 3);
  if (group == 5 && (part == 4 || part == 5)) return plant_stack_float(fpu_compare, 0, part == 5);
  if (group == 7 && part == 4 && r == 0) return (void)plant(fpu_store_status);
  refuse();
}

static void plant_memory_float(Run run, int size, int kind, int pops) {
  Insn *i = plant(run);
  i->mode = MEMORY;
  i->size = size;
  i->kind = kind;
  i->other = pops;
  attach(i);
}

static void decode_float_state(void) {
  static const Run states[4] = { fpu_load_all, fpu_load_control, fpu_store_all, fpu_store_control };
  plant_memory_float(states[scan.part - 4], 0, 0, 0);
}

static void decode_float_memory(int group) {
  int part = scan.part, form = group >> 1;
  if (!(group & 1)) return plant_memory_float(fpu_with_memory, form, part, 0);
  if (group == 1 && part >= 4) return decode_float_state();
  if (part == 0) return plant_memory_float(fpu_load, form, 0, 0);
  if ((group == 1 || group == 5) && (part == 2 || part == 3)) return plant_memory_float(fpu_store, form, 0, part == 3);
  if (group == 3 && part == 5) return plant_memory_float(fpu_load, 5, 0, 0);
  if (group == 3 && part == 7) return plant_memory_float(fpu_store, 5, 0, 1);
  if (group == 7 && part == 5) return plant_memory_float(fpu_load, 4, 0, 0);
  if (group == 7 && part == 7) return plant_memory_float(fpu_store_int, 8, 0, 1);
  if (group == 5 && part == 7) return plant_memory_float(fpu_store_status, 2, 0, 0);
  if (group > 1 && part < 4) return plant_memory_float(fpu_store_int, group == 3 ? 4 : group == 5 ? 8 : 2, part == 1, part != 2);
  refuse();
}

static void decode_float(u8 b) {
  take_modrm();
  if (scan.mod == 3) decode_float_stack(b & 7);
  else decode_float_memory(b & 7);
}

static void decode_selector(void) {
  take_modrm();
  if (scan.part > 5) return refuse();
  plant_place(read_selector, scan.mod == 3 ? scan.size : 2)->kind = scan.part;
}

static void plant_sized(Run run) { plant(run)->size = scan.size; }
static void plant_flags(Run run) { plant(run)->size = scan.size == 2 ? 2 : 8; }

static void decode_two(u8 b);
static void decode_vex(u8 b);

static void decode_one_byte(u8 b) {
  int size = b & 1 ? scan.size : 1;
  switch (b) {
    case 0x63: return decode_widen(LEAST(scan.size, 4), 1);
    case 0x68: case 0x6a: return decode_push_constant(b);
    case 0x69: case 0x6b: return decode_product(b);
    case 0x6c: case 0x6d: case 0x6e: case 0x6f: return plant_last(privileged);
    case 0x80: case 0x81: case 0x83: return decode_group_one(b);
    case 0x84: case 0x85: take_modrm(); return plant_into_place(binary[8], size);
    case 0x86: case 0x87: take_modrm(); return (void)plant_place(xchg_rm, size);
    case 0x88: case 0x89: take_modrm(); return plant_into_place(moves, size);
    case 0x8a: case 0x8b: take_modrm(); return plant_from_place(moves, size);
    case 0x8c: return decode_selector();
    case 0x8d: return decode_lea();
    case 0x8f: return decode_pop_place();
    case 0x98: return plant_sized(cbw);
    case 0x99: return plant_sized(cqo);
    case 0x9b: return (void)plant(nop);
    case 0x9c: return plant_flags(push_flags);
    case 0x9d: return plant_flags(pop_flags);
    case 0x9e: return (void)plant(sahf);
    case 0x9f: return (void)plant(lahf);
    case 0xa0: case 0xa1: case 0xa2: case 0xa3: return decode_absolute(b);
    case 0xa4: case 0xa5: return plant_string(move_string, b);
    case 0xa6: case 0xa7: return plant_string(compare_string, b);
    case 0xa8: case 0xa9: return plant_fixed(binary[8], size);
    case 0xaa: case 0xab: return plant_string(fill_string, b);
    case 0xac: case 0xad: return plant_string(load_string, b);
    case 0xae: case 0xaf: return plant_string(search_string, b);
    case 0xc0: case 0xc1: case 0xd0: case 0xd1: case 0xd2: case 0xd3: return decode_shift(b);
    case 0xc2: case 0xc3: return decode_return(b);
    case 0xc4: case 0xc5: return decode_vex(b);
    case 0xc6: case 0xc7: take_modrm(); return scan.part ? refuse() : plant_constant(moves, size, take_immediate(size));
    case 0xc8: return decode_enter();
    case 0xc9: return (void)plant(leave_frame);
    case 0xcc: case 0xf1: return plant_last(breakpoint);
    case 0xcd: take_byte(); return plant_last(privileged);
    case 0xd7: return plant_string(translate_byte, 0);
    case 0xe0: case 0xe1: case 0xe2: case 0xe3: return decode_loop(b);
    case 0xe8: scan.last = 1; return plant_jump(call_to, 4);
    case 0xe9: scan.last = 1; return plant_jump(jump_to, 4);
    case 0xeb: scan.last = 1; return plant_jump(jump_to, 1);
    case 0xe4: case 0xe5: case 0xe6: case 0xe7: case 0xec: case 0xed: case 0xee: case 0xef: return plant_last(privileged);
    case 0xf4: case 0xfa: case 0xfb: return plant_last(privileged);
    case 0xf5: return (void)plant(cmc);
    case 0xf6: case 0xf7: return decode_group_three(b);
    case 0xf8: return (void)plant(clc);
    case 0xf9: return (void)plant(stc);
    case 0xfc: return (void)plant(cld);
    case 0xfd: return (void)plant(std_);
    case 0xfe: case 0xff: return decode_group_five(b);
    default: refuse();
  }
}

static void decode_one(u8 b) {
  if (b < 0x40) return b == 0x0f ? decode_two(take_byte()) : decode_arithmetic(b);
  if ((b & 0xf0) == 0x50) return decode_stack(b);
  if ((b & 0xf0) == 0x70) return plant_jump(jumps[b & 15], 1);
  if ((b & 0xf8) == 0x90) return decode_swap(b);
  if ((b & 0xf0) == 0xb0) return decode_constant(b);
  if ((b & 0xf8) == 0xd8) return decode_float(b);
  decode_one_byte(b);
}

static void decode_pick(u8 b) {
  take_modrm();
  if (scan.mod == 3 && scan.size == 8) {
    Insn *i = plant(picks[b & 15]);
    i->dst = scan.reg;
    i->src = scan.rm;
  } else plant_place(pick_any, scan.size)->kind = b & 15;
}

static void decode_set(u8 b) {
  take_modrm();
  plant_place(scan.mod == 3 ? sets[b & 15] : set_m, 1)->kind = b & 15;
}

static void decode_bit(u8 b) {
  take_modrm();
  plant_place(bit_r, scan.size)->kind = b >> 3 & 3;
}

static void decode_bit_constant(void) {
  take_modrm();
  if (scan.part < 4) return refuse();
  Insn *i = plant_place(bit_i, scan.size);
  i->kind = scan.part & 3;
  i->imm = take_byte();
}

static void decode_shift_pair(u8 b) {
  take_modrm();
  Insn *i = plant_place(shift_pair, scan.size);
  i->kind = b < 0xa8;
  if (b & 1) i->mode |= LOOSE;
  else i->imm = take_byte();
}

static void decode_multiply(void) {
  take_modrm();
  Insn *i = plant(products[scan.mod != 3][row_of(scan.size) - 1]);
  if (scan.mod == 3) i->src = scan.rm;
  else attach(i);
  i->dst = scan.reg;
}

static void decode_group_nine(void) {
  take_modrm();
  if (scan.mod != 3) return scan.part == 1 ? (void)plant_place(cmpxchg_pair, scan.wide ? 8 : 4) : refuse();
  if (scan.part < 6) return refuse();
  if (scan.part == 7 && scan.repeat == 0xf3) return (void)(plant(zero_general)->dst = scan.rm);
  if (scan.repeat) return refuse();
  plant_place(draw, scan.size);
}

static void decode_count(u8 b) {
  int counted = scan.repeat == 0xf3;
  if (b == 0xb8 && !counted) return refuse();
  take_modrm();
  plant_place(b == 0xb8 ? popcnt : b == 0xbc ? (counted ? tzcnt : bsf) : counted ? lzcnt : bsr, scan.size);
}

static void decode_reverse(u8 b) {
  Insn *i = plant(bswap);
  i->size = scan.size;
  i->dst = (b & 7) | scan.b;
}

static void decode_system(void) {
  take_modrm();
  int which = scan.mod == 3 ? scan.part * 8 + (scan.rm & 7) : -1;
  if (which == 16) return (void)plant(read_features);
  if (which == 57) return (void)(plant(read_counter)->kind = 1);
  if (scan.mod == 3 && scan.part != 4 && which != 56) return refuse();
  plant_last(privileged);
}

static void decode_state_register(void) {
  if (scan.repeat == 0xf3 && scan.part < 4) {
    Insn *i = plant_place(scan.part < 2 ? read_segment : write_segment, scan.wide ? 8 : 4);
    i->kind = scan.part & 1;
  } else if (!scan.repeat && !scan.half && scan.part >= 5) plant(nop);
  else refuse();
}

static void decode_state_memory(void) {
  static const Run states[8] = { save_state, load_state, load_mxcsr, store_mxcsr, save_state, load_state, undefined, nop };
  if (scan.repeat || (scan.half && scan.part < 6)) return refuse();
  if (scan.vex && scan.part != 2 && scan.part != 3) return refuse();
  plant_place(scan.half ? nop : states[scan.part], 4)->kind = scan.part > 3;
}

static void decode_state(void) {
  take_modrm();
  if (scan.mod == 3) decode_state_register();
  else decode_state_memory();
}

static void decode_store_plain(void) {
  take_modrm();
  if (scan.mod == 3 || scan.half || scan.repeat) return refuse();
  plant_into_place(moves, scan.size);
}

static int decode_common(u8 b) {
  int size = b & 1 ? scan.size : 1;
  switch (b) {
    case 0x01: return decode_system(), 1;
    case 0x05: return plant(system_call), 1;
    case 0x0d: case 0x18: case 0x19: case 0x1a: case 0x1b: case 0x1c: case 0x1d: case 0x1e: case 0x1f: return take_modrm(), plant(nop), 1;
    case 0x31: return plant(read_counter), 1;
    case 0x77: return scan.half || scan.repeat ? refuse() : (void)plant(empty_fpu), 1;
    case 0xa2: return plant(identify), 1;
    case 0xa3: case 0xab: case 0xb3: case 0xbb: return decode_bit(b), 1;
    case 0xa4: case 0xa5: case 0xac: case 0xad: return decode_shift_pair(b), 1;
    case 0xae: return decode_state(), 1;
    case 0xaf: return decode_multiply(), 1;
    case 0xb0: case 0xb1: return take_modrm(), plant_place(cmpxchg, size), 1;
    case 0xb6: case 0xb7: return decode_widen(b & 1 ? 2 : 1, 0), 1;
    case 0xbe: case 0xbf: return decode_widen(b & 1 ? 2 : 1, 1), 1;
    case 0xb8: case 0xbc: case 0xbd: return decode_count(b), 1;
    case 0xba: return decode_bit_constant(), 1;
    case 0xc0: case 0xc1: return take_modrm(), plant_place(xadd, size), 1;
    case 0xc3: return decode_store_plain(), 1;
    case 0xc7: return decode_group_nine(), 1;
    case 0x06: case 0x08: case 0x09: case 0x20: case 0x21: case 0x22: case 0x23: case 0x30: case 0x32: case 0x33: return plant_last(privileged), 1;
    default: return 0;
  }
}

static int fits(const Row *row) {
  u32 r = row->rules;
  if (r & (scan.vex ? CLASSIC : MODERN) || r & (scan.mod == 3 ? AWAY : NEAR) || r & (scan.wide ? W0 : W1)) return 0;
  if (scan.vex && r & PLAIN && scan.other) return 0;
  return !(r & (scan.tall ? SHORT : LONG));
}

static const Row *find_row(u8 code) {
  u32 k = first_row[scan.prefix][scan.map][code];
  while (k && !fits(&rows[k - 1])) k = later_row[k - 1];
  return k ? &rows[k - 1] : 0;
}

static int width_of(int width, int size) {
  if (width == ALL) return size;
  if (width == DOUBLED) return size == 32 ? 32 : 8;
  return width & 128 ? size / (width & 15) : width;
}

static void set_mode(Insn *i, u32 rules) {
  if (scan.mod != 3) i->mode = MEMORY, attach(i);
  if (!scan.vex) i->mode |= LEGACY | (i->width == 16 && !(rules & FREE) ? ALIGNED : 0);
  if (rules & STRICT) i->mode |= ALIGNED;
}

static void plant_row(const Row *row, u8 code) {
  u32 rules = row->rules;
  int size = scan.tall && !(rules & SINGLE) ? 32 : 16, swapped = rules & SWAP;
  Insn *i = plant(rules & TWIN && size == 32 ? (Run)row->with : row->run);
  i->with = row->with;
  i->size = rules & GENERAL ? (scan.wide ? 8 : 4) : size;
  i->width = width_of(row->width, size);
  i->kind = row->kind;
  i->step = row->step;
  i->dst = swapped ? scan.rm : scan.reg;
  i->src = swapped ? scan.reg : scan.rm;
  i->other = scan.vex ? scan.other : i->dst;
  set_mode(i, rules);
  if (rules & BYTE) i->imm = take_byte();
  if (rules & MASKED) i->step = i->imm >> 4 & 15;
  if (code == 0xc2 && !scan.vex) i->imm &= 7;
}

static void decode_vector_shift(u8 code) {
  static const Lanes left[3] = { psllw, pslld, psllq }, right[3] = { psrlw, psrld, psrlq }, signs[2] = { psraw, psrad };
  int row = code - 0x71, part = scan.part, bytes = part & 1;
  Lanes run = part == 6 ? left[row] : part == 2 ? right[row] : part == 4 && row < 2 ? signs[row] : 0;
  if (row == 2 && bytes && part != 5 && part != 1) run = part == 7 ? pslldq : psrldq;
  if (!run || scan.prefix != P66 || scan.mod != 3) return refuse();
  Insn *i = plant(bytes ? lanes : lanes_shift);
  i->with = run;
  i->size = scan.tall ? 32 : 16;
  i->src = scan.rm;
  i->dst = scan.vex ? scan.other : scan.rm;
  i->mode = scan.vex ? 0 : LEGACY;
  i->imm = take_byte();
}

static void decode_fuse(u8 code) {
  int low = code & 15, order = (code >> 4) - 9;
  Insn *i = plant(fuse);
  i->size = low >= 9 && low & 1 ? 16 : scan.tall ? 32 : 16;
  i->kind = scan.wide ? 8 : 4;
  i->width = low >= 9 && low & 1 ? i->kind : i->size;
  i->step = order;
  i->imm = low == 6 ? 4 : low == 7 ? 5 : low < 10 ? 0 : low < 12 ? 2 : low < 14 ? 1 : 3;
  i->dst = scan.reg;
  i->other = scan.other;
  i->src = scan.rm;
  set_mode(i, 0);
}

static int is_fuse(u8 code) { return scan.map == 2 && scan.vex && scan.prefix == P66 && code >= 0x96 && code <= 0xbf && (code & 15) >= 6; }
static int is_gather(u8 code) { return scan.map == 2 && scan.vex && scan.prefix == P66 && code >= 0x90 && code <= 0x93; }

static void decode_gather(u8 code) {
  take_form(1);
  if (scan.mod == 3 || scan.rm != 4 || scan.segment != NONE || scan.narrow) return refuse();
  Insn *i = plant(gather);
  attach(i);
  i->size = scan.tall ? 32 : 16;
  i->kind = scan.wide ? 8 : 4;
  i->width = code & 1 ? 8 : 4;
  i->dst = scan.reg;
  i->other = scan.other;
  if (i->dst == i->other || i->dst == i->index || i->other == i->index) refuse();
}

static void decode_vector(u8 code) {
  scan.prefix = scan.vex ? scan.prefix : scan.repeat == 0xf3 ? PF3 : scan.repeat ? PF2 : scan.half ? P66 : P0;
  if (is_gather(code)) return decode_gather(code);
  take_modrm();
  if (is_fuse(code)) return decode_fuse(code);
  if (scan.map == 1 && code >= 0x71 && code <= 0x73) return decode_vector_shift(code);
  const Row *row = find_row(code);
  if (row) plant_row(row, code);
  else refuse();
}

static void plant_bits(Run run, int kind, int loose) {
  take_modrm();
  Insn *i = plant_place(run, scan.wide ? 8 : 4);
  i->other = scan.other;
  i->kind = kind;
  if (loose) i->mode |= LOOSE;
}

static void decode_bits(u8 code) {
  int p = scan.prefix;
  if (scan.tall) return refuse();
  if (scan.map == 3) {
    if (scan.other) return refuse();
    plant_bits(shift_plain, 0, 0);
    arena[used - 1].imm = take_byte();
  } else if (code == 0xf2 && p == P0) plant_bits(andn, 0, 0);
  else if (code == 0xf5 && p != P66) plant_bits(p == P0 ? bzhi : p == PF3 ? pext : pdep, 0, 0);
  else if (code == 0xf6 && p == PF2) plant_bits(mulx, 0, 0);
  else if (code == 0xf7) plant_bits(p == P0 ? bextr : shift_plain, p == P66 ? 1 : p == PF3 ? 2 : 3, 1);
  else if (code == 0xf3 && p == P0) {
    plant_bits(bls, 0, 0);
    arena[used - 1].kind = scan.part;
    if (!scan.part || scan.part > 3) refuse();
  } else refuse();
}

static int is_bits(u8 code) { return (scan.map == 2 && code >= 0xf2 && code <= 0xf7) || (scan.map == 3 && code == 0xf0 && scan.prefix == PF2); }

static void decode_vex(u8 b) {
  if (scan.rexed || scan.half || scan.repeat || scan.lock) return refuse();
  u8 form = take_byte();
  scan.r = ~form >> 4 & 8;
  scan.map = b == 0xc5 ? 1 : form & 31;
  if (b == 0xc4) {
    scan.x = ~form >> 3 & 8;
    scan.b = ~form >> 2 & 8;
    form = take_byte();
    scan.wide = form >> 7;
  }
  scan.vex = 1;
  scan.other = ~form >> 3 & 15;
  scan.tall = form >> 2 & 1;
  scan.prefix = form & 3;
  if (!scan.map || scan.map > 3) return refuse();
  u8 code = take_byte();
  if (is_bits(code)) return decode_bits(code);
  if (scan.map == 1 && code == 0x77) return scan.prefix || scan.other ? refuse() : (void)plant(scan.tall ? zero_all : zero_upper);
  if (scan.map == 1 && code == 0xae) return scan.prefix || scan.tall || scan.other ? refuse() : decode_state();
  decode_vector(code);
}

static void decode_checksum(u8 code) {
  take_modrm();
  plant_place(crc32, code == 0xf0 ? 1 : scan.size)->dst = scan.reg;
}

static void decode_reversed_move(u8 code) {
  take_modrm();
  if (scan.mod == 3) return refuse();
  plant_place(code == 0xf0 ? movbe_load : movbe_store, scan.size);
}

static void decode_carry(void) {
  int both = scan.repeat == 0xf3;
  if (scan.repeat == 0xf2 || (!both && !scan.half)) return refuse();
  take_modrm();
  plant_place(add_carry, scan.wide ? 8 : 4)->kind = both;
}

static void decode_three(int map) {
  u8 code = take_byte();
  scan.map = map;
  if (map == 2 && (code & 0xfe) == 0xf0) return scan.repeat == 0xf2 ? decode_checksum(code) : scan.repeat ? refuse() : decode_reversed_move(code);
  if (map == 2 && code == 0xf6) return decode_carry();
  decode_vector(code);
}

static void decode_two(u8 b) {
  if (b == 0x38 || b == 0x3a) return decode_three(b == 0x38 ? 2 : 3);
  if ((b & 0xf0) == 0x40) return decode_pick(b);
  if ((b & 0xf0) == 0x80) return plant_jump(jumps[b & 15], 4);
  if ((b & 0xf0) == 0x90) return decode_set(b);
  if ((b & 0xf8) == 0xc8) return decode_reverse(b);
  if (decode_common(b)) return;
  scan.map = 1;
  decode_vector(b);
}

static void set_rex(u8 rex) {
  scan.rexed = rex != 0;
  scan.wide = rex >> 3 & 1;
  scan.r = rex << 1 & 8;
  scan.x = rex << 2 & 8;
  scan.b = rex << 3 & 8;
}

static int is_prefix(u8 b) {
  switch (b) {
    case 0x66: return scan.half = 1;
    case 0x67: return scan.narrow = 1;
    case 0xf0: return scan.lock = 1;
    case 0xf2: case 0xf3: return scan.repeat = b;
    case 0x64: return scan.segment = FS;
    case 0x65: return scan.segment = GS;
    default: return b == 0x26 || b == 0x2e || b == 0x36 || b == 0x3e;
  }
}

static u8 take_prefixes(void) {
  for (;;) {
    u8 b = take_byte();
    if (is_prefix(b)) set_rex(0);
    else if ((b & 0xf0) == 0x40) set_rex(b);
    else return b;
  }
}

static void mark_sheet(u64 at) {
  Entry *e = walk(at, 0);
  Line *l = line(writing, at);
  if (passing || *e & CODE) return;
  *e |= CODE;
  sheets[marked++] = at;
  if (l->page == (at & ~(u64)(PAGE - 1))) l->page = 1;
}

static const u8 *code_at(u64 rip) {
  u64 page = rip & ~(u64)(PAGE - 1);
  if (open_page.page != page) {
    const u8 *bytes = translate(page, EXECUTE);
    if (!bytes) return 0;
    mark_sheet(page);
    open_page.page = page;
    open_page.bytes = bytes;
  }
  return open_page.bytes + (rip - page);
}

static u32 open_window(u64 rip) {
  u32 part = within(rip, 16);
  scan = (Scan){ .segment = NONE, .base = NONE, .index = NONE };
  const u8 *page = code_at(rip);
  if (!page) return part;
  scan.bytes = page;
  scan.have = part;
  if (part == 16) return part;
  copy(scan.room, page, part);
  scan.bytes = scan.room;
  const u8 *more = translate(rip + part, EXECUTE);
  if (more) copy(scan.room + part, more, 16 - part), scan.have = 16;
  return part;
}

static void plant_problem(u64 rip) {
  scan.site = scan.branch = 0;
  plant_last(scan.problem == UNKNOWN ? undefined : scan.problem == ABSENT ? nowhere : privileged);
  arena[used - 1].imm = rip;
  arena[used - 1].disp = rip + scan.have;
}

static u64 decode_insn(u64 rip) {
  u32 first = used, part = open_window(rip);
  u8 b = take_prefixes();
  scan.size = scan.wide ? 8 : scan.half ? 2 : 4;
  decode_one(b);
  if (scan.problem) used = first, plant_problem(rip);
  if (scan.at > part) mark_sheet(rip + part);
  u64 next = rip + scan.at;
  for (u32 k = first; k < used; k++) arena[k].next = next, arena[k].length = scan.at, hasten(&arena[k]);
  if (scan.site) scan.site->disp += next;
  if (scan.branch) scan.branch->imm += next;
  return next;
}

static Insn *decode_some(u64 rip, int count) {
  Insn *start = &arena[used];
  while (count--) {
    rip = decode_insn(rip);
    if (scan.last) return start;
  }
  Insn *i = plant(jump_to);
  i->imm = i->next = rip;
  hasten(i);
  return start;
}

static Insn *decode_block(u64 rip) { return decode_some(rip, LONGEST); }

static Insn *decode_passing(u64 rip) {
  passing = 1;
  Insn *start = decode_some(rip, 1);
  passing = 0;
  open_page.page = 1;
  return start;
}

static void forget_code(void) {
  for (u32 k = 0; k < marked; k++) {
    Entry *e = walk(sheets[k], 0);
    if (e) *e &= ~(Entry)CODE;
  }
  while (filled) places[homes[--filled]] = (Place){ 0 };
  marked = used = 0;
  open_page.page = 1;
  fill(recent, 0, sizeof recent);
  changes++;
}

static Place *seek(u64 rip) {
  u32 k = (u32)(rip * 0x9e3779b97f4a7c15ull >> 44) & (PLACES - 1);
  while (places[k].to && places[k].rip != rip) k = (k + 1) & (PLACES - 1);
  return &places[k];
}

static int is_full(void) { return used > ARENA - 4 * LONGEST || filled > PLACES / 2 || marked > SHEETS - 2 * LONGEST; }

static Insn *enter(u64 rip) {
  Place *p = seek(rip);
  if (!p->to) {
    if (is_full()) forget_code();
    Insn *to = decode_block(rip);
    p = seek(rip);
    *p = (Place){ rip, to };
    homes[filled++] = (u32)(p - places);
  }
  *recall(rip) = *p;
  return p->to;
}
