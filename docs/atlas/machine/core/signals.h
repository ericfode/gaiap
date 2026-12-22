#pragma once
#include "files.h"

enum { ON_STACK = 0x08000000, NO_DEFER = 0x40000000, RESET_HAND = 0x80000000u, WITH_INFO = 4, DISABLED = 2, ABOARD = 1, SIGNALS = 65 };
enum { FRAME = 440, CONTEXT = 8, MACHINE = 48, WAITING = 304, INFO = 312, RED = 128 };

typedef struct {
  u64 handler, flags, restorer, mask;
} Action;

static Action actions[SIGNALS];
static u64 blocked, pending;
static struct {
  u64 base, size;
} spare_stack;
static struct {
  i32 code;
  u64 address;
} reason;

static u64 bit_of(int signal) { return 1ull << (signal - 1); }
static int is_quiet(int signal) { return signal == SIGCHLD || signal == SIGCONT || signal == SIGURG || signal == SIGWINCH; }
static int is_aboard(u64 at) { return at - spare_stack.base <= spare_stack.size && spare_stack.size; }

static const u8 context_order[16] = { R8, R9, R10, R11, R12, R13, R14, R15, RDI, RSI, RBP, RBX, RDX, RAX, RCX, RSP };

static void pack_context(u8 *frame, u64 state) {
  u8 *at = frame + MACHINE;
  for (int k = 0; k < 16; k++) poke(at + k * 8, cpu.r[context_order[k]], 8);
  poke(at + 128, cpu.rip, 8);
  poke(at + 136, all_flags(), 8);
  poke(at + 144, 0x002b000000000033ull, 8);
  poke(at + 176, reason.address, 8);
  poke(at + 184, state, 8);
}

static void unpack_context(const u8 *at) {
  for (int k = 0; k < 16; k++) cpu.r[context_order[k]] = peek(at + k * 8, 8);
  cpu.rip = peek(at + 128, 8);
  set_all_flags(peek(at + 136, 8));
}

static int push_frame(int signal, const Action *a) {
  u8 image[IMAGE] = { 0 }, frame[FRAME] = { 0 };
  u64 top = a->flags & ON_STACK && spare_stack.size && !is_aboard(cpu.r[RSP]) ? spare_stack.base + spare_stack.size : cpu.r[RSP] - RED;
  u64 state = (top - IMAGE) & ~63ull, at = ((state - FRAME) & ~15ull) - 8;
  pack_state(image);
  pack_upper(image);
  poke(frame, a->restorer, 8);
  poke(frame + CONTEXT, 7, 8);
  poke(frame + CONTEXT + 16, spare_stack.base, 8);
  poke(frame + CONTEXT + 24, spare_stack.size ? is_aboard(cpu.r[RSP]) : DISABLED, 4);
  poke(frame + CONTEXT + 32, spare_stack.size, 8);
  pack_context(frame, state);
  poke(frame + WAITING, blocked, 8);
  poke(frame + INFO, signal, 4);
  poke(frame + INFO + 8, (u32)reason.code, 4);
  poke(frame + INFO + 16, reason.address, 8);
  if (!copy_out(state, image, IMAGE) || !copy_out(at, frame, FRAME)) return 0;
  cpu.r[RSP] = at;
  cpu.r[RDI] = signal;
  cpu.r[RSI] = at + INFO;
  cpu.r[RDX] = at + CONTEXT;
  cpu.r[RAX] = 0;
  cpu.rip = a->handler;
  cpu.step = 1;
  return 1;
}

static void end_by(int signal) {
  outcome.state = ENDED;
  outcome.result = 128 + signal;
  outcome.signal = signal;
}

static int deliver(int signal) {
  Action a = actions[signal];
  if (a.handler == 1 || (!a.handler && is_quiet(signal))) return 1;
  if (!a.handler) return end_by(signal), 0;
  if (!push_frame(signal, &a)) return end_by(SIGSEGV), 0;
  blocked |= a.mask | (a.flags & NO_DEFER ? 0 : bit_of(signal));
  if (a.flags & RESET_HAND) actions[signal].handler = 0;
  return 1;
}

static int deliver_waiting(void) {
  u64 ready;
  while ((ready = pending & ~blocked)) {
    int signal = __builtin_ctzll(ready) + 1;
    pending &= ~bit_of(signal);
    if (!deliver(signal)) return 0;
  }
  return 1;
}

static int deliver_fault(void) {
  int signal = outcome.signal;
  if (blocked & bit_of(signal) || actions[signal].handler <= 1) return end_by(signal), 0;
  reason.code = outcome.code;
  reason.address = outcome.address;
  return deliver(signal);
}

static void send_self(int signal, int code) {
  reason.code = code;
  reason.address = 2;
  pending |= bit_of(signal);
}

static i64 come_back(void) {
  u8 context[WAITING], image[IMAGE];
  if (!copy_in(context, cpu.r[RSP], WAITING)) finish(128 + SIGSEGV, SIGSEGV);
  u64 state = peek(context + MACHINE - CONTEXT + 184, 8);
  blocked = peek(context + WAITING - CONTEXT, 8) & ~(bit_of(SIGKILL) | bit_of(SIGSTOP));
  unpack_context(context + MACHINE - CONTEXT);
  if (state && copy_in(image, state, IMAGE)) {
    unpack_fpu(image);
    unpack_lower(image);
    unpack_upper(image);
    cpu.mxcsr = (u32)peek(image + 24, 4) & 0xffff;
  }
  return cpu.r[RAX];
}
