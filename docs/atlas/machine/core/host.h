#pragma once
#include "types.h"

#ifdef __wasm__
#define HOST(name) __attribute__((import_module("host"), import_name(#name)))
#define EXPORT(name) __attribute__((export_name(#name)))
#else
#define HOST(name)
#define EXPORT(name)
#endif

HOST(escape) _Noreturn void escape(void);
HOST(emit) void emit(u32 stream, const void *bytes, u32 size);
HOST(clock) double host_clock(u32 kind);
HOST(scatter) void scatter(void *bytes, u32 size);

enum { SIGHUP = 1, SIGILL = 4, SIGTRAP = 5, SIGABRT = 6, SIGFPE = 8, SIGKILL = 9, SIGSEGV = 11, SIGPIPE = 13, SIGCHLD = 17, SIGCONT = 18, SIGSTOP = 19, SIGURG = 23, SIGWINCH = 28 };
enum { RUNNING, FAULTED, AGAIN, ENDED };

static struct {
  u32 state;
  i32 signal, code;
  u64 address;
  i32 result;
} outcome;

_Noreturn COLD void leave(u32 state) {
  outcome.state = state;
  escape();
}

_Noreturn COLD void finish(i32 result, i32 signal) {
  outcome.result = result;
  outcome.signal = signal;
  leave(ENDED);
}

_Noreturn COLD void trap(Insn *i, i32 signal, i32 code, u64 address) {
  cpu.rip = i->next - i->length;
  outcome.signal = signal;
  outcome.code = code;
  outcome.address = address;
  leave(FAULTED);
}

_Noreturn COLD void illegal(Insn *i) { trap(i, SIGILL, 2, i->next - i->length); }
_Noreturn COLD void forbidden(Insn *i) { trap(i, SIGSEGV, 128, 0); }

_Noreturn COLD void restart(Insn *i) {
  cpu.rip = i->next - i->length;
  leave(AGAIN);
}
