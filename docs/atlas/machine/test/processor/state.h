#pragma once
#include "../../core/core.c"

#define PROGRAM_AT 0x10000000ull
#define NUMBERS_AT 0x20000000ull
enum { NUMBERS_SIZE = 2 * PAGE, ROOM = 144, STEPS = 64, HANGING = 14 };

typedef struct {
  u64 r[16], rip, flags;
  Vec v[16];
  Wide st[8];
  u16 control, status;
  u8 used;
  u32 mxcsr;
  int signal;
  u8 figures[NUMBERS_SIZE];
} State;

typedef struct {
  u8 bytes[ROOM];
  u32 size, fresh;
  char name[64];
} Sample;

static State before, ours;
static Sample sample;
static u8 *program_frame, *numbers_frame[2];

static void set_up_core(void) {
  prepare();
  map(PROGRAM_AT, PROGRAM_AT + PAGE, READ | WRITE | EXECUTE);
  map(NUMBERS_AT, NUMBERS_AT + NUMBERS_SIZE, READ | WRITE);
  program_frame = translate(PROGRAM_AT, WRITE);
  fill(program_frame, 0xcc, PAGE);
  for (int k = 0; k < 2; k++) numbers_frame[k] = translate(NUMBERS_AT + k * PAGE, WRITE);
}

static void pour_into_core(void) {
  copy(program_frame, sample.bytes, ROOM);
  fill(program_frame + sample.size, 0xcc, ROOM + 16 - sample.size);
  for (int k = 0; k < 2; k++) copy(numbers_frame[k], before.figures + k * PAGE, PAGE);
  copy(cpu.r, before.r, sizeof before.r);
  copy(cpu.v, before.v, sizeof before.v);
  set_all_flags(before.flags);
  cpu.mxcsr = before.mxcsr;
  cpu.r[FS] = cpu.r[GS] = 0;
  cpu.rip = before.rip;
  fpu.control = before.control;
  set_fpu_status(before.status);
  for (int k = 0; k < 8; k++) fpu.at[slot(k)] = before.st[k], fpu.empty[k] = !(before.used >> k & 1);
  outcome.signal = outcome.state = 0;
}

static void run_in_core(int fast) {
  Insn *i = outcome.state == AGAIN ? decode_passing(cpu.rip) : decode_block(cpu.rip);
  for (int k = 0; k < STEPS; k++) i = fast ? step(i) : i->run(i);
  outcome.signal = HANGING;
}

static void pour_from_core(void) {
  used = 0;
  copy(ours.r, cpu.r, sizeof ours.r);
  copy(ours.v, cpu.v, sizeof ours.v);
  ours.rip = cpu.rip;
  ours.flags = all_flags();
  ours.mxcsr = cpu.mxcsr;
  ours.control = fpu.control;
  ours.status = fpu_status();
  ours.used = occupied();
  fill(ours.st, 0, sizeof ours.st);
  for (int k = 0; k < 8; k++) copy(&ours.st[k], &fpu.at[slot(k)], 10);
  ours.signal = outcome.signal;
  for (int k = 0; k < 2; k++) copy(ours.figures + k * PAGE, numbers_frame[k], PAGE);
}
