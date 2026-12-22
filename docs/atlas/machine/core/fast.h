#pragma once
#include "integer.h"

#define EACH_PLAIN(form) \
  form(mov8_rr) form(mov4_rr) form(mov8_ri) form(mov4_ri) form(clear) form(movzx14_rr) form(movzx24_rr) form(movsx48_rr) \
  form(cmp8_rr) form(cmp8_ri) form(cmp4_rr) form(cmp4_ri) form(cmp1_ri) form(test8_rr) form(test4_rr) form(test1_rr) form(test4_ri) \
  form(add8_rr) form(add8_ri) form(add4_rr) form(add4_ri) form(sub8_rr) form(sub8_ri) form(sub4_rr) form(sub4_ri) \
  form(and8_rr) form(and8_ri) form(and4_rr) form(and4_ri) form(or8_rr) form(or4_rr) form(xor8_rr) form(xor4_rr) \
  form(inc8_r) form(dec8_r) form(imul8_rr) form(imul8_rri) form(shl8) form(shr8) form(sar8) form(shl4) form(shr4) \
  form(push_r) form(pop_r) form(jump_to) form(call_to) form(ret) \
  form(jump0) form(jump1) form(jump2) form(jump3) form(jump4) form(jump5) form(jump6) form(jump7) form(jump8) form(jump9) form(jump10) form(jump11) form(jump12) form(jump13) form(jump14) form(jump15)
#define EACH_PLACED(form) \
  form(mov8_rm) form(mov8_mr) form(mov8_mi) form(mov4_rm) form(mov4_mr) form(mov4_mi) form(mov1_mr) form(mov1_mi) form(lea8) form(lea4) \
  form(movzx14_rm) form(movzx24_rm) form(movsx14_rm) form(movsx48_rm) form(cmp8_rm) form(cmp8_mr) form(cmp8_mi) form(cmp4_rm) form(cmp4_mr) form(cmp4_mi) form(cmp1_mi) form(cmp1_rm) \
  form(add8_rm) form(add8_mr) form(sub8_rm) form(and8_rm)

#define PLAIN_NAME(name) QUICK_##name,
#define PLACED_NAMES(name) QUICK_##name, QUICK_NEAR_##name,
enum { UNHURRIED, EACH_PLAIN(PLAIN_NAME) FIRST_PLACED, BEFORE_PLACED = FIRST_PLACED - 1, EACH_PLACED(PLACED_NAMES) QUICK_COUNT };

typedef struct {
  Run run;
  u8 fast;
} Speed;
enum { SPEEDS = 512 };
static Speed speeds[SPEEDS];

static Speed *speed_of(Run run) {
  u32 k = (u32)((uptr)run * 0x9e3779b1u >> 16) & (SPEEDS - 1);
  while (speeds[k].run && speeds[k].run != run) k = (k + 1) & (SPEEDS - 1);
  return &speeds[k];
}

static void index_fast(void) {
#define INDEX(name) *speed_of(name) = (Speed){ name, QUICK_##name };
  EACH_PLAIN(INDEX)
  EACH_PLACED(INDEX)
}

static void hasten(Insn *i) {
  u8 fast = speed_of(i->run)->fast;
  i->fast = fast >= FIRST_PLACED && i->index == NONE ? fast + 1 : fast;
}

INLINE Insn *step(Insn *i) {
#define PLAIN_CASE(name) case QUICK_##name: [[clang::always_inline]] return name(i);
#define PLACED_CASES(name) case QUICK_##name: name##_at(i, address(i)); return i + 1; case QUICK_NEAR_##name: name##_at(i, near_address(i)); return i + 1;
  switch (i->fast) {
    EACH_PLAIN(PLAIN_CASE)
    EACH_PLACED(PLACED_CASES)
    default: return i->run(i);
  }
}
