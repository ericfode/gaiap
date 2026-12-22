#include "wide.h"
#include "load.h"

#ifdef __wasm__
extern u8 __heap_base;
static u8 *extend(u32 size) {
  uptr before = __builtin_wasm_memory_grow(0, (size + 65535) >> 16);
  return before == (uptr)-1 ? 0 : (u8 *)(before << 16);
}
#endif

static Insn *resting;

EXPORT(reserve) u8 *reserve(u32 size) { return claim(size); }

EXPORT(prepare) void prepare(void) {
  cpu.step = 1;
  cpu.mxcsr = 0x1f80;
  keep_given(0);
  reset_fpu();
  forget_pages();
  index_rows();
  index_fast();
  add_devices();
}

EXPORT(add_word) void add_word(const char *text, u32 length) {
  if (word_count < TEXTS) words[word_count++] = (Text){ text, length };
}

EXPORT(add_setting) void add_setting(const char *text, u32 length) {
  if (setting_count < TEXTS) settings[setting_count++] = (Text){ text, length };
}

EXPORT(add_file) void add_file(const char *name, u32 length, u8 *data, u32 size) {
  static char path[PATH];
  Node *n = add_node(path, tidy(path, 0, name, LEAST(length, PATH - 2)), ORDINARY);
  if (n) n->data = data, n->size = size;
}

EXPORT(add_input) void add_input(u8 *data, u32 size) {
  Node *n = find("dev/stdin", 9);
  n->data = data;
  n->size = size;
}

EXPORT(boot) int boot(const u8 *file, u32 size) {
  int problem = load_program(file, size);
  if (problem) return problem;
  Text name = word_count ? words[0] : (Text){ "program", 7 };
  heap_start = heap_end = image_facts.end + (image_facts.base ? 0x1000000 : 0);
  build_stack(add_program(name.text, name.length, file, size));
  cpu.rip = image_facts.entry;
  return 0;
}

EXPORT(run) u32 run(u32 count) {
  Insn *i = resting ? resting : go(cpu.rip);
  resting = 0;
  do i = step(i);
  while (--count);
  resting = i;
  return RUNNING;
}

EXPORT(settle) u32 settle_outcome(void) {
  resting = 0;
  if (outcome.state == FAULTED && deliver_fault()) return RUNNING;
  if (outcome.state != AGAIN) return outcome.state;
  resting = decode_passing(cpu.rip);
  return RUNNING;
}

EXPORT(result) i32 result(void) { return outcome.result; }
EXPORT(signal) i32 ending_signal(void) { return outcome.signal; }
EXPORT(place) double place(void) { return (double)cpu.rip; }
