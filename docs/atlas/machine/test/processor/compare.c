#define _GNU_SOURCE
#include "state.h"
#include <setjmp.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/time.h>
#include <ucontext.h>

enum { REASONS = 1 << 18 };
static State real;
static jmp_buf landing;
static u8 *program, *figures;
static int phase;
static ucontext_t home;
static u8 home_floats[16384] __attribute__((aligned(64)));
static u32 floats_size;
static u64 ignored_flags;
static int ignore_values, relaxed, goes_round, leaves_page, telling, strict_control = 1;

_Noreturn void escape(void) { longjmp(landing, 1); }
void emit(u32 stream, const void *bytes, u32 size) { (void)stream, (void)bytes, (void)size; }
double host_clock(u32 kind) { return kind; }
void scatter(void *bytes, u32 size) { memset(bytes, 7, size); }

static u8 *extend(u32 size) {
  u8 *at = mmap(0, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  return at == MAP_FAILED ? 0 : at;
}

static u64 seed = 0x1234567;
static u64 roll(void) {
  seed ^= seed << 13;
  seed ^= seed >> 7;
  seed ^= seed << 17;
  return seed * 0x2545f4914f6cdd1dull;
}
static u32 below(u32 n) { return (u32)(roll() >> 33) % n; }

static const int greg_order[16] = { REG_RAX, REG_RCX, REG_RDX, REG_RBX, REG_RSP, REG_RBP, REG_RSI, REG_RDI, REG_R8, REG_R9, REG_R10, REG_R11, REG_R12, REG_R13, REG_R14, REG_R15 };

static void pour_in(ucontext_t *u) {
  u8 *f = (u8 *)u->uc_mcontext.fpregs;
  for (int k = 0; k < 16; k++) u->uc_mcontext.gregs[greg_order[k]] = (i64)before.r[k];
  u->uc_mcontext.gregs[REG_RIP] = (i64)before.rip;
  u->uc_mcontext.gregs[REG_EFL] = (i64)before.flags;
  poke(f, before.control, 2);
  poke(f + 2, before.status, 2);
  poke(f + 4, before.used, 1);
  poke(f + 24, before.mxcsr, 4);
  for (int k = 0; k < 8; k++) memcpy(f + 32 + k * 16, &before.st[k], 10);
  for (int k = 0; k < 16; k++) memcpy(f + 160 + k * 16, &before.v[k].h[0], 16);
  for (int k = 0; k < 16; k++) memcpy(f + 576 + k * 16, &before.v[k].h[1], 16);
  poke(f + 512, peek(f + 512, 8) | 7, 8);
}

static void pour_out(ucontext_t *u, int signal) {
  const u8 *f = (const u8 *)u->uc_mcontext.fpregs;
  u64 held = peek(f + 512, 8);
  for (int k = 0; k < 16; k++) real.r[k] = (u64)u->uc_mcontext.gregs[greg_order[k]];
  real.rip = (u64)u->uc_mcontext.gregs[REG_RIP];
  real.flags = (u64)u->uc_mcontext.gregs[REG_EFL];
  real.control = (u16)peek(f, 2);
  real.status = (u16)peek(f + 2, 2);
  real.used = f[4];
  real.mxcsr = (u32)peek(f + 24, 4);
  real.signal = signal;
  memset(real.st, 0, sizeof real.st);
  memset(real.v, 0, sizeof real.v);
  if (held & 1) for (int k = 0; k < 8; k++) memcpy(&real.st[k], f + 32 + k * 16, 10);
  if (held & 2) for (int k = 0; k < 16; k++) memcpy(&real.v[k].h[0], f + 160 + k * 16, 16);
  if (held & 4) for (int k = 0; k < 16; k++) memcpy(&real.v[k].h[1], f + 576 + k * 16, 16);
}

static void on_signal(int signal, siginfo_t *info, void *raw) {
  ucontext_t *u = raw;
  (void)info;
  if (!phase) {
    floats_size = (u32)peek((u8 *)u->uc_mcontext.fpregs + 464 + 16, 4);
    memcpy(&home.uc_mcontext.gregs, &u->uc_mcontext.gregs, sizeof home.uc_mcontext.gregs);
    memcpy(home_floats, u->uc_mcontext.fpregs, floats_size);
    pour_in(u);
    phase = 1;
    return;
  }
  pour_out(u, signal);
  memcpy(&u->uc_mcontext.gregs, &home.uc_mcontext.gregs, sizeof home.uc_mcontext.gregs);
  memcpy(u->uc_mcontext.fpregs, home_floats, floats_size);
  phase = 0;
}

static void run_real(void) {
  setitimer(ITIMER_REAL, &(struct itimerval){ .it_value = { 1, 0 } }, 0);
  memcpy(program, sample.bytes, ROOM);
  memset(program + sample.size, 0xcc, ROOM + 16 - sample.size);
  memcpy(figures, before.figures, NUMBERS_SIZE);
  __asm__ volatile("int3" : : : "memory", "cc");
  setitimer(ITIMER_REAL, &(struct itimerval){ 0 }, 0);
  memcpy(real.figures, figures, NUMBERS_SIZE);
}

static void run_ours(void) {
  static int fast, turns;
  fast = below(4);
  turns = 0;
  pour_into_core();
  if (leaves_page) forget_code();
  setjmp(landing);
  if (!turns++ || outcome.state == AGAIN) run_in_core(fast);
  pour_from_core();
}

static void tell(void) {
  fwrite(&sample, sizeof sample, 1, stdout);
  if (sample.fresh) fwrite(before.figures, NUMBERS_SIZE, 1, stdout);
  fwrite(&before, offsetof(State, figures), 1, stdout);
  fwrite(&ours, offsetof(State, figures), 1, stdout);
  u32 changed = memcmp(ours.figures, before.figures, NUMBERS_SIZE) != 0;
  fwrite(&changed, 4, 1, stdout);
  if (changed) fwrite(ours.figures, NUMBERS_SIZE, 1, stdout);
  sample.fresh = 0;
}

static u64 random_whole(void) {
  static const u64 special[] = { 0, 1, 2, 7, 8, 15, 16, 31, 32, 63, 64, 127, 128, 255, 256, 0x7fff, 0x8000, 0xffff, 0x7fffffff, 0x80000000, 0xffffffff, 0x100000000, 0x7fffffffffffffff, 0x8000000000000000, ~0ull, ~1ull, 0xffffffff80000000 };
  switch (below(4)) {
    case 0: return special[below(COUNT(special))];
    case 1: return roll() >> below(64);
    case 2: return -(roll() >> below(64));
    default: return roll();
  }
}

static u64 random_double(void) {
  static const double special[] = { 0, -0.0, 1, -1, 0.5, 1.5, 2.5, -2.5, 3, 1e10, -1e10, 2147483647.5, -2147483648.5, 4294967296.0, 9.3e18, -9.3e18, 1e300, 1e-300, 0x1p-1074, 0x1p-1022, 1e-45, 3.4e38, 1.0 / 3, 65504.0, 5.96e-8 };
  switch (below(6)) {
    case 0: return raw_d(special[below(COUNT(special))]);
    case 1: return 0x7ff0000000000000ull | (roll() & 0x8000000000000000ull);
    case 2: return 0x7ff0000000000000ull | (roll() & 0x800fffffffffffffull);
    case 3: return raw_d((double)(i32)roll() / (1 << below(20)));
    case 4: return (roll() & 0x800fffffffffffffull) | (u64)(1023 - 40 + below(80)) << 52;
    default: return roll();
  }
}

static u32 random_float(void) {
  switch (below(4)) {
    case 0: return raw_f((float)from_raw_d(random_double()));
    case 1: return 0x7f800000u | ((u32)roll() & (below(2) ? 0x80000000u : 0x807fffffu));
    case 2: return ((u32)roll() & 0x807fffffu) | (127 - 20 + below(40)) << 23;
    default: return (u32)roll();
  }
}

static Vec random_vector(void) {
  Vec v;
  int kind = below(5);
  for (int k = 0; k < 4; k++) v.q[k] = kind == 0 ? random_double() : kind == 1 ? (u64)random_float() << 32 | random_float() : kind == 2 ? random_whole() : roll();
  if (kind == 4) for (int k = 0; k < 32; k++) v.b[k] = below(3) ? (u8)below(20) : (u8)roll();
  return v;
}

static Wide random_wide(void) {
  static const u16 powers[] = { 0, 1, 0x3fff, 0x4000, 0x7ffe, 0x3ffe, 0x3c01, 0x43fe, 0x3f81, 0x407e };
  u16 sign = (u16)(roll() & 0x8000);
  switch (below(7)) {
    case 0: return (Wide){ 0, sign };
    case 1: return (Wide){ 1ull << 63, 0x7fff | sign };
    case 2: return (Wide){ roll() | 3ull << 62, 0x7fff | sign };
    case 3: return (Wide){ roll() | 1ull << 63, powers[1 + below(COUNT(powers) - 1)] | sign };
    case 4: return (Wide){ (roll() | 1ull << 63) & (~0ull << below(64)), (u16)(0x3fff - 70 + below(140)) | sign };
    case 5: return (Wide){ roll() | 1ull << 63, (u16)(1 + below(0x7ffe)) | sign };
    default: return (Wide){ 1ull << 63 | (u64)below(4) << 61, (u16)(0x3fff + below(8)) | sign };
  }
}

static void randomize(void) {
  static int step;
  if (step++ % 64 == 0) for (u32 k = 0; k < NUMBERS_SIZE / 32; k++) {
    Vec v = random_vector();
    memcpy(before.figures + k * 32, &v, 32);
    sample.fresh = 1;
  }
  for (int k = 0; k < 16; k++) before.r[k] = random_whole();
  for (int k = 0; k < 16; k++) before.v[k] = k && !below(6) ? before.v[k - 1] : random_vector();
  for (int k = 0; k < 8; k++) before.st[k] = random_wide();
  before.used = below(3) ? 0xff : (u8)roll();
  before.control = strict_control ? 0x37f : (u16)(0x7f | below(4) << 10 | (below(3) + 1 + (below(3) == 0)) % 4 << 8);
  before.status = (u16)(below(8) << 11 | (below(2) ? (roll() & 0x4700) : 0));
  before.mxcsr = 0x1f80;
  before.flags = 0x202 | (roll() & (CF | PF | AF | ZF | SF | OF));
  before.rip = PROGRAM_AT;
  before.r[RSP] = NUMBERS_AT + PAGE - 256 + below(32) * 8;
}

static u64 numbers_place(void) {
  u32 kind = below(8);
  if (kind < 4) return NUMBERS_AT + below(200) * 32;
  if (kind < 6) return NUMBERS_AT + 64 + below(6000);
  if (kind == 6) return NUMBERS_AT + PAGE - 1 - below(32);
  return below(4) ? NUMBERS_AT + NUMBERS_SIZE - 1 - below(40) : NUMBERS_AT - below(40);
}

static u8 *write_form(u8 *at, int memory, int part, int rm) {
  if (!memory) {
    *at++ = (u8)(0xc0 | part << 3 | rm);
    return at;
  }
  u64 place = numbers_place();
  int kind = below(5);
  if (kind == 0) {
    before.r[RBX] = place;
    *at++ = (u8)(part << 3 | RBX);
  } else if (kind == 1) {
    i8 by = (i8)roll();
    before.r[RSI] = place - by;
    *at++ = (u8)(0x40 | part << 3 | RSI);
    *at++ = (u8)by;
  } else if (kind == 2) {
    i32 by = (i32)roll();
    int scale = below(4);
    before.r[RDI] = roll();
    before.r[RBP] = place - by - (before.r[RDI] << scale);
    *at++ = (u8)(0x80 | part << 3 | 4);
    *at++ = (u8)(scale << 6 | RDI << 3 | RBP);
    memcpy(at, &by, 4), at += 4;
  } else if (kind == 3) {
    i32 to = (i32)place;
    *at++ = (u8)(part << 3 | 4);
    *at++ = 0x25;
    memcpy(at, &to, 4), at += 4;
  } else {
    before.r[RAX] = place;
    *at++ = (u8)(part << 3 | RAX);
  }
  return at;
}

typedef struct {
  char name[64];
  u32 tried, wrong, missing, extra;
  Sample first;
  char what[160];
} Reason;
static Reason reasons[REASONS];
static u32 reason_count;

static Reason *reason_for(const char *name) {
  static u32 table[2 * REASONS];
  u32 at = 2166136261u;
  for (const char *c = name; *c; c++) at = (at ^ (u8)*c) * 16777619u;
  for (at %= COUNT(table); table[at]; at = (at + 1) % COUNT(table)) if (!strcmp(reasons[table[at] - 1].name, name)) return &reasons[table[at] - 1];
  if (reason_count == REASONS) exit(3);
  strcpy(reasons[reason_count].name, name);
  table[at] = ++reason_count;
  return &reasons[reason_count - 1];
}

static int same_lane(u64 a, u64 b) {
  if (a == b || relaxed == 1) return 1;
  if (!relaxed) return 0;
  int low = (u32)a == (u32)b || (is_nan_f((u32)a) && is_nan_f((u32)b)), high = a >> 32 == b >> 32 || (is_nan_f(a >> 32) && is_nan_f(b >> 32));
  return (low && high) || (is_nan_d(a) && is_nan_d(b));
}

static int same_wide(int k) {
  Wide a = real.st[k], b = ours.st[k];
  return a.m == b.m && a.top == b.top;
}

static int difference(char *out) {
  u64 mask = STATUS & ~ignored_flags;
  if ((real.signal == SIGBUS || real.signal == SIGSEGV) && ours.signal == SIGSEGV && (leaves_page || real.signal == SIGBUS)) return 0;
  if (real.signal != ours.signal) return sprintf(out, "signal %d, ours %d", real.signal, ours.signal);
  if (real.rip != ours.rip) return sprintf(out, "rip %llx, ours %llx", (unsigned long long)real.rip, (unsigned long long)ours.rip);
  for (int k = 0; k < 16 && !ignore_values; k++) if (real.r[k] != ours.r[k]) return sprintf(out, "r%d %llx, ours %llx, was %llx", k, (unsigned long long)real.r[k], (unsigned long long)ours.r[k], (unsigned long long)before.r[k]);
  if ((real.flags ^ ours.flags) & mask) return sprintf(out, "flags %llx, ours %llx, was %llx", (unsigned long long)(real.flags & STATUS), (unsigned long long)(ours.flags & STATUS), (unsigned long long)(before.flags & STATUS));
  for (int k = 0; k < 16; k++) for (int n = 0; n < 4; n++) if (!same_lane(real.v[k].q[n], ours.v[k].q[n])) return sprintf(out, "v%d[%d] %016llx, ours %016llx, was %016llx", k, n, (unsigned long long)real.v[k].q[n], (unsigned long long)ours.v[k].q[n], (unsigned long long)before.v[k].q[n]);
  if (memcmp(real.figures, ours.figures, NUMBERS_SIZE) && !ignore_values) return sprintf(out, "memory");
  if (real.used != ours.used) return sprintf(out, "used %x, ours %x, was %x", real.used, ours.used, before.used);
  for (int k = 0; k < 8; k++) if (real.used >> ((k + (real.status >> 11)) & 7) & 1 && !same_wide(k)) return sprintf(out, "st%d %04x %016llx, ours %04x %016llx, was %04x %016llx", k, real.st[k].top, (unsigned long long)real.st[k].m, ours.st[k].top, (unsigned long long)ours.st[k].m, before.st[k].top, (unsigned long long)before.st[k].m);
  if ((real.status ^ ours.status) & 0x7d00) return sprintf(out, "status %x, ours %x, was %x", real.status & 0x7d00, ours.status & 0x7d00, before.status);
  if ((real.control ^ ours.control) & 0x1f3f) return sprintf(out, "control %x, ours %x", real.control, ours.control);
  return 0;
}

static void set_leniency(int map, int code, int part) {
  int turning = map == 0 && (code == 0xc0 || code == 0xc1 || code == 0xd2 || code == 0xd3), group = map == 0 && (code == 0xf6 || code == 0xf7);
  int pair = map == 1 && (code == 0xa4 || code == 0xa5 || code == 0xac || code == 0xad), search = map == 1 && (code == 0xbc || code == 0xbd);
  int product = (map == 0 && (code == 0x69 || code == 0x6b)) || (map == 1 && code == 0xaf) || (group && (part == 4 || part == 5));
  ignored_flags = turning || pair ? OF | AF : 0;
  if (product) ignored_flags = SF | ZF | AF | PF;
  if (group && part > 5) ignored_flags = STATUS;
  if (search) ignored_flags = OF | SF | AF | PF | CF;
  ignore_values = pair && sample.name[0] == '6';
  if (ignore_values) ignored_flags = STATUS;
  relaxed = map == 1 && (code == 0x52 || code == 0x53) ? 1 : map == 3 && (code == 0x40 || code == 0x41) ? 2 : 0;
}

static void judge(void) {
  char what[400];
  Reason *r = reason_for(sample.name);
  if (goes_round) return;
  r->tried++;
  run_real();
  run_ours();
  if (telling) tell();
  if (!difference(what)) return;
  if (ours.signal == SIGILL && real.signal != SIGILL) r->missing++;
  else if (real.signal == SIGILL) r->extra++;
  else r->wrong++;
  if (r->first.size) return;
  r->first = sample;
  snprintf(r->what, sizeof r->what, "%s", what);
}

static int is_skipped(int map, int prefix, int code, int part, int memory) {
  if (map == 0) {
    if (code == 0x0f || code == 0x26 || code == 0x2e || code == 0x36 || code == 0x3e || (code & 0xf0) == 0x40) return 1;
    if (code >= 0x62 && code <= 0x67 && code != 0x63) return 1;
    if (code == 0xf0 || code == 0xf2 || code == 0xf3 || code == 0xc4 || code == 0xc5 || code == 0xcd || code == 0x8e || code == 0x9d) return 1;
    if (code == 0xca || code == 0xcb || code == 0xcf || code == 0xc8 || code == 0xcc || code == 0xf1) return 1;
    if (code == 0xff && (part == 3 || part == 5)) return 1;
    if (code == 0xc7 && part == 7 && !memory) return 1;
    if (code == 0x8f && part) return 1;
    if (code == 0xd9 && memory && (part == 6 || (part == 4 && prefix == 1))) return 1;
  }
  if (map == 1) {
    if (code >= 0x20 && code < 0x24) return 1;
    if (code <= 0x07 || code == 0x31 || code == 0x33 || code == 0x34 || code == 0x35 || code == 0x37 || code == 0x38 || code == 0x3a || code == 0xa2 || code == 0xae || code == 0xc7) return 1;
    if (code == 0xa1 || code == 0xa9 || code == 0xb2 || code == 0xb4 || code == 0xb5 || code == 0xff || code == 0xb9 || code == 0xa0 || code == 0xa8 || code == 0xa6 || code == 0xa7) return 1;
  }
  return 0;
}

static void finish_sample(u8 *at) {
  u64 noise = roll();
  memcpy(at, &noise, 8);
  sample.size = (u32)(at - sample.bytes);
}

static u32 length_by_ours(void) {
  memcpy(program_frame, sample.bytes, 16);
  used = 0;
  u64 next = decode_insn(PROGRAM_AT);
  goes_round = scan.branch && scan.branch->imm - PROGRAM_AT < 16;
  leaves_page = scan.last || scan.branch;
  used = 0;
  return scan.problem ? 0 : (u32)(next - PROGRAM_AT);
}

static void set_length(u8 *at) {
  finish_sample(at);
  u32 length = length_by_ours();
  sample.size = length ? length : sample.size;
  if (length) memset(sample.bytes + length, 0xcc, 16 - length);
}

static void try_legacy(int map, int prefix, int wide, int code, int part, int memory) {
  static const u8 bytes[4] = { 0, 0x66, 0xf3, 0xf2 };
  u8 *at = sample.bytes, rex = (u8)(wide << 3);
  int rm = below(8);
  randomize();
  if (prefix) *at++ = bytes[prefix];
  if (!memory && below(2)) rex |= (u8)below(8);
  else if (below(2)) rex |= (u8)(below(2) << 2);
  if (rex || below(4) == 0) *at++ = 0x40 | rex;
  if (map) *at++ = 0x0f;
  if (map > 1) *at++ = map == 2 ? 0x38 : 0x3a;
  *at++ = (u8)code;
  at = write_form(at, memory, part, rm);
  set_length(at);
  sprintf(sample.name, "%s%s%s%02x /%d %s%d", prefix ? prefix == 1 ? "66 " : prefix == 2 ? "f3 " : "f2 " : "", wide ? "w " : "", map == 0 ? "" : map == 1 ? "0f " : map == 2 ? "0f38 " : "0f3a ", code, part, memory ? "m" : "r", (code & 0xf8) == 0xd8 && !memory ? rm : 0);
  set_leniency(map, code, part);
  judge();
}

static void try_vex(int map, int prefix, int wide, int tall, int code, int part, int memory) {
  u8 *at = sample.bytes;
  int other = below(16), r = below(2), x = memory ? 0 : below(2), b = memory ? 0 : below(2);
  randomize();
  if (!below(3)) other = 0;
  *at++ = 0xc4;
  *at++ = (u8)((!r) << 7 | (!x) << 6 | (!b) << 5 | map);
  *at++ = (u8)(wide << 7 | (~other & 15) << 3 | tall << 2 | prefix);
  *at++ = (u8)code;
  at = write_form(at, memory, part, below(8));
  set_length(at);
  sprintf(sample.name, "vex%d.%d.w%d.l%d %02x /%d %s", map, prefix, wide, tall, code, part, memory ? "m" : "r");
  set_leniency(map, map == 1 && code >= 0xa0 ? 0 : code, part);
  if (map == 2 && code >= 0xf2) ignored_flags = AF | PF | (code == 0xf7 ? SF : 0);
  judge();
}

static void watch(void) {
  static u8 stack[65536];
  struct sigaction act = { .sa_sigaction = on_signal, .sa_flags = SA_SIGINFO | SA_ONSTACK };
  int list[] = { SIGTRAP, SIGILL, SIGSEGV, SIGFPE, SIGBUS, SIGALRM };
  sigfillset(&act.sa_mask);
  sigaltstack(&(stack_t){ .ss_sp = stack, .ss_size = sizeof stack }, 0);
  for (u32 k = 0; k < COUNT(list); k++) sigaction(list[k], &act, 0);
}

static void set_up(void) {
  program = mmap((void *)PROGRAM_AT, PAGE, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
  figures = mmap((void *)NUMBERS_AT, NUMBERS_SIZE, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
  memset(program, 0xcc, PAGE);
  set_up_core();
  watch();
}

static void sweep_legacy(int trials) {
  for (int map = 0; map < 4; map++) for (int code = 0; code < 256; code++) for (int prefix = 0; prefix < 4; prefix++)
    for (int wide = 0; wide < 2; wide++) for (int part = 0; part < 8; part++) for (int memory = 0; memory < 2; memory++) {
      if (is_skipped(map, prefix, code, part, memory)) continue;
      for (int k = 0; k < trials; k++) try_legacy(map, prefix, wide, code, part, memory);
    }
}

static int narrow;

static u8 *write_prefixes(u8 *at) {
  static const u8 list[] = { 0x66, 0x67, 0xf2, 0xf3, 0x2e, 0x3e, 0x65, 0x66 };
  narrow = 0;
  for (int k = below(4); k; k--) {
    *at = list[below(COUNT(list))];
    narrow |= *at++ == 0x67;
  }
  return at;
}

static void try_mixed(void) {
  int map = below(4), code = below(256), part = below(8), memory = below(2);
  u8 *at = sample.bytes;
  randomize();
  if (is_skipped(map, 1, code, part, memory) || (map == 1 && (code & 0xe7) == 0xa3) || (map == 1 && code >= 0x20 && code < 0x24)) return;
  at = write_prefixes(at);
  if (below(2)) *at++ = (u8)(0x40 | (memory ? roll() & 12 : roll() & 15));
  if (map) *at++ = 0x0f;
  if (map > 1) *at++ = map == 2 ? 0x38 : 0x3a;
  *at++ = (u8)code;
  at = write_form(at, memory, part, below(8));
  if (at - sample.bytes > 12) return;
  if (narrow) for (int k = 0; k < 16; k++) if (k != RSP) before.r[k] |= roll() << 32;
  set_length(at);
  sprintf(sample.name, "mixed %d.%02x /%d %s", map, code, part, memory ? "m" : "r");
  set_leniency(map, code, part);
  if (ignored_flags && map == 1) ignore_values = 1;
  judge();
}

static int is_linkable(int map, int code, int part) {
  set_leniency(map, code, part);
  if (ignored_flags || ignore_values || relaxed || is_skipped(map, 0, code, part, 0)) return 0;
  return map || !((code >= 0xa0 && code <= 0xaf && code != 0xa8 && code != 0xa9) || code == 0xc9 || code == 0xd7 || (code == 0xd9 && part > 5) || (code == 0xdf && part == 4));
}

static u32 write_link(u8 *to) {
  int map = !below(3), code = below(256), part = below(8);
  u8 *at = sample.bytes;
  if (!is_linkable(map, code, part)) return 0;
  if (!below(4)) *at++ = 0x66;
  if (below(2)) *at++ = (u8)(0x40 | below(16));
  if (map) *at++ = 0x0f;
  *at++ = (u8)code;
  *at++ = (u8)(0xc0 | part << 3 | below(8));
  finish_sample(at);
  u32 length = length_by_ours();
  if (leaves_page) return 0;
  memcpy(to, sample.bytes, length);
  return length;
}

static void try_chain(void) {
  u8 chain[ROOM];
  u32 size = 0;
  int links = 2 + below(9);
  randomize();
  for (int left = links; left;) {
    u32 length = write_link(chain + size);
    size += length;
    left -= length > 0;
  }
  memcpy(sample.bytes, chain, size);
  memset(sample.bytes + size, 0xcc, ROOM - size);
  sample.size = size;
  sprintf(sample.name, "chain of %d", links);
  ignored_flags = ignore_values = relaxed = 0;
  judge();
}

static void sweep_dots(int trials) {
  for (int k = 0; k < trials * 100; k++) try_legacy(3, 1, 0, 0x40 + below(2), below(8), below(2)), try_vex(3, 1, 0, below(2), 0x40, below(8), below(2));
}

static void sweep_stack(int trials) {
  strict_control = 0;
  for (int code = 0xd8; code < 0xe0; code++) for (int part = 0; part < 8; part++) for (int memory = 0; memory < 2; memory++) for (int k = 0; k < trials; k++) if (!is_skipped(0, 0, code, part, memory)) try_legacy(0, 0, 0, code, part, memory);
  strict_control = 1;
}

static void sweep_vex(int trials) {
  for (int map = 1; map < 4; map++) for (int code = 0; code < 256; code++) for (int prefix = 0; prefix < 4; prefix++)
    for (int wide = 0; wide < 2; wide++) for (int tall = 0; tall < 2; tall++) for (int part = 0; part < 8; part++) for (int memory = 0; memory < 2; memory++) {
      if (map == 1 && code == 0xae) continue;
      for (int k = 0; k < trials; k++) try_vex(map, prefix, wide, tall, code, part, memory);
    }
}

static int is_known(const Reason *r) {
  const u8 *b = r->first.bytes;
  if (r->wrong) return 0;
  while (*b == 0x66 || *b == 0xf2 || *b == 0xf3 || *b == 0x67 || *b == 0x2e || *b == 0x3e || *b == 0x65 || (*b & 0xf0) == 0x40) b++;
  return r->missing && (*b == 0x0f || *b == 0xc4 || (*b & 0xf8) == 0xd8 || (*b == 0xc6 && b[1] == 0xf8));
}

static int print_reasons(void) {
  u64 tried = 0, wrong = 0, known = 0;
  for (u32 k = 0; k < reason_count; k++) {
    Reason *r = &reasons[k];
    tried += r->tried;
    if (is_known(r)) known += r->missing;
    else wrong += r->wrong + r->missing + r->extra;
    if (!r->first.size || is_known(r)) continue;
    fprintf(stderr, "%s: %u of %u differ, first ", r->name, r->wrong + r->missing + r->extra, r->tried);
    for (u32 n = 0; n < r->first.size; n++) fprintf(stderr, "%02x", r->first.bytes[n]);
    fprintf(stderr, ": %s\n", r->what);
  }
  fprintf(stderr, "%llu tried on the processor, %llu differ, %llu use an instruction the core leaves out\n", (unsigned long long)tried, (unsigned long long)wrong, (unsigned long long)known);
  return wrong != 0;
}

int main(int argc, char **argv) {
  int trials = argc > 2 ? atoi(argv[2]) : 4;
  if (argc > 3) seed = strtoull(argv[3], 0, 0) * 0x9e3779b97f4a7c15ull | 1;
  telling = argc > 4;
  set_up();
  if (argc < 2 || strchr(argv[1], 'l')) sweep_legacy(trials);
  if (argc < 2 || strchr(argv[1], 'v')) sweep_vex(trials);
  if (argc < 2 || strchr(argv[1], 'm')) for (int k = 0; k < trials * 10000; k++) try_mixed();
  if (argc < 2 || strchr(argv[1], 'd')) sweep_dots(trials);
  if (argc < 2 || strchr(argv[1], 'x')) sweep_stack(trials * 100);
  if (argc < 2 || strchr(argv[1], 'c')) for (int k = 0; k < trials * 10000; k++) try_chain();
  return print_reasons();
}
